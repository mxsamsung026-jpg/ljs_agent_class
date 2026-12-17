"""문제 3 재현 테스트: 고치기 전에는 실패하는 것이 맞고, 고친 뒤 통과해야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다(지금 화면 값이 아니다).
공통 조건: 본점 08:00~20:00 · 월요일 휴무 · 상품 호두 깜빠뉴 · 지금 = 2026-12-01(화) 14:00 (서울 시각).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"


class PickupProblemBase(TestCase):
    def setUp(self):
        # Given: 본점(08:00~20:00, 월요일 휴무)과 상품 호두 깜빠뉴
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread", 1), slug=SLUG)

    def reserve_at(self, quantity, date, time):
        with frozen_now(NOW):
            return reserve(self.client, self.store, SLUG, quantity, date, time)


class ClosedWeekdayTest(PickupProblemBase):
    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_rejected_and_other_weekday_accepted(self):
        # 월요일(12-07)은 거절 · 저장 0건, 일요일(12-06)은 예약 완료
        with self.subTest(date="2026-12-07 월요일"):
            result = self.reserve_at(2, "2026-12-07", "11:00")  # When
            self.assertEqual(result["message"], "선택한 날(월요일)은 본점 휴무일입니다.")  # Then
            self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0})
        with self.subTest(date="2026-12-06 일요일"):
            result = self.reserve_at(2, "2026-12-06", "11:00")
            self.assertTrue(result["ok"], result["message"])
            self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})


class DailyLimitTest(PickupProblemBase):
    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_the_day_total(self):
        # Given: 한도 12개, 12-02 11:00에 이미 10개
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)
        Reservation.objects.create(
            store=self.store, product=self.product, quantity=10,
            pickup_at=at("2026-12-02 11:00"), created_at=at(NOW),
        )
        # 12:00에 3개는 남은 수량 2개로 거절, 2개는 한도를 딱 채워 받는다
        with self.subTest(quantity=3):
            result = self.reserve_at(3, "2026-12-02", "12:00")  # When
            self.assertEqual(result["message"], "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).")  # Then
            self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 0})
        with self.subTest(quantity=2):
            result = self.reserve_at(2, "2026-12-02", "12:00")
            self.assertTrue(result["ok"], result["message"])
            self.assertEqual(saved_counts(), {"reservations": 2, "notifications": 1})
