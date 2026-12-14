"""문제 1 재현 테스트 — 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다.

번호와 통과 조건은 harness/CONTRACT-1.md 「재현 테스트」 표를 따른다.
"""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_products


class QueryCountTest(TestCase):
    def open_list(self):
        with CaptureQueriesContext(connection) as captured:
            self.client.get("/products/")
        return len(captured.captured_queries)

    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_independent_of_product_count(self):
        make_products(5)
        few = self.open_list()
        make_products(20)
        many = self.open_list()
        self.assertEqual(many - few, 0, f"상품 5개 → 쿼리 {few}개, 상품 25개 → 쿼리 {many}개({many - few}개 증가)")
        self.assertLessEqual(many, 8, f"상품 25개 → 쿼리 {many}개 (기대 8개 이하)")
