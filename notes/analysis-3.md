# 원인 분석 — 문제 3 (받으면 안 되는 픽업 예약이 들어온다)

스킬: diagnosing-bugs(되풀이할 명령 → 재현까지, 코드는 고치지 않음). 추천안은 `harness/CONTRACT-3.md` 「문제 기록」에 있다.

## 되풀이할 명령
`.\.venv\Scripts\python.exe harness\measure.py 3 --label repro` — 월요일 11:00 「예약 완료」(받아 버림) · 일요일 11:00 「선택한 날(월요일)은 본점 휴무일입니다.」 · 10개+3개 「예약 완료」(받아 버림). 규칙과 같은 경우 2/5.

## 결론: 서로 다른 두 원인, 같은 함수 `reservations/views.py:reservation_new`
1. **휴무 요일 (RP1)** — `views.py:51` `int(pickup_date.strftime("%w")) == setting.closed_weekday`. `%w`는 일=0·월=1, `closed_weekday`는 0=월 … 6=일(`models.py:14`). 본점(0): 월요일은 `%w`=1이라 통과(결과 ①), 일요일은 `%w`=0이라 휴무로 걸리고 문구는 `WEEKDAYS[0]`=「월」(`views.py:52`)이라 「월요일 휴무」가 나온다(결과 ②). 문구 쪽은 맞고 번호 비교만 틀렸다.
2. **하루 한도 (RP6)** — `views.py:65-68` `filter(store, product, pickup_at=pickup_at)`가 같은 일시일 때만 합산한다. 11:00에 10개가 있어도 12:00은 already=0이라 통과해 합계 20개까지 간다(결과 ③). 한도 값(`views.py:63-64`)은 정상. 같은 날은 서울 시각 기준(`settings.py:59,61`, 현황 표 `status.py:25`는 이미 `localtime(...).date()`).

두 증상은 한쪽을 고쳐도 다른 쪽이 남고, 측정에서도 따로 틀린다 → 별개 원인.

## 추천
- 휴무: `pickup_date.weekday()`(0=월요일)로 비교.
- 한도: 서울 시각 기준 같은 날(`pickup_at__date=pickup_date` 또는 그날 00:00 이상·다음 날 00:00 미만)로 합산.
- 우선순위(제약 1) · 문구(제약 3) · 저장과 알림(제약 2)은 건드리지 않는다.

## 범위
- 수정 파일: `reservations/views.py` 1개(측정 도구 `APP_CODE`도 이 파일 하나, `harness/problems/p3_pickup.py:15`).
- 건드리지 않을 파일: `reservations/status.py` · `models.py` · `seeding.py` · `urls.py` · `templates/reservations/*` · `bakery/settings.py` · `catalog/` · 테스트 · `harness/`.
- 함께 영향받는 화면: 없음(`/reservations/new/`만). 단 같은 화면 아래 「예약 현황」 표는 코드가 안 바뀌지만 한도 판단이 바뀌면 「한도 초과」 행이 더 생기지 않는다.
- 지킬 기능 후보: OK · RP2~RP6 · PRIO. `notes/keep-3.md`에는 예시 한 줄(RP2)뿐이라 나머지와, 예약 성공 시 예약 1건+알림 1건/거절 시 0건(제약 2), 「예약 현황」 표(CONTRACT-3 「지킬 기능」 표에도 없음 → 「새 기능」)를 더해야 한다.
- 추측: 서울 날짜 경계(08:00 서울 = 전날 UTC)는 문제없다고 보지만 고친 뒤 돌려 보지 못했다.
