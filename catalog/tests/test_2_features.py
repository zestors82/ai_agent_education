"""문제 2 회귀 테스트 — 지킬 기능 (고치기 전후 모두 통과해야 한다).

맞다고 볼 값은 업무 규칙(docs/rules-2.md P1~P4)으로 계산했다. 지금 화면 값을 베끼지 않았다.
정답 데이터셋은 notes/keep-2.md, 번호는 harness/CONTRACT-2.md 「지킬 기능」 표를 따른다.
장바구니 단가가 규칙과 다른 알려진 버그(C1)는 test_2_problem.py가 맡는다. 여기서는 그 값을 정답으로 옮기지 않고,
목록 · 상세 · 주문 완료의 값과 「표시 단가 × 수량」의 관계만 본다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier
from reservations.tests.flow import frozen_now, make_pickup_store

GOLD_10 = {"basic": 0, "gold": 10}


class PlainTierTest(TestCase):
    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_sees_list_price_everywhere(self):
        # Given: 일반 등급, 정가 4,350원(끝자리가 있다) 상품 2개 → 목록 · 상세 · 장바구니 · 주문 모두 4,350원, 배너 없음
        cake = make_category("케이크", "cake", 1)
        make_product("호두 깜빠뉴", cake, price=4350, slug="walnut-campagne")
        # When
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="basic")
        # Then
        for screen in ("list", "detail", "cart_unit", "order_unit"):
            with self.subTest(screen=screen):
                self.assertEqual(seen[screen], "4,350원", f"일반 등급 {screen} 화면 단가 {seen[screen]} (기대 4,350원)")
        self.assertEqual(seen["banner"], "", f"일반 등급 헤더 배너 「{seen['banner']}」 (기대 배너 없음)")

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_keeps_price_and_amounts_2995(self):
        # Given: 일반 등급, 정가 2,995원 상품 3개 → 단가 2,995원 · 줄 금액 8,985원 · 배너 없음 (2,995 × 3 = 8,985)
        bread = make_category("식빵", "bread", 1)
        make_product("보리 식빵", bread, price=2995, slug="barley-loaf")
        # When
        seen = screen_prices(self.client, "barley-loaf", quantity=3, tier="basic")
        # Then
        expected = {
            "list": "2,995원", "detail": "2,995원", "cart_unit": "2,995원", "order_unit": "2,995원",
            "cart_line": "8,985원", "cart_total": "8,985원", "order_total": "8,985원", "banner": "",
        }
        for screen, want in expected.items():
            with self.subTest(screen=screen):
                self.assertEqual(seen[screen], want, f"일반 등급 {screen} 화면 {seen[screen]!r} (기대 {want!r})")

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_gold_differs_from_basic_for_same_product(self):
        # Given: 같은 정가 4,350원 상품을 골드 등급으로 → 3,910원 (4,350 × 90 ÷ 100 = 3,915 → 3,910). 장바구니 단가는 C1이 맡는다
        cake = make_category("케이크", "cake", 1)
        make_product("호두 깜빠뉴", cake, price=4350, slug="walnut-campagne")
        # When
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        # Then
        for screen in ("list", "detail", "order_unit"):
            with self.subTest(screen=screen):
                self.assertEqual(seen[screen], "3,910원", f"골드 등급 {screen} 화면 단가 {seen[screen]} (기대 3,910원)")


class GoldPriceTest(TestCase):
    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floor_to_10(self):
        # Given: 골드 · 할인율 10%. 정가 → 회원가: 4,350 → 3,910 (3,915에서 버림) · 5,000 → 4,500 · 2,990 → 2,690 (2,691에서 버림)
        cake = make_category("케이크", "cake", 1)
        rows = [("walnut-campagne", 4350, "3,910원"), ("five-k", 5000, "4,500원"), ("loaf-2990", 2990, "2,690원")]
        for slug, price, _ in rows:
            make_product(f"상품 {slug}", cake, price=price, slug=slug)
        with override_settings(MEMBER_DISCOUNT_RATES=GOLD_10):
            for slug, price, expected in rows:
                with self.subTest(price=price):
                    # When
                    seen = screen_prices(self.client, slug, quantity=1, tier="gold")
                    # Then: 목록 · 상세 · 주문 완료의 단가. 장바구니 단가는 C1이 맡는다
                    for screen in ("list", "detail", "order_unit"):
                        self.assertEqual(
                            seen[screen], expected,
                            f"정가 {price:,}원 골드 {screen} 화면 {seen[screen]} (기대 {expected})",
                        )


class LineAndTotalTest(TestCase):
    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_order_line_and_total(self):
        # Given: 골드 주문. 회원가 3,910원(정가 4,350원) · 4,500원(정가 5,000원)
        cake = make_category("케이크", "cake", 1)
        make_product("호두 깜빠뉴", cake, price=4350, slug="walnut-campagne")
        make_product("오천 빵", cake, price=5000, slug="five-k")
        cases = [
            # 3,910원 2개 → 줄 금액 7,820원 (3,910 × 2), 주문 금액 7,820원
            ([("walnut-campagne", 2)], {"walnut-campagne": "7,820원"}, "7,820원"),
            # 3,910원 2개 + 4,500원 1개 → 주문 금액 12,320원 (7,820 + 4,500)
            ([("walnut-campagne", 2), ("five-k", 1)], {"walnut-campagne": "7,820원", "five-k": "4,500원"}, "12,320원"),
        ]
        for adds, lines, total in cases:
            with self.subTest(order=adds):
                # When: 골드로 담아 주문한 뒤 주문 완료 화면을 읽는다
                set_tier(self.client, "gold")
                self.client.post("/cart/clear/")
                for slug, quantity in adds:
                    self.client.post(f"/cart/add/{slug}/", {"quantity": quantity})
                page = self.client.post("/order/", follow=True).content.decode("utf-8")
                # Then
                seen = {row["slug"]: row["line_total"] for row in _rows(page, "data-line")}
                self.assertEqual(seen, lines, f"주문 완료 화면 줄 금액 {seen} (기대 {lines})")
                self.assertEqual(_text(page, "order-total"), total, f"주문 금액 {_text(page, 'order-total')} (기대 {total})")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_cart_line_is_unit_times_quantity_and_total_is_sum(self):
        # Given: 골드, 정가 4,350원 2개 + 정가 5,000원 1개를 장바구니에 담는다 (규칙: 줄 금액 = 화면에 보이는 단가 × 수량)
        cake = make_category("케이크", "cake", 1)
        make_product("호두 깜빠뉴", cake, price=4350, slug="walnut-campagne")
        make_product("오천 빵", cake, price=5000, slug="five-k")
        set_tier(self.client, "gold")
        self.client.post("/cart/clear/")
        self.client.post("/cart/add/walnut-campagne/", {"quantity": 2})
        self.client.post("/cart/add/five-k/", {"quantity": 1})
        # When
        page = self.client.get("/cart/").content.decode("utf-8")
        # Then: 줄마다 단가 × 수량 = 줄 금액, 합계 = 줄 금액의 합 (보이는 숫자끼리의 관계)
        rows = _rows(page, "data-line")
        self.assertEqual(len(rows), 2, f"장바구니 줄 {len(rows)}개 (기대 2개)")
        for row in rows:
            with self.subTest(slug=row["slug"]):
                unit = int(row["unit_price"].replace(",", "").replace("원", ""))  # 화면 글자 「3,910원」을 숫자로
                want = f"{unit * int(row['quantity']):,}원"
                self.assertEqual(row["line_total"], want, f"{row['slug']} 줄 금액 {row['line_total']} (기대 단가 {row['unit_price']} × {row['quantity']}개 = {want})")
        want_total = f"{sum(int(row['line_total'].replace(',', '').replace('원', '')) for row in rows):,}원"
        self.assertEqual(_text(page, "cart-total"), want_total, f"장바구니 합계 {_text(page, 'cart-total')} (기대 줄 금액의 합 {want_total})")


class BannerTest(TestCase):
    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_rate_matches_rate_in_use(self):
        # Given: 할인율 10%인 골드 등급 → 「골드 회원 10% 할인」 (홈 · 목록 · 상세 · 장바구니 · 주문 완료 화면)
        cake = make_category("케이크", "cake", 1)
        make_product("호두 깜빠뉴", cake, price=4350, slug="walnut-campagne")
        with override_settings(MEMBER_DISCOUNT_RATES=GOLD_10):
            # When
            seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
            pages = {url: self.client.get(url).content.decode("utf-8") for url in ("/", "/products/", "/products/walnut-campagne/", "/cart/")}
            self.client.post("/cart/add/walnut-campagne/", {"quantity": 1})
            pages["주문 완료"] = self.client.post("/order/", follow=True).content.decode("utf-8")
            # Then
            self.assertEqual(seen["banner"], "골드 회원 10% 할인", f"배너 「{seen['banner']}」 (기대 「골드 회원 10% 할인」)")
            for screen, html in pages.items():
                with self.subTest(screen=screen):
                    self.assertEqual(_text(html, "member-banner"), "골드 회원 10% 할인", f"{screen} 화면 배너 「{_text(html, 'member-banner')}」 (기대 「골드 회원 10% 할인」)")

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_on_reservation_screens(self):
        # Given: 골드 등급 · 할인율 10%, 예약 가능한 매장과 상품 (새 예약 화면과 예약 완료 화면의 헤더 배너도 같은 문구)
        cake = make_category("케이크", "cake", 1)
        make_product("호두 깜빠뉴", cake, price=4350, slug="walnut-campagne")
        store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        with override_settings(MEMBER_DISCOUNT_RATES=GOLD_10):
            set_tier(self.client, "gold")
            # When
            new_page = self.client.get("/reservations/new/").content.decode("utf-8")
            with frozen_now("2026-12-01 14:00"):
                done_page = self.client.post(
                    "/reservations/new/",
                    {"store": store.pk, "product": "walnut-campagne", "quantity": 1, "pickup_date": "2026-12-02", "pickup_time": "11:00"},
                ).content.decode("utf-8")
            # Then
            self.assertTrue(_text(done_page, "result-message").startswith("예약 완료"), "예약 완료 화면이 열리지 않았다")
            for screen, html in {"새 예약": new_page, "예약 완료": done_page}.items():
                with self.subTest(screen=screen):
                    self.assertEqual(_text(html, "member-banner"), "골드 회원 10% 할인", f"{screen} 화면 배너 「{_text(html, 'member-banner')}」 (기대 「골드 회원 10% 할인」)")
