"""문제 3 회귀 테스트: 픽업 예약을 고치기 전후에 바뀌면 안 되는 기능.

맞다고 볼 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 화면 글자(결과 문구)와 저장된 수로 확인한다.
테스트 이름의 번호(ok · rp2 ...)는 harness/CONTRACT-3.md 「지킬 기능」 표의 번호다.
공통 조건: 본점 08:00~20:00 · 월요일 휴무 · 상품 호두 깜빠뉴 · 지금 = 2026-12-01(화) 14:00 (서울 시각).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"


class PickupBase(TestCase):
    def setUp(self):
        # Given: 본점(08:00~20:00, 월요일 휴무)과 상품 호두 깜빠뉴
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread", 1), slug=SLUG)

    def reserve_at(self, quantity, date, time):
        with frozen_now(NOW):
            return reserve(self.client, self.store, SLUG, quantity, date, time)

    def check_accepted(self, quantity, date, time):
        before = saved_counts()
        result = self.reserve_at(quantity, date, time)
        self.assertTrue(result["ok"], f"{date} {time} {quantity}개: 받아야 하는데 「{result['message']}」")
        after = saved_counts()
        self.assertEqual(after["reservations"] - before["reservations"], 1)
        self.assertEqual(after["notifications"] - before["notifications"], 1)

    def check_rejected(self, quantity, date, time, message):
        before = saved_counts()
        result = self.reserve_at(quantity, date, time)
        self.assertEqual(result["message"], message)
        self.assertFalse(result["ok"])
        self.assertEqual(saved_counts(), before, "거절했는데 저장됐다")


class OkTest(PickupBase):
    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_valid_reservation_saves_one_reservation_and_one_notification(self):
        for date, time, quantity in [("2026-12-02", "11:00", 2)]:  # 수요일 11:00, 2개
            with self.subTest(date=date, time=time, quantity=quantity):
                # Given: setUp의 본점 · 상품, 저장된 것 없음
                self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0})
                # When: 예약한다
                result = self.reserve_at(quantity, date, time)
                # Then: 「예약 완료」 · 예약 1건 · 알림 1건
                self.assertEqual(result["status"], 200)
                self.assertTrue(result["message"].startswith("예약 완료"), result["message"])
                self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})


class Rp2Test(PickupBase):
    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_boundaries(self):
        message = "픽업 시각은 08:00~19:30 사이여야 합니다."
        rows = [("19:30", True), ("19:31", False), ("08:00", True), ("07:59", False)]
        for time, accepted in rows:
            with self.subTest(time=time):
                # Given: 수요일(12-02), 2개 / When: 그 시각으로 예약 / Then: 받거나 같은 안내로 거절
                if accepted:
                    self.check_accepted(2, "2026-12-02", time)
                else:
                    self.check_rejected(2, "2026-12-02", time, message)


class Rp3Test(PickupBase):
    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_lead_time_boundaries(self):
        message = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
        for time, accepted in [("16:00", True), ("15:59", False)]:  # 지금 14:00, 오늘(12-01) 픽업
            with self.subTest(time=time):
                if accepted:
                    self.check_accepted(2, "2026-12-01", time)
                else:
                    self.check_rejected(2, "2026-12-01", time, message)


class Rp4Test(PickupBase):
    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_date_boundaries(self):
        message = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
        for date, accepted in [("2026-12-08", True), ("2026-12-09", False)]:  # 7일째(화) 포함, 8일째(수)는 넘음
            with self.subTest(date=date):
                if accepted:
                    self.check_accepted(2, date, "11:00")
                else:
                    self.check_rejected(2, date, "11:00", message)


class Rp5Test(PickupBase):
    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_boundaries(self):
        message = "한 번에 1~10개까지 예약할 수 있습니다."
        rows = [(1, True), (0, False), (10, True), (11, False)]
        for quantity, accepted in rows:
            with self.subTest(quantity=quantity):
                if accepted:
                    self.check_accepted(quantity, "2026-12-02", "11:00")
                else:
                    self.check_rejected(quantity, "2026-12-02", "11:00", message)


class Rp6Test(PickupBase):
    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_over_limit_is_rejected_with_remaining(self):
        # Given: 한도 12개, 12-02 11:00에 이미 10개
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)
        Reservation.objects.create(
            store=self.store, product=self.product, quantity=10,
            pickup_at=at("2026-12-02 11:00"), created_at=at(NOW),
        )
        # 같은 시각(11:00)에 3개는 넘고(남은 2개), 2개는 한도를 딱 채운다
        for quantity, accepted in [(3, False), (2, True)]:
            with self.subTest(quantity=quantity):
                if accepted:
                    self.check_accepted(quantity, "2026-12-02", "11:00")
                else:
                    self.check_rejected(
                        quantity, "2026-12-02", "11:00", "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."
                    )


class PrioTest(PickupBase):
    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_highest_priority_message_only(self):
        # Given: 한도 12개가 12-01 18:00에 이미 다 찼다(한도도 어길 수 있게)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)
        Reservation.objects.create(
            store=self.store, product=self.product, quantity=12,
            pickup_at=at("2026-12-01 18:00"), created_at=at(NOW),
        )
        qty_msg = "한 번에 1~10개까지 예약할 수 있습니다."
        date_msg = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
        hours_msg = "픽업 시각은 08:00~19:30 사이여야 합니다."
        lead_msg = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
        rows = [
            # (어긴 규칙, 수량, 날짜, 시각, 보여야 할 안내)
            ("수량+날짜범위+영업시간", 11, "2026-12-09", "07:00", qty_msg),
            ("날짜범위+영업시간", 2, "2026-12-09", "07:00", date_msg),
            ("영업시간+2시간", 2, "2026-12-01", "07:00", hours_msg),
            ("2시간+한도", 2, "2026-12-01", "15:00", lead_msg),
        ]
        for name, quantity, date, time, message in rows:
            with self.subTest(violated=name):
                self.check_rejected(quantity, date, time, message)
