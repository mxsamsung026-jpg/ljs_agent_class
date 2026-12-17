# 기능 · 코드 · 테스트 매핑

기능 ID로 기능 · 코드 · 테스트를 잇는다. 고친 파일을 여기서 찾아 그 기능의 테스트만 먼저 돌린다. 코드 칸의 `(공용)`은 모든 화면이 실행하는 코드다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-001-FUNC-001 → test_r1_inactive_product_is_hidden<br>T-CATALOG-001-FUNC-002 → test_r1_inactive_product_is_hidden_in_category_filter | R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-002-FUNC-001 → test_r2_category_order_then_name_order<br>T-CATALOG-002-FUNC-002 → test_r2_category_filter_keeps_name_order | R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/models.py:Product.ingredient_names (공용)` · `templates/catalog/product_list.html` · `catalog/views.py:product_list` | T-CATALOG-003-FUNC-001 → test_r3_three_ingredients_are_all_shown_sorted<br>T-CATALOG-003-FUNC-002 → test_r3_four_ingredients_show_three_and_rest<br>T-CATALOG-003-FUNC-003 → test_r3_five_ingredients_example_in_rules<br>T-CATALOG-003-FUNC-004 → test_r3_fewer_than_three_and_none | R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/models.py:Product.stock_total (공용)` · `templates/catalog/product_list.html` · `catalog/views.py:product_list` | T-CATALOG-004-FUNC-001 → test_r4_closed_store_stock_is_not_added<br>T-CATALOG-004-FUNC-002 → test_r4_only_closed_store_stock_is_soldout<br>T-CATALOG-004-FUNC-003 → test_r4_zero_is_soldout_and_one_is_shown<br>T-CATALOG-004-FUNC-004 → test_r4_no_stock_rows_is_soldout<br>T-CATALOG-004-FUNC-005 → test_r4_stock_is_not_inflated_by_reviews | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | `catalog/models.py:Product.rating_summary (공용)` · `templates/catalog/product_list.html` · `catalog/views.py:product_list` | T-CATALOG-005-FUNC-001 → test_r5_half_rounds_up_and_hidden_review_is_excluded<br>T-CATALOG-005-FUNC-002 → test_r5_below_half_stays<br>T-CATALOG-005-FUNC-003 → test_r5_single_review_shows_one_decimal<br>T-CATALOG-005-FUNC-004 → test_r5_no_visible_review_is_no_review | R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` · `catalog/shop_views.py:product_detail` | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list` · `catalog/models.py:Product.stock_total · Product.rating_summary (공용)` | T-CATALOG-007-FUNC-001 → test_r7_stock_change_shows_on_next_request<br>T-CATALOG-007-FUNC-002 → test_r7_review_change_shows_on_next_request | R7 |
| F-CATALOG-008 | 상품 상세의 별점도 목록과 같게 보인다 | `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` · `catalog/models.py:Product.rating_summary (공용)` | T-CATALOG-008-FUNC-001 → test_r8_detail_rating_matches_list<br>T-CATALOG-008-FUNC-002 → test_r8_detail_rating_without_visible_review | R8 |
| F-CATALOG-009 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list` · `catalog/models.py:Product.ingredient_names · Product.stock_total · Product.rating_summary (공용)` | T-CATALOG-009-REG-001 → test_g1_query_count_does_not_grow_with_products | G1 |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/shop_views.py:price_for_tier` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/templatetags/member.py:member_price` · `catalog/context_processors.py:member (공용)` | T-PRICING-001-FUNC-001 → test_p1_basic_tier_sees_list_price | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/shop_views.py:price_for_tier` · `catalog/shop_views.py:product_detail` · `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` | T-PRICING-002-FUNC-001 → test_p2_gold_price_floors_to_10won | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/shop_views.py:price_for_tier` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` | T-PRICING-003-FUNC-001 → test_p3_order_line_is_unit_times_quantity<br>T-PRICING-003-FUNC-002 → test_p3_order_total_sums_lines | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `templates/partials/header_extra.html (공용)` · `catalog/context_processors.py:member (공용)` · `catalog/shop_views.py:discount_rate (공용)` | T-PRICING-004-FUNC-001 → test_p4_banner_shows_applied_rate | P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/shop_views.py:price_for_tier` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:product_detail` | T-PRICING-005-REG-001 → test_c1_cart_unit_matches_detail_price | C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/shop_views.py:discount_rate (공용)` · `catalog/shop_views.py:price_for_tier` · `catalog/shop_views.py:product_detail` · `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `templates/partials/header_extra.html (공용)` | T-PRICING-006-REG-001 → test_g1_all_screens_follow_setting | G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | `bakery/settings.py:MEMBER_DISCOUNT_RATES (공용)` · `catalog/shop_views.py:discount_rate (공용)` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html (공용)` | T-PRICING-007-REG-001 → test_g2_rate_read_from_setting_only | G2 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new` | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_saves_one_reservation_and_one_notification | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_boundaries | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-003-FUNC-001 → test_rp3_lead_time_boundaries | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-004-FUNC-001 → test_rp4_date_boundaries | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-005-FUNC-001 → test_rp5_quantity_boundaries | RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new` | T-PICKUP-006-FUNC-001 → test_rp6_same_time_over_limit_is_rejected_with_remaining | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` | T-PICKUP-007-FUNC-001 → test_prio_highest_priority_message_only | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-008-REG-001 → test_c1_closed_weekday_rejected_and_other_weekday_accepted | C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new` | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_the_day_total | C2 |

## 공용 코드

모든 화면이 실행한다. 바뀌면 테스트를 전부 돌린다.

- `catalog/models.py` · `templates/base.html` · `templates/partials/header_extra.html` · `templates/partials/nav_extra.html` · `catalog/context_processors.py` · `catalog/shop_views.py:discount_rate`(context processor가 모든 화면에서 부른다) · `bakery/settings.py` · `bakery/urls.py`

## 사용법

- 바뀐 파일을 위 표 「코드」 칸에서 찾아 그 기능의 테스트만 `manage.py test <라벨>`로 먼저 돌린다. 매핑에 없거나 「공용」이면 전부 돌린다. 선별 규칙은 `CLAUDE.md` 「공통 규칙」을 따른다.
- 끝에는 늘 `check.py all`을 돌린다. 이 표는 `catalog/tests/test_2_ids.py` · `reservations/tests/test_3_ids.py`가 형식과 테스트 이름을 검사한다.
