"""문제 1 회귀 테스트 — 지킬 기능 (고치기 전후 모두 통과해야 한다).

맞다고 볼 값은 업무 규칙(docs/rules-1.md)으로 계산했다. 지금 화면 값을 베끼지 않았다.
정답 데이터셋은 notes/keep-1.md, 번호는 harness/CONTRACT-1.md 「지킬 기능」 표를 따른다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

RATING_HEAD = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


class ListTestCase(TestCase):
    def rows(self, url="/products/"):
        return read_rows(self.client.get(url).content)

    def one(self, name):
        return by_name(self.rows())[name]

    def detail_rating(self, product):
        html = self.client.get(f"/products/{product.slug}/").content.decode("utf-8")
        found = RATING_HEAD.search(html)
        return " ".join(found.group(1).split()) if found else None


class ActiveOnlyTest(ListTestCase):
    def _check(self, active, inactive):
        cake = make_category("케이크", "cake", 1)
        for i in range(active):
            make_product(f"판매 상품 {i}", cake)
        for i in range(inactive):
            make_product(f"중지 상품 {i}", cake, is_active=False)
        shown = names(self.rows())
        self.assertEqual(len(shown), active, f"판매 중 {active}개 + 판매 중지 {inactive}개 → 목록 {len(shown)}줄 (기대 {active}줄)")
        self.assertFalse([n for n in shown if n.startswith("중지")], f"판매 중지 상품이 목록에 보인다: {shown}")

    # 판매 중인 상품만 목록에 보인다
    def test_r1_active_only_3_of_4(self):
        self._check(3, 1)

    # 판매 중인 상품만 목록에 보인다
    def test_r1_active_only_5_of_6(self):
        self._check(5, 1)


class OrderTest(ListTestCase):
    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_then_name(self):
        cake, bread = make_category("케이크", "cake", 1), make_category("식빵", "bread", 2)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        make_product("우유 식빵", bread)
        self.assertEqual(names(self.rows()), ["녹차 롤", "호두 롤", "우유 식빵"], "종류 순서 → 이름 가나다순 3줄")

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_beats_name(self):
        first, second = make_category("케이크", "cake", 1), make_category("떡", "rice", 2)
        make_product("호두 롤", first)
        make_product("가래떡", second)
        self.assertEqual(names(self.rows()), ["호두 롤", "가래떡"], "종류(1)의 호두 롤이 종류(2)의 가래떡보다 먼저(이름순이 아니다)")

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_registered_in_scrambled_order(self):
        cake, bread = make_category("케이크", "cake", 1), make_category("식빵", "bread", 2)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        self.assertEqual(names(self.rows()), ["녹차 롤", "호두 롤", "우유 식빵"], "등록 순서를 뒤섞어도 종류 순서 → 이름순 3줄")


class IngredientsTest(ListTestCase):
    def _ingredients(self, ingredient_names):
        cake = make_category("케이크", "cake", 1)
        make_product("시험 롤", cake, ingredients=ingredient_names)
        return self.one("시험 롤")["ingredients"]

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_three_ingredients_shown_all(self):
        self.assertEqual(self._ingredients(["밀가루", "달걀", "버터"]), "달걀, 밀가루, 버터", "재료 3개는 줄이지 않는다")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_four_ingredients_plus_1(self):
        self.assertEqual(self._ingredients(["호두", "버터", "밀가루", "달걀"]), "달걀, 밀가루, 버터 외 1개", "재료 4개 → 3개 + 외 1개")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_five_ingredients_plus_2(self):
        self.assertEqual(
            self._ingredients(["호두", "버터", "밀가루", "설탕", "달걀"]), "달걀, 밀가루, 버터 외 2개", "재료 5개 → 3개 + 외 2개"
        )

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_sorted_by_name_not_insertion_order(self):
        self.assertEqual(self._ingredients(["호두", "달걀", "버터"]), "달걀, 버터, 호두", "넣은 순서(호두 → 달걀 → 버터)와 달리 가나다순")


class StockTest(ListTestCase):
    # 재고는 영업 중인 매장의 수량만 더한다
    def test_r4_only_open_stores_summed(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam, suwon = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        make_product("호두 롤", cake, stocks=[(main, 3), (gangnam, 4), (suwon, 10)], reviews=[4, 5, (1, True)])
        self.assertEqual(self.one("호두 롤")["stock"], "7개", "영업 3개 + 4개 (휴업 10개 제외)")

    # 재고는 영업 중인 매장의 수량만 더한다
    def test_r4_closed_store_only_is_soldout(self):
        cake = make_category("케이크", "cake", 1)
        main, suwon = make_store("본점"), make_store("수원점", is_open=False)
        make_product("호두 롤", cake, stocks=[(main, 0), (suwon, 5)])
        self.assertEqual(self.one("호두 롤")["stock"], "품절", "휴업 매장에만 재고 5개 → 영업 매장 합 0개")

    # 재고가 없으면 「품절」로 보인다
    def test_r8_zero_stock_is_soldout(self):
        cake = make_category("케이크", "cake", 1)
        make_product("호두 롤", cake, stocks=[(make_store("본점"), 0)])
        self.assertEqual(self.one("호두 롤")["stock"], "품절", "영업 매장 재고 0개")

    # 재고가 없으면 「품절」로 보인다
    def test_r8_one_stock_is_not_soldout(self):
        cake = make_category("케이크", "cake", 1)
        make_product("호두 롤", cake, stocks=[(make_store("본점"), 1)])
        self.assertEqual(self.one("호두 롤")["stock"], "1개", "영업 매장 재고 1개")


class RatingTest(ListTestCase):
    def _rating(self, reviews):
        cake = make_category("케이크", "cake", 1)
        make_product("호두 롤", cake, reviews=reviews)
        return self.one("호두 롤")["rating"]

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_hidden_excluded_and_half_up(self):
        self.assertEqual(self._rating([4, 4, 5, 4, (1, True)]), "4.3 (4)", "보이는 4개 평균 4.25 → 4.3, 숨김 1점 제외")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_average_rounds_down_below_half(self):
        self.assertEqual(self._rating([5, 4, 4, 4, 4]), "4.2 (5)", "평균 21÷5 = 4.2")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_no_reviews(self):
        self.assertEqual(self._rating([]), "리뷰 없음", "리뷰 0개")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_only_hidden_reviews(self):
        self.assertEqual(self._rating([(3, True)]), "리뷰 없음", "숨김 리뷰 1개뿐")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_single_review(self):
        self.assertEqual(self._rating([5]), "5.0 (1)", "5점 리뷰 1개")


class LinkTest(ListTestCase):
    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        cake = make_category("케이크", "cake", 1)
        make_product("녹차 롤", cake, slug="cake-001")
        href = self.one("녹차 롤")["href"]
        self.assertEqual(href, "/products/cake-001/", "slug cake-001 상품의 링크")
        response = self.client.get(href)
        self.assertContains(response, "녹차 롤", msg_prefix="링크를 열었는데 그 상품이 아니다")


class FreshnessTest(ListTestCase):
    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_and_review_change_shows_at_once(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("호두 롤", cake, stocks=[(main, 3), (gangnam, 4)], reviews=[4, 4])
        before = self.one("호두 롤")
        self.assertEqual((before["stock"], before["rating"]), ("7개", "4.0 (2)"), "바꾸기 전: 재고 3 + 4개, 리뷰 4 · 4점")
        Stock.objects.filter(store=main, product=product).update(quantity=8)
        Review.objects.create(product=product, rating=5)
        after = self.one("호두 롤")
        self.assertEqual(after["stock"], "12개", "본점 재고 3 → 8개로 바꾼 뒤 8 + 4개")
        self.assertEqual(after["rating"], "4.3 (3)", "5점 리뷰를 더한 뒤 (4+4+5)÷3 = 4.33")


class DetailRatingTest(ListTestCase):
    # 상품 상세의 별점도 목록과 같게 보인다
    def test_r9_detail_rating_matches_list(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("호두 롤", cake, reviews=[4, 4, 5, 4, (1, True)])
        self.assertEqual(self.detail_rating(product), "4.3 (4)", "상세의 별점: 보이는 4개 평균 4.25, 숨김 1점 제외")
        self.assertEqual(self.one("호두 롤")["rating"], self.detail_rating(product), "목록과 상세의 별점이 다르다")

    # 상품 상세의 별점도 목록과 같게 보인다
    def test_r9_detail_no_reviews(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("호두 롤", cake)
        self.assertEqual(self.detail_rating(product), "리뷰 없음", "리뷰 0개인 상품의 상세")


class CategoryColumnTest(ListTestCase):
    # 목록의 종류 칸에 그 상품의 종류 이름이 보인다
    def test_r10_category_name_column(self):
        cake, bread = make_category("케이크", "cake", 1), make_category("식빵", "bread", 2)
        make_product("녹차 롤", cake)
        make_product("우유 식빵", bread)
        rows = by_name(self.rows())
        self.assertEqual((rows["녹차 롤"]["category"], rows["우유 식빵"]["category"]), ("케이크", "식빵"), "종류 칸")


class CategoryFilterTest(ListTestCase):
    # 종류 필터에 그 종류의 판매 중인 상품 수가 보인다
    def test_r11_filter_shows_active_count(self):
        cake, bread = make_category("케이크", "cake", 1), make_category("식빵", "bread", 2)
        make_product("녹차 롤", cake)
        make_product("호두 롤", cake)
        make_product("중지 롤", cake, is_active=False)
        make_product("우유 식빵", bread)
        html = self.client.get("/products/").content.decode("utf-8")
        self.assertIn("케이크 (2)", html, "케이크 판매 중 2개 + 중지 1개 → 필터에 (2)")
        self.assertIn("식빵 (1)", html, "식빵 판매 중 1개 → 필터에 (1)")
