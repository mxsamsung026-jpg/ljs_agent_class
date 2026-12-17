"""문제 1 회귀 테스트: 상품 목록을 고치기 전후에 바뀌면 안 되는 기능.

맞다고 볼 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 화면 글자(표의 칸)로 확인한다.
테스트 이름의 번호(r1 ...)는 harness/CONTRACT-1.md 「지킬 기능」 표의 번호다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows


def list_rows(testcase, url="/products/"):
    response = testcase.client.get(url)
    testcase.assertEqual(response.status_code, 200)
    return read_rows(response.content)


def one_row(testcase, product):
    """상품 하나가 만든 행을 목록에서 찾는다."""
    rows = {row["slug"]: row for row in list_rows(testcase)}
    testcase.assertIn(product.slug, rows, f"목록에 {product.name} 행이 없다")
    return rows[product.slug]


class R1ActiveOnlyTest(TestCase):
    # 판매 중인 상품만 목록에 보인다
    def test_r1_inactive_product_is_hidden(self):
        cake = make_category("케이크", "cake", 1)
        for i in range(5):
            make_product(f"판매 중 {i}", cake)
        make_product("판매 중지 상품", cake, is_active=False)
        rows = list_rows(self)
        self.assertEqual(len(rows), 5, f"판매 중 5개 + 판매 중지 1개 → {len(rows)}줄(5줄이어야 한다)")
        self.assertNotIn("판매 중지 상품", names(rows))

    # 판매 중인 상품만 목록에 보인다
    def test_r1_inactive_product_is_hidden_in_category_filter(self):
        cake = make_category("케이크", "cake", 1)
        make_product("보이는 케이크", cake)
        make_product("중지 케이크", cake, is_active=False)
        self.assertEqual(names(list_rows(self, "/products/?category=cake")), ["보이는 케이크"])


class R2OrderTest(TestCase):
    def setUp(self):
        # 일부러 종류 이름순 · 등록순과 표시 순서가 다르게 만든다: 식빵(2)을 먼저 등록, 케이크(1)가 앞
        self.bread = make_category("식빵", "bread", 2)
        self.cake = make_category("케이크", "cake", 1)
        make_product("우유 식빵", self.bread)
        make_product("호두 롤", self.cake)
        make_product("녹차 롤", self.cake)

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_then_name_order(self):
        self.assertEqual(names(list_rows(self)), ["녹차 롤", "호두 롤", "우유 식빵"])

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_filter_keeps_name_order(self):
        self.assertEqual(names(list_rows(self, "/products/?category=cake")), ["녹차 롤", "호두 롤"])
        self.assertEqual(names(list_rows(self, "/products/?category=bread")), ["우유 식빵"])


class R3IngredientsTest(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", 1)

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_three_ingredients_are_all_shown_sorted(self):
        product = make_product("재료 3개", self.cake, ingredients=["호두", "버터", "밀가루"])
        self.assertEqual(one_row(self, product)["ingredients"], "밀가루, 버터, 호두")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_four_ingredients_show_three_and_rest(self):
        product = make_product("재료 4개", self.cake, ingredients=["호두", "버터", "밀가루", "설탕"])
        self.assertEqual(one_row(self, product)["ingredients"], "밀가루, 버터, 설탕 외 1개")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_five_ingredients_example_in_rules(self):
        product = make_product("재료 5개", self.cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        self.assertEqual(one_row(self, product)["ingredients"], "달걀, 밀가루, 버터 외 2개")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_fewer_than_three_and_none(self):
        two = make_product("재료 2개", self.cake, ingredients=["호두", "버터"])
        none = make_product("재료 없음", self.cake)
        rows = {row["slug"]: row for row in list_rows(self)}
        self.assertEqual(rows[two.slug]["ingredients"], "버터, 호두")
        self.assertEqual(rows[none.slug]["ingredients"], "")


class R4StockTest(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", 1)
        self.open1 = make_store("본점")
        self.open2 = make_store("강남점")
        self.closed = make_store("수원점", is_open=False)

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_closed_store_stock_is_not_added(self):
        product = make_product("재고 상품", self.cake, stocks=[(self.open1, 3), (self.open2, 4), (self.closed, 10)])
        self.assertEqual(one_row(self, product)["stock"], "7개")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_only_closed_store_stock_is_soldout(self):
        product = make_product("휴업 재고만", self.cake, stocks=[(self.open1, 0), (self.closed, 5)])
        self.assertEqual(one_row(self, product)["stock"], "품절")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_zero_is_soldout_and_one_is_shown(self):
        zero = make_product("재고 0", self.cake, stocks=[(self.open1, 0)])
        one = make_product("재고 1", self.cake, stocks=[(self.open1, 1)])
        rows = {row["slug"]: row for row in list_rows(self)}
        self.assertEqual(rows[zero.slug]["stock"], "품절")
        self.assertEqual(rows[one.slug]["stock"], "1개")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_no_stock_rows_is_soldout(self):
        product = make_product("재고 행 없음", self.cake)
        self.assertEqual(one_row(self, product)["stock"], "품절")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_is_not_inflated_by_reviews(self):
        # 재고와 리뷰가 함께 있어도 합계는 그대로다(리뷰 수만큼 부풀면 안 된다)
        product = make_product("재고 + 리뷰", self.cake, stocks=[(self.open1, 3), (self.open2, 4)], reviews=[5, 4, 3])
        self.assertEqual(one_row(self, product)["stock"], "7개")


class R5RatingTest(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", 1)

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_half_rounds_up_and_hidden_review_is_excluded(self):
        # 보이는 4, 4, 5, 4 → 평균 4.25 → 4.3 (숨김 1점은 뺀다). Python round는 4.2라서 틀린다
        product = make_product("별점 상품", self.cake, reviews=[4, 4, 5, 4, (1, True)])
        self.assertEqual(one_row(self, product)["rating"], "4.3 (4)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_below_half_stays(self):
        # 4, 4, 4, 4, 5 → 평균 4.2(올림 경계 아래)
        product = make_product("4.2 상품", self.cake, reviews=[4, 4, 4, 4, 5])
        self.assertEqual(one_row(self, product)["rating"], "4.2 (5)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_single_review_shows_one_decimal(self):
        product = make_product("리뷰 1개", self.cake, reviews=[5])
        self.assertEqual(one_row(self, product)["rating"], "5.0 (1)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_no_visible_review_is_no_review(self):
        none = make_product("리뷰 0개", self.cake)
        hidden_only = make_product("숨김만", self.cake, reviews=[(2, True)])
        rows = {row["slug"]: row for row in list_rows(self)}
        self.assertEqual(rows[none.slug]["rating"], "리뷰 없음")
        self.assertEqual(rows[hidden_only.slug]["rating"], "리뷰 없음")


class R6LinkTest(TestCase):
    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("링크 상품", cake, slug="cake-001")
        row = one_row(self, product)
        self.assertEqual(row["href"], "/products/cake-001/")
        detail = self.client.get(row["href"])
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, "링크 상품")


class R7FreshTest(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", 1)
        self.open1 = make_store("본점")
        self.open2 = make_store("강남점")
        self.product = make_product("바뀌는 상품", self.cake, stocks=[(self.open1, 3), (self.open2, 4)], reviews=[4])

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_change_shows_on_next_request(self):
        self.assertEqual(one_row(self, self.product)["stock"], "7개")  # 먼저 한 번 열어 본다
        Stock.objects.filter(store=self.open1, product=self.product).update(quantity=8)
        self.assertEqual(one_row(self, self.product)["stock"], "12개")  # 8 + 4

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_review_change_shows_on_next_request(self):
        self.assertEqual(one_row(self, self.product)["rating"], "4.0 (1)")
        Review.objects.create(product=self.product, rating=5)
        self.assertEqual(one_row(self, self.product)["rating"], "4.5 (2)")
        Review.objects.filter(product=self.product, rating=5).update(is_hidden=True)
        self.assertEqual(one_row(self, self.product)["rating"], "4.0 (1)")


class R8DetailRatingTest(TestCase):
    """새 기능: 상세의 별점은 목록의 별점과 같은 속성을 쓴다(수정 때 함께 바뀐다)."""

    def setUp(self):
        self.cake = make_category("케이크", "cake", 1)

    def detail_rating(self, product):
        html = self.client.get(f"/products/{product.slug}/").content.decode("utf-8")
        match = re.search(r'<h2>리뷰\s*<span class="muted">(.*?)</span>', html)
        self.assertIsNotNone(match, "상세 화면에 리뷰 제목 줄이 없다")
        return match.group(1).strip()

    # 상품 상세의 별점도 목록과 같게 보인다
    def test_r8_detail_rating_matches_list(self):
        product = make_product("별점 상품", self.cake, reviews=[4, 4, 5, 4, (1, True)])
        self.assertEqual(self.detail_rating(product), "4.3 (4)")
        self.assertEqual(self.detail_rating(product), one_row(self, product)["rating"])

    # 상품 상세의 별점도 목록과 같게 보인다
    def test_r8_detail_rating_without_visible_review(self):
        none = make_product("리뷰 0개", self.cake)
        hidden_only = make_product("숨김만", self.cake, reviews=[(2, True)])
        single = make_product("리뷰 1개", self.cake, reviews=[5])
        self.assertEqual(self.detail_rating(none), "리뷰 없음")
        self.assertEqual(self.detail_rating(hidden_only), "리뷰 없음")
        self.assertEqual(self.detail_rating(single), "5.0 (1)")
