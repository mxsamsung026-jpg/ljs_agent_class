"""기능 · 테스트 ID 매핑 검사 로직(테스트 클래스 없음)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAP_PATH = ROOT / "notes" / "FEATURE_MAP.md"
DOMAINS = "CATALOG|PRICING|PICKUP|COMMON"
F_RE = re.compile(rf"^F-({DOMAINS})-(\d{{3}})$")
T_RE = re.compile(rf"^T-({DOMAINS})-(\d{{3}})-(FUNC|REG|INT|PERF)-(\d{{3}})$")
C_F = re.compile(rf"F-(?:{DOMAINS})-\d{{3}}")
C_T = re.compile(rf"T-(?:{DOMAINS})-\d{{3}}-(?:FUNC|REG|INT|PERF)-\d{{3}}")


def read_map():
    """[(줄 번호, 기능 ID, [(테스트 ID, 이름), ...])]"""
    rows = []
    for no, line in enumerate(MAP_PATH.read_text(encoding="utf-8").splitlines(), 1):
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or cells[0] in ("기능 ID",) or set(cells[0]) <= set("-: "):
            continue
        tests = []
        for part in re.split(r"<br\s*/?>", cells[3]):
            part = part.strip()
            if not part:
                continue
            tid, _, name = part.partition("→")
            tests.append((tid.strip(), name.strip()))
        rows.append((no, cells[0], tests))
    return rows


def read_test_comments(paths):
    """{함수 이름: (파일:줄, 기능 ID, 테스트 ID)} — def 바로 위 주석에서 ID를 읽는다."""
    found = {}
    for path in paths:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            m = re.match(r"\s*def (test_\w+)\(", line)
            if not m or i == 0 or not lines[i - 1].lstrip().startswith("#"):
                continue
            comment = lines[i - 1]
            f, t = C_F.search(comment), C_T.search(comment)
            if f or t:
                found[m.group(1)] = (
                    f"{Path(path).name}:{i}",
                    f.group(0) if f else None,
                    t.group(0) if t else None,
                )
    return found


def problems(domains, test_dirs):
    out = []
    rows = [r for r in read_map() if (m := F_RE.match(r[1])) is None or m.group(1) in domains]
    paths = []
    for d in test_dirs:
        paths += sorted(Path(d).glob("test_*_features.py")) + sorted(Path(d).glob("test_*_problem.py"))
    defined = set()
    for p in paths:
        defined |= set(re.findall(r"def (test_\w+)\(", Path(p).read_text(encoding="utf-8")))
    seen_f, seen_t, name_to = set(), set(), {}
    for no, fid, tests in rows:
        where = f"FEATURE_MAP.md:{no}"
        fm = F_RE.match(fid)
        if not fm:
            out.append(f"{where} 기능 ID 형식이 틀리다: {fid}")
        if fid in seen_f:
            out.append(f"{where} 기능 ID가 중복이다: {fid}")
        seen_f.add(fid)
        for tid, name in tests:  # 테스트 칸이 빈 행은 반복이 돌지 않아 건너뛴다
            tm = T_RE.match(tid)
            if not tm:
                out.append(f"{where} 테스트 ID 형식이 틀리다: {tid}")
            elif fm and (tm.group(1), tm.group(2)) != fm.groups():
                out.append(f"{where} 테스트 ID {tid}의 영역·번호가 기능 ID {fid}와 다르다")
            if tid in seen_t:
                out.append(f"{where} 테스트 ID가 중복이다: {tid}")
            seen_t.add(tid)
            if name not in defined:
                out.append(f"{where} 테스트 {name}이(가) 테스트 폴더에 없다")
            name_to[name] = (fid, tid)
    seen_c = set()
    for name, (loc, fid, tid) in read_test_comments(paths).items():
        if tid:
            if tid in seen_c:
                out.append(f"{loc} 주석 테스트 ID가 중복이다: {tid}")
            seen_c.add(tid)
        if name not in name_to:
            out.append(f"{loc} 주석에 ID가 있는데 매핑에 {name}이(가) 없다")
            continue
        mf, mt = name_to[name]
        if tid and tid != mt:
            out.append(f"{loc} 주석 테스트 ID {tid}가 매핑 {mt}와 다르다")
        if fid and fid != mf:
            out.append(f"{loc} 주석 기능 ID {fid}가 매핑 {mf}와 다르다")
    return out
