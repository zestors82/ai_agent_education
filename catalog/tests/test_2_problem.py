"""문제 2 재현 테스트 — 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다.

C1: 장바구니 단가가 상세 회원가와 다르다(알려진 버그). 규칙 P2 · P3으로 계산한 값은 회원가 3,910원 · 합계 7,820원이다.
G1 · G2: 할인율 설정 한 곳만 바꿔도 모든 화면이 따라가야 하고, 화면 코드에 할인 숫자를 적지 않아야 한다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class CartPriceTest(TestCase):
    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_equals_detail_price(self):
        # Given: 골드, 호두 깜빠뉴(정가 4,350원) 2개 → 회원가 3,910원 (4,350 × 90 ÷ 100 = 3,915 → 3,910), 합계 7,820원 (3,910 × 2)
        cake = make_category("케이크", "cake", 1)
        make_product("호두 깜빠뉴", cake, price=4350, slug="walnut-campagne")
        # When
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        # Then: 장바구니 단가 = 상세 회원가 = 3,910원, 장바구니 합계 = 주문 금액 = 7,820원
        self.assertEqual(seen["detail"], "3,910원", f"상세 회원가 {seen['detail']} (기대 3,910원)")
        self.assertEqual(seen["cart_unit"], seen["detail"], f"장바구니 단가 {seen['cart_unit']} (기대 상세 회원가 {seen['detail']})")
        self.assertEqual(seen["cart_total"], seen["order_total"], f"장바구니 합계 {seen['cart_total']} (기대 주문 금액 {seen['order_total']})")
        self.assertEqual(seen["cart_total"], "7,820원", f"장바구니 합계 {seen['cart_total']} (기대 7,820원)")


class FollowSettingTest(TestCase):
    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_all_screens_follow_setting(self):
        # Given: 골드, 호두 깜빠뉴(정가 4,350원) 2개, 할인율 15% → 4,350 × 85 ÷ 100 = 3,697.5 → 3,690원, 배너 「골드 회원 15% 할인」
        cake = make_category("케이크", "cake", 1)
        make_product("호두 깜빠뉴", cake, price=4350, slug="walnut-campagne")
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            # When
            report = follow_report(screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold"))
        # Then: 목록 · 상세 · 장바구니 · 주문 · 헤더 배너 다섯 곳 모두 따른다(5/5)
        following = sum(ok for ok, _ in report.values())
        self.assertEqual(following, len(report), describe_follow(report))


class SourceTest(TestCase):
    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_one_setting_read_and_no_literals(self):
        # Given: 앱 코드(catalog/의 .py, templates/의 .html)
        # When
        found = source_report()
        # Then: 설정 참조 1곳, 하드코딩 0곳
        self.assertEqual(len(found["setting_reads"]), 1, f"설정 참조 {len(found['setting_reads'])}곳 (기대 1곳): {found['setting_reads']}")
        self.assertEqual(len(found["literals"]), 0, f"하드코딩 {len(found['literals'])}곳 (기대 0곳): {found['literals']}")
