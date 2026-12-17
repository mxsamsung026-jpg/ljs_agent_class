# 코드 리뷰 — 문제 2 (골드 회원 금액이 화면마다 다르다)

도구: review-diff(베이스라인 `baseline-2` 비교). 파일은 고치지 않고 지적만 받았다. 같은 코드를 다시 검사한 두 번째 리뷰다.

**결론: 필수 수정 1건 · 참고 2건**

## 확인한 결과

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 문제 2의 앱 파일 4개가 「수정 파일」 안에 있다 | 통과 | `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html` |
| 범위 | 문제 2와 상관없는 앱 파일이 바뀌지 않았다 | **위반** | `reservations/views.py`가 바뀜(지적 1) |
| 범위 | 테스트 · `harness/*.py` · seed · `diagnostics.py` · `docs/` 불변 | 통과 | `git status`에 `harness/CONTRACT-3.md`만 보임 |
| 범위 | `bakery/settings.py` 불변(제약 3) | 통과 | diff에 없음 |
| 범위 | 테스트 값에 맞춘 분기 · 상수 없음 | 통과 | `price_for_tier`는 모든 입력에 같은 식 |
| 범위 | 제약 2: 숫자를 뷰 · 템플릿에 적지 않음 | 통과 | 설정 참조 `catalog/shop_views.py:14` 한 곳 |
| 범위 | 제약 2: 10원 미만 버림 규칙 | 미흡 | `catalog/shop_views.py:22-23`(참고 1) |
| 기능 유지 | P1~P4(★) | 통과 | `[회귀 테스트] 4개 중 4개 통과` |
| 요청 완료 | C1 · G1 · G2 | 통과 | `[재현 테스트] 3개 중 3개 통과` |

## 지적

| 구분 | 파일:줄 | 무엇이 문제인지 | 고칠 방법 |
|---|---|---|---|
| **필수 수정** | `reservations/views.py:51,66` | 문제 3(픽업 예약) 수정이 문제 2의 작업 트리에 섞여 있다. 문제 2의 「건드리지 않을 파일」(`reservations/` 전체)과 「한 번에 한 문제만」에 어긋난다. `harness/CONTRACT-3.md` · `notes/FEATURE_MAP.md` 변경도 같은 이유로 섞여 보인다. | 문제 2 커밋에서 분리한다(별도 커밋 · 브랜치). 코드는 고치지 않았다 |
| 참고 | `catalog/shop_views.py:22-23` | 「10원 미만 버림」이 뷰 파일에 있다. baseline의 `product_detail`에서 옮긴 것이고 G2는 통과한다. | 현 상태로 두거나 공용 모듈로 옮기고 수정 파일에 추가 |
| 참고 | `catalog/shop_views.py:14` · `catalog/templatetags/member.py:8` · `catalog/context_processors.py:3` | 템플릿태그 · 컨텍스트 프로세서가 뷰 모듈을 import한다. 의존 방향이 어색하나 순환 import는 없고 동작한다. | 구조를 정리하고 싶을 때 위와 함께 옮긴다 |

## 확인하지 못한 것(추측)

- 알 수 없는 등급 값이 세션에 들어오면 `MEMBER_DISCOUNT_RATES[tier]`가 `KeyError`를 낼 수 있다(baseline도 같음). 등급 선택 뷰가 `TIERS`만 허용하는지는 읽지 않았다.
- 할인율 0 · 100 같은 경계 입력은 직접 돌려 보지 않았다.

---

## 두 번째 리뷰 (서브에이전트 · code-review 절차 · 범위 `baseline-2` ~ `fixed-2`)

**결론: 필수 수정 0건 · 참고 3건**

- 범위 안 앱 파일은 4개이고 모두 「수정 파일」 안에 있다. `reservations/` · 테스트 · `harness/*.py` · `docs/` · `bakery/settings.py` · seed 변경은 이 범위에 없다.
- `manage.py test` 43개 전체 통과. P1~P4는 `price_for_tier`가 같은 식으로 계산하고 입력에 맞춘 분기는 없다. 장바구니의 반올림 버그와 주문의 `0.9` 하드코딩이 사라졌다.
- 첫 리뷰의 「`reservations/views.py`가 섞였다」는 필수 수정은 `fixed-2`를 다시 만든 뒤 이 범위에서는 해당하지 않는다(해소).

| 구분 | 파일:줄 | 무엇이 문제인지 | 고칠 방법 |
|---|---|---|---|
| 참고 | `catalog/shop_views.py:17-23` | 10원 미만 버림 규칙과 할인 계산식이 뷰 모듈에 있다. G2는 통과하지만 제약 2를 문구 그대로 읽으면 어긋난다. | 공용 모듈로 옮기고 수정 파일에 추가하거나, 지금 상태로 두고 제약 2를 숫자 · 문구 기준으로 읽는다고 확인한다 |
| 참고 | `catalog/context_processors.py:12` | 모든 화면이 `discount_rate(tier)`를 부른다. 알 수 없는 등급이 세션에 있으면 `KeyError`가 날 수 있다(정상 사용에서는 `TIERS`만 저장돼 안 난다). | `settings.MEMBER_DISCOUNT_RATES.get(tier, 0)` 등 |
| 참고 | `catalog/templatetags/member.py:8` · `catalog/context_processors.py:3` | 템플릿태그 · context processor가 뷰 모듈을 import한다. 순환은 없으나 의존 방향이 어색하다. | 위 첫 참고와 함께 정리 |
