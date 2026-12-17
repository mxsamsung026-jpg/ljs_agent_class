"""문제 2 회귀 테스트: 회원가를 고치기 전후에 바뀌면 안 되는 기능.

맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 화면 글자(금액 · 배너 문구)로 확인한다.
테스트 이름의 번호(p1 ...)는 harness/CONTRACT-2.md 「지킬 기능」 표의 번호다.
정답 데이터셋(notes/keep-2.md)의 한 줄 = subTest 한 행.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices, set_tier


class PricingFeaturesTest(TestCase):
    def setUp(self):
        # Given: 정가 4,350원 · 5,000원 · 2,995원 상품
        bread = make_category("빵", "bread", 1)
        make_product("호두 깜빠뉴", bread, price=4350, slug="walnut")
        make_product("버터 식빵", bread, price=5000, slug="butter")
        make_product("소금빵", bread, price=2995, slug="salt")

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_tier_sees_list_price(self):
        rows = [  # Given: 정답 데이터셋 한 줄 = 한 행 (이름, 상품, 등급, 수량, 화면 → 정답)
            ("정가 4,350원 일반", "walnut", "basic", 2,
             {"list": "4,350원", "detail": "4,350원", "cart_unit": "4,350원", "order_unit": "4,350원"}),
            ("같은 상품 골드", "walnut", "gold", 2,
             {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),
            ("일반 2,995원 3개", "salt", "basic", 3,
             {"cart_unit": "2,995원", "cart_line": "8,985원", "banner": ""}),
        ]
        for label, slug, tier, quantity, expected in rows:
            with self.subTest(row=label):
                seen = screen_prices(self.client, slug, quantity=quantity, tier=tier)  # When: 제공 도구로 화면을 연다
                for screen, text in expected.items():
                    self.assertEqual(seen[screen], text, f"{label}: {screen} 화면")  # Then: 보이는 금액 · 문구

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floors_to_10won(self):
        for slug, expected in [("walnut", "3,910원"), ("butter", "4,500원")]:  # Given: 정답 데이터셋 한 줄 = 한 행
            with self.subTest(slug=slug):
                seen = screen_prices(self.client, slug, tier="gold")  # When: 제공 도구로 화면을 연다
                self.assertEqual(seen["detail"], expected)  # Then: 상세 회원가
                self.assertEqual(seen["list"], expected)  # Then: 목록 회원가
                self.assertEqual(seen["order_unit"], expected)  # Then: 주문 단가

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_order_line_is_unit_times_quantity(self):
        # Given: 골드 주문, 회원가 3,910원 상품 2개
        # When: 제공 도구로 주문까지 따라 한다
        seen = screen_prices(self.client, "walnut", quantity=2, tier="gold")
        self.assertEqual(seen["order_total"], "7,820원")  # Then: 줄 금액(= 한 줄짜리 주문 금액) 3,910 × 2

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-002
    def test_p3_order_total_sums_lines(self):
        # Given: 골드 등급, 3,910원 상품 2개 + 4,500원 상품 1개를 담는다
        set_tier(self.client, "gold")
        self.client.post("/cart/clear/")
        self.client.post("/cart/add/walnut/", {"quantity": 2})
        self.client.post("/cart/add/butter/", {"quantity": 1})
        page = self.client.post("/order/", follow=True)  # When: 주문한다
        self.assertContains(page, "12,320원")  # Then: 주문 금액 7,820 + 4,500

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_shows_applied_rate(self):
        # Given: 할인율 10%인 골드 등급(운영 설정 그대로)
        seen = screen_prices(self.client, "walnut", tier="gold")  # When: 제공 도구로 화면을 연다
        self.assertEqual(seen["banner"], "골드 회원 10% 할인")  # Then: 배너 문구
