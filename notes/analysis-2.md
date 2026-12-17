# 원인 분석 — 문제 2 (골드 회원 금액이 화면마다 다르다)

스킬: diagnosing-bugs(되풀이할 명령 → 재현까지, 코드는 고치지 않음). 추천안은 `harness/CONTRACT-2.md` 「문제 기록」에 있다.

## 되풀이할 명령
`.\.venv\Scripts\python.exe harness\measure.py 2 --label repro` — 목록 3,910 · 상세 3,910 · 장바구니 3,920 / 7,840 · 주문 7,820 · 배너 「골드 회원 10% 할인」 · 설정 반영 2/5 · 하드코딩 3곳 · 15%로 바꿀 곳 4곳.

## 원인 (파일:줄)
회원가 계산이 화면 코드마다 따로 적혀 있고, 장바구니만 반올림한다.
- 장바구니 `catalog/shop_views.py:70` — 설정을 읽지 않고 `Decimal(price * 0.9).quantize(1E1, ROUND_HALF_UP)` (10원 미만 **반올림**, P2는 **버림**). 3,920원의 직접 원인.
- 상세 `catalog/shop_views.py:17-19`, 목록 `catalog/templatetags/member.py:16-18` — 설정 할인율 + 정수 버림(P2와 같음). 같은 식이 두 곳에 복사돼 있다.
- 주문 `catalog/shop_views.py:92` — `int(price * 0.9) // 10 * 10`. 버림이라 우연히 맞지만 0.9 하드코딩.
- 배너 `templates/partials/header_extra.html:11` — 「10%」 문구 하드코딩.
- 설정 `bakery/settings.py:69` `MEMBER_DISCOUNT_RATES = {"basic": 0, "gold": 10}` — 고치지 않는다(제약 3).

## 계산 검증 (호두 깜빠뉴 정가 4,350원, 실제 실행)
| 곳 | 계산 | 결과 |
|---|---|---|
| 상세 | 4,350×(100−10)//100 = 3,915 → 10원 미만 버림 | 3,910 |
| 장바구니 | `Decimal(3915.0).quantize(1E1, HALF_UP)` (정확히 중간값 → 올림) | 3,920 (2개 7,840) |
| 주문 | `int(3915.0)//10*10` | 3,910 (2개 7,820) |

## 15%로 바꾸려면: 4곳
`bakery/settings.py:69` · `catalog/shop_views.py:70` · `catalog/shop_views.py:92` · `templates/partials/header_extra.html:11`. 목록 · 상세는 설정을 읽어 따라간다(지금은 설정만 바꾸면 5곳 중 2곳).

## 범위
- 수정 파일: `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html` (공용 함수를 새 파일에 두면 수정 파일에 더해야 한다 — 수정 단계에서 결정).
- 건드리지 않을 파일: `bakery/settings.py` · `catalog/models.py` · `catalog/urls.py` · `catalog/views.py` · `templates/catalog/*` · `harness/` · `docs/` · 테스트 · seed · `bakery/diagnostics.py` · `reservations/`.
- 함께 영향받는 화면: 상품 목록 회원가 · 상세 회원가 · 장바구니 단가/줄 금액/합계 · 주문 완료 금액 · 모든 화면 헤더 배너.
- 지킬 기능 후보: P1~P4, C1, G1, G2(CONTRACT-2 표). `notes/keep-2.md`에 없는 영향 기능: 머리글 회원 등급 선택 상자(`header_extra.html:2-10`), 등급 전달과 회원가 칸 표시 여부(`context_processors.py:member`) — 체크리스트에 더하고 테스트로 지켜야 한다.
- 추측: 주문 식의 부동소수점이 다른 정가에서 오차를 내는지는 전수 확인하지 못했다. `bakery/settings.py`의 context processor 등록 위치는 열어 보지 않았다(영향 범위 표에 「추측」으로 적힘).
