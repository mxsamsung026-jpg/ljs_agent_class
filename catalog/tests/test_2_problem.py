"""문제 2 재현 테스트: 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 화면의 장바구니 금액을 정답으로 옮기지 않는다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class PricingProblemTest(TestCase):
    def setUp(self):
        # Given: 호두 깜빠뉴(정가 4,350원)
        make_product("호두 깜빠뉴", make_category("빵", "bread", 1), price=4350, slug="walnut-campagne")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_matches_detail_price(self):
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")  # When: 골드, 2개 담아 주문
        self.assertEqual(seen["detail"], "3,910원")  # 규칙: 4,350 × 90 ÷ 100 = 3,915 → 10원 미만 버림
        self.assertEqual(seen["cart_unit"], seen["detail"], "장바구니 단가가 상세 회원가와 다르다")  # Then
        self.assertEqual(seen["cart_total"], seen["order_total"], "장바구니 합계가 주문 금액과 다르다")
        self.assertEqual(seen["cart_total"], "7,820원")  # 3,910 × 2

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_all_screens_follow_setting(self):
        # Given: 테스트 안에서만 할인율을 15%로 덮어쓴다(규칙: 4,350 × 85 ÷ 100 = 3,697.5 → 3,690원)
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")  # When
        report = follow_report(seen)
        following = sum(ok for ok, _ in report.values())
        self.assertEqual(following, 5, describe_follow(report))  # Then: 다섯 곳 모두 따름

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_read_from_setting_only(self):
        report = source_report()  # When: 앱 코드를 훑는다
        self.assertEqual(len(report["setting_reads"]), 1, f"설정 참조 {report['setting_reads']}")  # Then
        self.assertEqual(report["literals"], [], "화면 코드에 할인 숫자 · 문구를 직접 적은 곳이 있다")
