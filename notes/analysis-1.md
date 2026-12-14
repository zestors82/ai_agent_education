# 문제 1 상품 목록 — 원인 분석 (코드는 고치지 않았다)

## 1. 왜 느린가

요청 주소에서 따라간 길: `/products/` → `catalog/urls.py:9` → `catalog/views.py:27 product_list` → `templates/catalog/product_list.html` → `catalog/models.py:Product`.

뷰는 상품을 쿼리 1번으로 가져오고(`views.py:29`), 템플릿이 상품마다 아래를 읽는다. 읽을 때마다 쿼리가 새로 나간다.

| 템플릿 줄 | 읽는 값 | 쿼리 | 근거 |
|---|---|---|---|
| `product_list.html:20` | `product.category.name` | 1개 — 종류를 따로 가져온다(`select_related` 없음) | `views.py:29` |
| `product_list.html:23` | `product.ingredient_names` | 1개 — 재료 | `models.py:54` `self.ingredients.order_by("name")` |
| `product_list.html:24` | `product.stock_total` | 1개 — 재고 합 | `models.py:62` `self.stocks.filter(...).aggregate(...)` |
| `product_list.html:27` | `product.rating_summary` | **2개** — 한 줄에서 두 번 읽는다(`== '리뷰 없음'` 비교, 값 출력) | `models.py:68` `self.reviews.filter(...).aggregate(...)` |

상품 1개당 1 + 1 + 1 + 2 = **5개**. 재료 · 재고 · 평점은 `.filter()` · `.order_by()` · `.aggregate()`를 부르므로 미리 불러온 값(prefetch)이 있어도 쓰지 않고 매번 DB에 간다.

상품과 무관한 고정 쿼리:

- 상품 목록 1개: `product_list.html:5`의 `products|length`가 한 번 가져와 저장하고, 아래 반복문이 그 결과를 쓴다
- 종류 필터 1개: `views.py:37` `category_nav()`
- 종류를 골랐을 때만 +1개: `views.py:33` `get_object_or_404(Category)`

세션은 쿠키가 없으면 DB를 읽지 않는다(`context_processors.py`). 측정은 쿠키 없이 했다.

### 계산한 쿼리 수 vs 잰 쿼리 수

| 화면 | 상품 수 | 계산 (5 × 상품 + 고정) | 잰 쿼리 수 |
|---|---|---|---|
| 케이크 | 20 | 5×20 + 3 = 103 | 103 |
| 식빵·하드빵 | 120 | 5×120 + 3 = 603 | 603 |
| 전체 | 600 | 5×600 + 2 = 3,002 | 3,002 |

세 화면 모두 맞는다. 원인으로 본다. → 쿼리 수가 상품 수에 비례하는 문제(N+1)이고, 시간(52.8 → 293.8 → 1,464.9ms)도 쿼리 수를 따라간다.

## 2. 어떻게 고치나 — 두 방법

| | 방법 A. 쿼리로 합계를 미리 구한다 (annotate) | 방법 B. 연관 데이터를 한 번에 불러오고, 모델 속성이 그 값을 파이썬에서 계산한다 (prefetch) |
|---|---|---|
| 내용 | 뷰에서 재고 합 · 별점 합 · 리뷰 수를 `annotate`로 구하고, 템플릿이 그 값을 읽는다 | 뷰에서 종류는 `select_related`, 재료 · 재고(영업 매장만) · 리뷰(숨김 제외)는 `Prefetch`로 가져온다. `ingredient_names` · `stock_total` · `rating_summary`는 가져온 값을 파이썬으로 더하고 센다 |
| 바꾸는 파일 | `catalog/views.py` · `templates/catalog/product_list.html`(2개) — 반올림 표시(R5)와 「품절」 판단을 템플릿이나 뷰에 다시 써야 하므로 `models.py`도 손댈 가능성이 크다 | `catalog/views.py` · `catalog/models.py`(2개), 템플릿은 그대로 |
| 위험 | 재고와 리뷰를 한 쿼리에서 함께 `Sum`하면 행이 곱해져 합이 틀린다(재고 3개 × 리뷰 4개 → 12배). 서브쿼리로 풀어야 한다. R3 · R5 표시 규칙이 두 곳으로 갈라진다 | `.filter()`를 `.all()`로 바꾸므로, 가져오지 않은 곳에서 부르면 쿼리가 다시 늘어난다(상세 화면이 부르는 `rating_summary`는 영향) |
| 쿼리 수(예상) | 4~5개로 고정 | 상품 1 + 재료 1 + 재고 1 + 리뷰 1 + 종류 필터 1 = 5개로 고정(종류 선택 시 6개) |
| 화면 값 | 표시 규칙을 다시 쓰므로 R3 · R5가 깨질 위험 | 표시 규칙은 `models.py`에 그대로 → 깨질 위험이 작다 |

**추천: 방법 B.** 두 방법 다 파일 2개지만, B는 템플릿과 표시 규칙(R3 「외 N개」, R4 「품절」, R5 반올림)을 그대로 두고 값을 구하는 방식만 바꾼다. 화면에 보이는 값이 같다는 근거를 만들기 쉽다. 제약 1(한 화면에 모두) · 제약 2(결과 저장 금지)도 지킨다 — 요청마다 새로 가져오므로 R7(재고 · 리뷰 변경이 다음 요청에 바로 보임)이 유지된다.

주의: `.all()`로 읽은 값에서 숨김 리뷰와 휴업 매장을 파이썬에서 다시 걸러야 한다. 그러면 `Prefetch`를 어떻게 걸었는지와 상관없이 값이 맞다.

## 3. 영향 범위

바꿀 코드를 쓰는 곳(검색 결과):

| 바꿀 코드 | 쓰는 곳 | 영향 |
|---|---|---|
| `views.py:product_list` | `urls.py:9`(`/products/`, `?category=`) | 상품 목록 전체 · 종류별 목록 |
| `models.py:Product.ingredient_names` | `product_list.html:23`만 | 목록의 주요 재료 (R3) |
| `models.py:Product.stock_total` | `product_list.html:24`만 | 목록의 재고 · 품절 (R4) |
| `models.py:Product.rating_summary` | `product_list.html:27` · **`product_detail.html:21`** | 목록의 별점 (R5) · **상품 상세의 별점** |

- 함께 영향받는 화면: **상품 상세 `/products/<slug>/`**. 상세는 `rating_summary`를 같이 쓴다(`product_detail.html:21`). 상세의 별점은 `keep-1.md`에 없다 → 이 기능도 테스트로 지켜야 한다.
- `category_nav()`는 홈(`views.py:22`)도 쓴다. 이번에 바꾸지 않는다.
- 바꾸지 않는 파일: `templates/catalog/product_list.html` · `catalog/shop_views.py` · `catalog/context_processors.py` · `catalog/templatetags/*` · seed · `bakery/diagnostics.py` · `harness/`.

### keep-1.md에 없는 기능
- 상품 상세에서 별점을 보여 주는 부분 (숨김 리뷰 제외, 반올림, 「리뷰 없음」)
- 목록의 종류 이름 칸, 종류 필터의 상품 수 `(N)`, 상품 수 표시 `N개` — 지금 표에 보이지만 체크리스트에 없다(종류 이름은 `select_related`로 바뀌는 값)

## 5. 바꿀 파일의 근거 — 쓰는 곳을 검색한 결과

검색한 이름: `product_list` · `ingredient_names` · `stock_total` · `rating_summary` · `Product.objects` · `.category`(앱 코드 · 템플릿).

| 찾은 코드 | 쓰는 곳 (검색 결과) | 뜻 |
|---|---|---|
| `views.product_list` | `catalog/urls.py:9` 하나 | 뷰를 바꾸면 영향이 `/products/` 목록에만 간다 |
| `catalog/product_list.html` | `views.py:40` 하나 | 템플릿을 쓰는 뷰도 하나 |
| `product_list` 주소(링크) | `base.html:54` · `home.html:11·13` · `order_complete.html:20` · `product_detail.html:5` · `product_list.html:7·9` | 링크만 걸 뿐 뷰 코드를 쓰지 않는다 |
| `Product.ingredient_names` | `product_list.html:23`만 | 목록에서만 쓴다 |
| `Product.stock_total` | `product_list.html:24`만 | 목록에서만 쓴다 |
| `Product.rating_summary` | `product_list.html:27` · `product_detail.html:21` | 목록 + 상세 |
| 다른 `Product.objects` 읽기 | `views.py:18`(홈 개수) · `shop_views.py:15·62·82`(상세 · 장바구니 · 주문) · `reservations/views.py:21·32`(예약) | 세 속성을 부르지 않는다. 바꾸지 않는다 |
| `.category` 읽기 | `product_list.html:20` · `product_detail.html:5·8` · `reservations/new.html:15` | 목록만 `select_related`가 없다(`reservations/views.py:21`은 있다) |

그래서:
- `views.py` — 상품 쿼리가 있는 곳(`:29`)이고, 이 뷰의 사용처는 목록 화면 하나다.
- `models.py` — 쿼리를 내는 세 속성이 있는 곳이다. 뷰만 고쳐서는 `.filter()` · `.aggregate()`가 미리 불러온 값을 쓰지 않아 쿼리 수가 그대로다.
- 템플릿 · `shop_views.py` · `reservations/` — 바꿀 이유가 없다(위 표).

## 4. 확인하지 못한 것 (추측)

- 방법 B로 고친 뒤의 쿼리 수는 계산한 값이다. 고친 뒤 `check.py 1 --label after`로 재야 한다.
- 브라우저에서 접속하면 세션 쿠키 때문에 쿼리가 1~2개 더 나올 수 있다. 읽지 않았다.
