"""문제 1 재현 테스트: 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products, make_store


def count_queries(testcase, url="/products/"):
    with CaptureQueriesContext(connection) as captured:
        response = testcase.client.get(url)
    testcase.assertEqual(response.status_code, 200)
    return len(captured)


class G1QueryCountTest(TestCase):
    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_does_not_grow_with_products(self):
        category = make_category("대량", "bulk", display_order=99)
        stores = [make_store(), make_store(), make_store(is_open=False)]
        make_products(5, category=category, stores=stores)
        small = count_queries(self)
        make_products(20, category=category, stores=stores)  # 합쳐서 25개
        large = count_queries(self)
        self.assertEqual(
            large,
            small,
            f"상품 5개 → 쿼리 {small}개, 상품 25개 → 쿼리 {large}개({large - small}개 증가). 증가 0이어야 한다",
        )
        self.assertLessEqual(large, 8, f"상품 25개 → 쿼리 {large}개(8개 이하여야 한다)")
