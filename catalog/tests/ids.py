"""ID 검사의 공통 로직 — notes/FEATURE_MAP.md의 기능 · 테스트 ID가 CLAUDE.md 「이름 규칙」을 지키는지 본다.

- 형식: 기능 ID F-{DOMAIN}-{NNN}, 테스트 ID T-{DOMAIN}-{NNN}-{TYPE}-{NNN}
- 중복 · 끊어진 참조: 같은 ID가 두 행에 있거나, 매핑이 부르는 테스트 이름이 테스트 파일에 없거나,
  테스트 위 주석의 ID가 매핑에 없으면 어긋난 것이다.
- 테스트 칸이 빈 행(테스트 전 기능)은 건너뛴다.
"""

import re
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
MAP_FILE = BASE / "notes" / "FEATURE_MAP.md"
DOMAINS = ("CATALOG", "PRICING", "PICKUP", "COMMON")
TYPES = ("FUNC", "REG", "INT", "PERF")

FEATURE_ID = re.compile(r"^F-(" + "|".join(DOMAINS) + r")-(\d{3})$")
TEST_ID = re.compile(r"^T-(" + "|".join(DOMAINS) + r")-(\d{3})-(" + "|".join(TYPES) + r")-(\d{3})$")
COMMENT_IDS = re.compile(r"T-[A-Z]+-\d{3}-[A-Z]+-\d{3}")
TEST_DEF = re.compile(r"^\s*def (test_\w+)\(", re.M)


def read_map():
    """매핑 표의 행을 [{feature, name, code, tests: [(테스트 ID, [테스트 이름])]}]로 읽는다."""
    rows = []
    for line in MAP_FILE.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or not cells[0].startswith("F-"):
            continue
        tests = []
        for part in filter(None, (p.strip() for p in cells[3].split(";"))):
            ident, _, names = part.partition("→")
            tests.append((ident.strip(), [n.strip() for n in names.split("·") if n.strip()]))
        rows.append({"feature": cells[0], "name": cells[1], "code": cells[2], "tests": tests, "raw_tests": cells[3]})
    return rows


def test_files():
    return sorted(BASE.glob("*/tests/test_*.py"))


def defined_tests():
    """{테스트 이름: 파일} — 모든 앱의 테스트 파일에서 읽는다(ID 검사 파일 자신은 뺀다)."""
    found = {}
    for file in test_files():
        if file.stem.endswith("_ids"):
            continue
        for name in TEST_DEF.findall(file.read_text(encoding="utf-8")):
            found[name] = file
    return found


def comment_ids():
    """테스트 파일의 주석에 적힌 테스트 ID 목록."""
    found = []
    for file in test_files():
        if file.stem.endswith("_ids"):
            continue
        found += COMMENT_IDS.findall(file.read_text(encoding="utf-8"))
    return found


def problems_in_map(domains=None):
    """어긋난 곳을 {"형식": [...], "중복": [...], "참조": [...]}로 돌려준다.

    domains를 주면 그 도메인의 행과 주석만 본다(문제마다 담당이 자기 도메인만 확인한다).
    """
    found = {"형식": [], "중복": [], "참조": []}

    def mine(fid):
        return domains is None or fid.split("-")[1] in domains

    all_rows = read_map()
    rows = [r for r in all_rows if mine(r["feature"])]
    defined = defined_tests()
    seen_features, seen_tests = set(), set()
    for row in rows:
        fid = row["feature"]
        if not FEATURE_ID.match(fid):
            found["형식"].append(f"기능 ID 형식이 다르다: {fid}")
        if fid in seen_features:
            found["중복"].append(f"기능 ID가 겹친다: {fid}")
        seen_features.add(fid)
        if not row["raw_tests"]:
            continue  # 테스트 전 기능은 건너뛴다
        for tid, names in row["tests"]:
            if not TEST_ID.match(tid):
                found["형식"].append(f"{fid}: 테스트 ID 형식이 다르다: {tid or '(빈 칸)'}")
                continue
            if tid in seen_tests:
                found["중복"].append(f"테스트 ID가 겹친다: {tid}")
            seen_tests.add(tid)
            if tid.split("-")[1:3] != fid.split("-")[1:3]:
                found["참조"].append(f"{fid}: 테스트 ID {tid}의 도메인 · 기능 번호가 기능 ID와 다르다")
            if not names:
                found["참조"].append(f"{fid}: {tid}에 테스트 이름이 없다")
            for name in names:
                if name not in defined:
                    found["참조"].append(f"{fid}: 매핑의 테스트 {name}이(가) 테스트 파일에 없다(끊어진 참조)")
    known = {tid for row in all_rows for tid, _ in row["tests"]}
    for tid in comment_ids():
        if tid.split("-")[1] in (domains or DOMAINS) and tid not in known:
            found["참조"].append(f"테스트 주석의 ID가 매핑에 없다: {tid}")
    return found
