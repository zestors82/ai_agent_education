# 문제 1 코드 리뷰 (review-diff 결과 · 베이스라인 baseline-1 기준 · 2차)

**결론: 필수 수정 0건 · 참고 3건.** 이 대화를 모르는 서브에이전트가 했다(파일은 고치지 않음). 1차 리뷰 뒤 `extra-query-per-row` 뮤테이션을 놓쳐 코드를 다시 고쳤고(리뷰와 재고를 `to_attr`로 prefetch, `Stock.in_open_stores()` 도입), 이 문서는 그 뒤의 2차 결과다.

## 확인 결과

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 바뀐 앱 파일 | 통과 | `[범위] 통과 — baseline-1 뒤 바꿀 파일 2개 중 2개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로` |
| 기능 보존 | 영향 범위 표의 기능 | 통과 | `[회귀 테스트] 11개 중 11개 통과` · `[영향 범위] … 테스트가 없는 기능 0개` |
| 기능 보존 | 화면 값 | 통과 | `[화면] 표 해시 4곳 중 4곳 같음` |
| 기능 보존 | 마이그레이션 | 통과 | `makemigrations --check --dry-run` → 변경 없음 · 매니저에 `use_in_migrations` 없음 |
| 기능 보존 | 상품 상세 | 통과 | 상세는 `visible_reviews`가 없어 `self.reviews.filter(is_hidden=False)`로 읽는다(`models.py:72-74`). R9 테스트가 지킨다 |
| 기능 보존 | 다른 `Stock.objects` 사용처 | 통과 | `seeding.py` · `factories.py` · 테스트는 기본 QuerySet 동작만 쓴다 |
| 기능 보존 | 제약 1 · 2 | 통과 | 페이지 나눔 · 캐시 없음, 요청마다 새로 가져옴 |
| 요청 완료 | 쿼리 수가 상품 수와 무관 | 통과 | `[재현 테스트] 1개 중 1개 통과` · 쿼리 103 → 6 · 603 → 6 · 3,002 → 5개 |
| 요청 완료 | 뮤테이션 | 6개 중 6개 잡음 | `mutate.py 1`(리뷰어는 재실행하지 않고 코드로만 확인) |
| 일반성 | 값에 맞춘 분기나 상수 · 빈 값 | 없음 · 맞음 | `sorted([])` · `sum([])` · `not ratings` |

(리뷰어 표의 「케이크 3,002 → 6」은 오기다. 위 쿼리 수가 맞다.)

## 지적

| 구분 | 파일:줄 | 내용 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | | |
| 참고 | `catalog/models.py:62-65` | `stock_total`의 대체 경로(`self.stocks.in_open_stores()`)를 지나는 테스트가 없다. 목록은 항상 prefetch를 한다(추측: 직접 실행하지 못함). | 조치 불필요. 다른 화면이 쓰기 전에 그 경로의 테스트를 더한다. |
| 참고 | `catalog/views.py:38` · `catalog/models.py:74` | 숨김 리뷰 거르기(`is_hidden=False`)가 두 곳이다. Stock은 한 곳으로 모았는데 Review는 아니다. 한쪽만 바꾸면 목록과 상세가 갈라질 수 있다. | 후속 정리로 Review에도 `visible()`을 두거나 그대로 둔다. |
| 참고 | `catalog/models.py:53` · `catalog/shop_views.py:25` | 재료 정렬이 DB에서 파이썬으로 바뀌었다(SQLite는 같음, 다른 DB는 추측). 또 `Product.open_stocks`와 상세 뷰의 컨텍스트 변수 `open_stocks`(`shop_views.py:25`)가 이름만 같고 값이 다르다. | 동작 문제 없음. 이름은 다음 기회에 고려한다. |
