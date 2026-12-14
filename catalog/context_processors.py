"""모든 화면에 회원 등급을 넘긴다(머리글의 등급 선택과 배너, 상품 목록의 회원가 칸에서 쓴다)."""

from catalog import pricing

TIER_LABELS = {"basic": "일반", "gold": "골드"}


def member(request):
    tier = request.session.get("member_tier", "basic")
    return {
        "member_tier": tier,
        "member_tier_label": TIER_LABELS.get(tier, "일반"),
        "member_discount_rate": pricing.discount_rate(tier),  # 배너에 적는 할인율(P4) — 실제 적용하는 값과 같은 곳에서 읽는다
        "show_member_price": tier != "basic",
        "cart_count": sum(request.session.get("cart", {}).values()),
    }
