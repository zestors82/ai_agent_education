"""회원가 계산 — 목록 · 상세 · 장바구니 · 주문 · 헤더 배너가 모두 여기를 부른다(업무 규칙 docs/rules-2.md P1~P4).

할인율은 운영 설정 MEMBER_DISCOUNT_RATES 한 곳에서만 읽는다. 화면 코드(뷰 · 템플릿)에는 할인율 숫자나 끝자리 처리 규칙을 적지 않는다.
"""

from django.conf import settings


def discount_rate(tier):
    """회원 등급의 할인율(%)."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


def unit_price(price, tier):
    """정가와 회원 등급으로 화면에 보일 단가(원)를 계산한다.

    할인율이 0인 등급(일반)은 정가 그대로다(P1). 할인하는 등급은 정가 × (100 − 할인율) ÷ 100에서 10원 미만을 버린다(P2).
    """
    rate = discount_rate(tier)
    if rate == 0:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10
