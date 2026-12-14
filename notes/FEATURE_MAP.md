# 기능–코드–테스트 매핑

바뀐 파일에서 다시 돌릴 테스트를 바로 찾는 표다. 한 행 = 기능 하나. 다음 수정에서 처음부터 다시 찾지 않고 이 표를 읽고, 바뀐 행만 고친다.

- 선별 규칙: 바뀐 파일(새 파일 포함) → 그 파일을 쓰는 기능 → 그 기능의 테스트만 먼저. 매핑에 없거나 「공용」이면 전부. 끝에는 늘 `check.py all`.
- 「공용」: 모든 화면이 실행하는 코드다. 코드 칸에 「공용」이 붙으면 바뀔 때 전체 테스트를 돌린다.
- 칸 읽는 법: 코드는 `파일:함수`를 ` · `로 잇는다. 테스트는 `테스트 ID → 테스트 이름 · 테스트 이름`이다. 테스트 칸이 비어 있으면 아직 테스트 전인 기능이다(ID 검사가 건너뛴다).
- ID 규칙은 `CLAUDE.md` 「이름 규칙」. 기록은 2 · 3단계 보고를 메인 대화가 적고, 4단계가 바뀐 파일을 고쳐 적는다.
- 문제 1 테스트는 ID 규칙 이전에 베이스라인(`baseline-1`)으로 커밋해 테스트 위 주석에 ID가 없다. 매핑의 테스트 ID는 이 표가 기준이다.

| 기능 ID | 기능 | 코드 | 테스트 | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | catalog/views.py:product_list | T-CATALOG-001-FUNC-001 → test_r1_active_only_3_of_4 · test_r1_active_only_5_of_6 | 문제 1 · R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | catalog/views.py:product_list | T-CATALOG-002-FUNC-001 → test_r2_category_order_then_name · test_r2_category_order_beats_name · test_r2_registered_in_scrambled_order | 문제 1 · R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | catalog/models.py:Product.ingredient_names | T-CATALOG-003-FUNC-001 → test_r3_three_ingredients_shown_all · test_r3_four_ingredients_plus_1 · test_r3_five_ingredients_plus_2 · test_r3_sorted_by_name_not_insertion_order | 문제 1 · R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장의 수량만 더한다 | catalog/models.py:Product.stock_total | T-CATALOG-004-FUNC-001 → test_r4_only_open_stores_summed · test_r4_closed_store_only_is_soldout | 문제 1 · R4 |
| F-CATALOG-005 | 목록의 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | catalog/models.py:Product.rating_summary | T-CATALOG-005-FUNC-001 → test_r5_hidden_excluded_and_half_up · test_r5_average_rounds_down_below_half · test_r5_no_reviews · test_r5_only_hidden_reviews · test_r5_single_review | 문제 1 · R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | catalog/views.py:product_list | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail | 문제 1 · R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | catalog/views.py:product_list · catalog/models.py:Product.stock_total · catalog/models.py:Product.rating_summary | T-CATALOG-007-FUNC-001 → test_r7_stock_and_review_change_shows_at_once | 문제 1 · R7 |
| F-CATALOG-008 | 재고가 없으면 「품절」로 보인다 | catalog/models.py:Product.stock_total | T-CATALOG-008-FUNC-001 → test_r8_zero_stock_is_soldout · test_r8_one_stock_is_not_soldout | 문제 1 · R8 |
| F-CATALOG-009 | 상품 상세의 별점도 목록과 같게 보인다 | catalog/models.py:Product.rating_summary · templates/catalog/product_detail.html | T-CATALOG-009-FUNC-001 → test_r9_detail_rating_matches_list · test_r9_detail_no_reviews | 문제 1 · R9 |
| F-CATALOG-010 | 목록의 종류 칸에 그 상품의 종류 이름이 보인다 | catalog/views.py:product_list | T-CATALOG-010-FUNC-001 → test_r10_category_name_column | 문제 1 · R10 |
| F-CATALOG-011 | 종류 필터에 그 종류의 판매 중인 상품 수가 보인다 | catalog/views.py:category_nav | T-CATALOG-011-FUNC-001 → test_r11_filter_shows_active_count | 문제 1 · R11 |
| F-CATALOG-012 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | catalog/views.py:product_list · catalog/models.py:Product.ingredient_names · catalog/models.py:Product.stock_total · catalog/models.py:Product.rating_summary | T-CATALOG-012-REG-001 → test_g1_query_count_independent_of_product_count | 문제 1 · G1 |

| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · catalog/shop_views.py:product_detail · templates/catalog/product_list.html | T-PRICING-001-FUNC-001 → test_p1_basic_sees_list_price_everywhere · test_p1_basic_keeps_price_and_amounts_2995 · test_p1_gold_differs_from_basic_for_same_product | 문제 2 · P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | catalog/pricing.py · catalog/templatetags/member.py:member_price · catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create | T-PRICING-002-FUNC-001 → test_p2_gold_price_floor_to_10 | 문제 2 · P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · templates/catalog/cart.html · templates/catalog/order_complete.html | T-PRICING-003-FUNC-001 → test_p3_order_line_and_total · test_p3_cart_line_is_unit_times_quantity_and_total_is_sum | 문제 2 · P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | 공용 · catalog/context_processors.py:member · templates/partials/header_extra.html · templates/base.html | T-PRICING-004-FUNC-001 → test_p4_banner_rate_matches_rate_in_use · test_p4_banner_on_reservation_screens | 문제 2 · P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | catalog/shop_views.py:cart_view · catalog/shop_views.py:product_detail · catalog/shop_views.py:order_create · catalog/pricing.py | T-PRICING-005-REG-001 → test_c1_cart_unit_equals_detail_price | 문제 2 · C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | 공용 · catalog/pricing.py · catalog/templatetags/member.py:member_price · catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · catalog/context_processors.py:member · templates/partials/header_extra.html | T-PRICING-006-REG-001 → test_g1_all_screens_follow_setting | 문제 2 · G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | catalog/pricing.py · catalog/shop_views.py · catalog/templatetags/member.py · catalog/context_processors.py · templates/partials/header_extra.html | T-PRICING-007-REG-001 → test_g2_one_setting_read_and_no_literals | 문제 2 · G2 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | reservations/views.py:reservation_new · reservations/models.py:Reservation | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_saved_with_notification | 문제 3 · OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | reservations/views.py:reservation_new | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_hours_until_30_min_before_close | 문제 3 · RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | reservations/views.py:reservation_new | T-PICKUP-003-FUNC-001 → test_rp3_pickup_from_two_hours_later | 문제 3 · RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | reservations/views.py:reservation_new | T-PICKUP-004-FUNC-001 → test_rp4_pickup_date_within_seven_days | 문제 3 · RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | reservations/views.py:reservation_new | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten | 문제 3 · RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | reservations/views.py:reservation_new · reservations/models.py:DailyCapacity | T-PICKUP-006-FUNC-001 → test_rp6_same_time_over_daily_limit_shows_remaining | 문제 3 · RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | reservations/views.py:reservation_new | T-PICKUP-007-FUNC-001 → test_prio_highest_priority_message_only | 문제 3 · PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | reservations/views.py:reservation_new · reservations/models.py:PickupSetting | T-PICKUP-008-REG-001 → test_c1_closed_weekday_rejected_other_days_accepted ; T-PICKUP-008-FUNC-001 → test_c1_other_stores_closed_weekday | 문제 3 · C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | reservations/views.py:reservation_new · reservations/models.py:DailyCapacity | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_whole_day_total ; T-PICKUP-009-FUNC-001 → test_c2_limit_is_per_store ; T-PICKUP-009-FUNC-002 → test_c2_limit_day_is_seoul_date | 문제 3 · C2 |
