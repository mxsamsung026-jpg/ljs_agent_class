# 문제 1 원인 분석 — 상품 목록이 상품 수에 따라 느려진다

코드는 고치지 않았다. 요청 주소 → 뷰 → 템플릿 → 모델 순서로 읽었다.

## 1. 왜 느린가

### 코드를 따라간 길

| 순서 | 위치 | 하는 일 | 쿼리 |
|---|---|---|---|
| 주소 | `catalog/urls.py:9` | `products/` → `views.product_list` | |
| 뷰 | `catalog/views.py:29` | `Product.objects.filter(is_active=True).order_by(...)` — `select_related` · `prefetch_related` 없음 | 상품 목록 1개 (템플릿이 처음 훑을 때 실행) |
| 뷰 | `catalog/views.py:33` | `?category=`가 있으면 `get_object_or_404(Category)` | 종류 선택 시에만 1개 |
| 뷰 | `catalog/views.py:37` · `:9-13` | `category_nav()` — `annotate(Count)` 한 번 | 1개 |
| 템플릿 | `templates/catalog/product_list.html:5` | `products\|length` — 목록을 읽어 와 캐시. 이 뒤 `{% for %}`는 캐시를 쓴다 | 추가 없음 |
| 템플릿 | `product_list.html:17-28` | 상품마다 한 행. 행 안에서 아래 5개 쿼리가 나간다 | **상품당 5개** |

행마다 나가는 쿼리:

| 칸 | 템플릿 줄 | 코드 | 쿼리 |
|---|---|---|---|
| 종류 | `product_list.html:20` `product.category.name` | `Product.category`(FK)를 처음 읽을 때 `Category` 조회 | 1 |
| 주요 재료 | `:23` `product.ingredient_names` | `models.py:54` `self.ingredients.order_by("name")` — 정렬을 붙이면 새 쿼리 | 1 |
| 재고 | `:24` `product.stock_total` | `models.py:62` `self.stocks.filter(store__is_open=True).aggregate(...)` | 1 |
| 별점 | `:27` `product.rating_summary` **두 번**(`== '리뷰 없음'` 비교, 화면 출력) | `models.py:68` `self.reviews.filter(is_hidden=False).aggregate(...)` — 속성이라 부를 때마다 계산 | 2 |
| 회원가 | `:22` `member_price` 필터 | `templatetags/member.py:14-18` 설정값과 계산만 | 0 |

### 계산한 쿼리 수와 잰 숫자

고정 = 상품 목록 1 + 종류 필터(`category_nav`) 1 = 2. `?category=`가 있으면 종류 조회 1개가 더해져 3.
쿼리 = 5 × 상품 수 + 고정.

| 화면 | 상품 수 | 계산 | 잰 쿼리 수 | 맞나 |
|---|---|---|---|---|
| 케이크 | 20 | 5×20 + 3 = 103 | 103 | 맞다 |
| 식빵·하드빵 | 120 | 5×120 + 3 = 603 | 603 | 맞다 |
| 전체 | 600 | 5×600 + 2 = 3,002 | 3,002 | 맞다 |

세 숫자가 모두 맞으므로 이것을 원인으로 본다. 앞서 적은 「고정 2~3개」는 이 고정 쿼리다.

**원인 한 줄:** 목록 템플릿이 상품마다 모델 속성(`category` · `ingredient_names` · `stock_total` · `rating_summary`)을 부르는데, 뷰가 관련 데이터를 미리 가져오지 않아 상품 1개당 쿼리 5개(N+1)가 나간다. 시간은 쿼리 수와 함께 늘어난다(600개 11,744ms).

## 2. 어떻게 고칠까 — 두 방법

제약 1(한 화면에 모두), 제약 2(화면 결과를 저장하지 않는다)를 지키는 방법만 비교했다. 페이지 나누기와 캐시는 쓸 수 없다.

| | 방법 A: 뷰에서 계산해 넘기고 템플릿이 그 값을 쓴다 | 방법 B: 뷰가 미리 가져오고 모델 속성이 미리 가져온 값을 쓴다 |
|---|---|---|
| 내용 | 뷰에서 재고 합 · 리뷰 합 · 리뷰 수를 DB에서 `annotate`(서브쿼리)로 구하고, 재료는 `prefetch_related`. 템플릿이 `product.ingredient_names` 대신 새 값을 읽는다 | 뷰에 `select_related("category")` · `prefetch_related("ingredients", "stocks__store", "reviews")`. 모델 속성 3개가 `.all()`로 읽어 파이썬에서 계산한다(미리 가져왔으면 추가 쿼리 없음) |
| 바꾸는 파일 | `catalog/views.py` · `templates/catalog/product_list.html` (2개, 규칙 표시 형식 계산을 뷰나 새 필터로 옮겨 쓰면 3개) | `catalog/views.py` · `catalog/models.py` (2개) |
| 화면 값 | R3 「외 N개」 · R4 「품절」 · R5 반올림(4.25 → 4.3)을 뷰/템플릿에 다시 구현해야 한다 | 속성 안의 규칙 코드(R3 · R4 · R5)를 그대로 두고 데이터 읽는 곳만 바꾼다 |
| 쿼리 수 | 상수 | 상수(상품 목록 1 + 종류 필터 1 + 미리 가져오기 3 = 6, `?category=` 시 7) |
| 영향 | 상세 화면은 안 바뀐다. 규칙 코드가 두 곳(속성 · 뷰)에 생겨 어긋날 수 있다 | 상세 화면의 별점 줄도 같은 속성을 쓰므로 함께 바뀐다 |

### 추천: 방법 B

- 두 방법 모두 파일이 2개다. B는 템플릿을 건드리지 않고 규칙 코드가 한 곳에 남아, 화면 값이 그대로일 가능성이 더 높다.
- 대신 상세 화면의 별점이 같이 바뀌므로 그 화면도 테스트로 지킨다(아래 3번).
- 속성은 미리 가져오지 않은 곳(상세)에서도 같은 값을 내야 한다. 그래서 `.all()`을 읽어 파이썬에서 거르는 식으로, 미리 가져왔든 아니든 같은 결과가 나오게 써야 한다.
- 조심할 점(수정할 때):
  - R3 정렬: DB `order_by("name")`과 파이썬 정렬이 한글에서 같은 순서인지 확인한다(기본 SQLite 비교와 파이썬 코드포인트 순서는 같다고 본다 — 추측, 수정 단계에서 R3 테스트로 확인).
  - R4: 휴업 매장 거르기를 파이썬에서 `stock.store.is_open`으로 한다. `stocks__store`를 같이 가져와야 쿼리가 늘지 않는다.
  - R5: 반올림은 `ROUND_HALF_UP` 그대로 둔다(`round()` 쓰지 않는다 — 규칙 문서 「용어」).
  - R7 · 제약 2: 요청마다 새로 가져오는 것이라 캐시가 아니다. 모듈 변수 · `cache_page` · `lru_cache`를 쓰지 않는다.

## 3. 영향 범위

바꿀 코드: `catalog/views.py:product_list`, `catalog/models.py:Product.ingredient_names · stock_total · rating_summary`.

| 바꿀 코드 | 쓰는 곳 | 영향을 받는 기능 |
|---|---|---|
| `views.py:product_list` | `urls.py:9` | 상품 목록 전체 · 종류별 목록 (R1 · R2 · 쿼리 수) |
| `models.py:ingredient_names` | `product_list.html:23` (이 속성을 쓰는 곳은 이것뿐) | 목록의 주요 재료 칸 (R3) |
| `models.py:stock_total` | `product_list.html:24` (이 속성을 쓰는 곳은 이것뿐) | 목록의 재고 · 품절 칸 (R4) |
| `models.py:rating_summary` | `product_list.html:27` · **`product_detail.html:21`** | 목록의 별점 칸 (R5) + **상품 상세의 리뷰 제목 줄 평균 별점** |

- 함께 영향받는 화면: 상품 상세 `/products/<slug>/` (`rating_summary` 공유).
- 상세의 재료 · 재고 · 리뷰 목록은 `shop_views.py:24-26`에서 따로 가져오므로 속성을 쓰지 않아 영향이 없다.
- `reservations/views.py:21`은 `Product`를 쓰지만 세 속성을 쓰지 않아 영향이 없다. 장바구니 · 주문(`shop_views.py`)도 마찬가지다. 홈의 종류 수(`views.py:category_nav`)는 이번에 바꾸지 않는다.
- 회원가 칸(`product_list.html:22`)은 쿼리가 없고 다른 요청(문제 2)이라 건드리지 않는다.

### 지킬 기능 후보

`notes/keep-1.md`에는 예시 한 줄(품절)뿐이다. 이번 수정의 영향을 받는 기능 중 아래는 체크리스트에 없다.

- ★ 주요 재료는 가나다순 3개까지, 더 있으면 「외 N개」 (R3) — 경계: 3개 / 4개
- ★ 재고는 영업 매장만 더한다 (R4) — 휴업 매장 재고 제외
- ★ 별점은 숨김 리뷰를 뺀 평균 · 리뷰 수, 없으면 「리뷰 없음」 (R5) — 4.25 → 4.3 경계
- ★ **상품 상세의 평균 별점 줄** — 지킬 기능 표(R1~R7)에 없는 **새 기능**. 테스트가 없으면 수정이 상세 화면을 깨도 모른다.
- 판매 중 상품만 · 종류 순 → 이름 순 (R1 · R2), 상품명 링크 (R6), 바로 반영 (R7) — 목록 쿼리를 바꾸므로 함께 지킨다.
- 새 조건(G1): 상품 5개 / 25개에서 쿼리 수가 같고 8개 이하.

## 4. 확인하지 못한 것

- 쿼리 수 계산은 `measure.py` 출력과 코드를 맞춰 본 것이다. 수정 뒤 `check.py 1 --label after`로 줄어든 값을 다시 잰다.
- 세션 · 미들웨어가 내는 쿼리는 확인하지 않았다(계산과 측정이 정확히 맞아 0개로 본다).
- 한글 정렬 동일성(위 R3)은 추측이다.
