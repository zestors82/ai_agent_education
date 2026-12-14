"""문제 2 · 문제 1 영역의 ID 검사 — notes/FEATURE_MAP.md가 CLAUDE.md 「이름 규칙」의 ID 규칙을 지키는지 본다."""

from django.test import SimpleTestCase

from catalog.tests.ids import problems_in_map

DOMAINS = ("CATALOG", "PRICING", "COMMON")


class IdRuleTest(SimpleTestCase):
    def check(self, kind):
        found = problems_in_map(DOMAINS)[kind]
        self.assertEqual(found, [], "\n".join(found))

    # ID 형식: 기능 ID · 테스트 ID가 규칙의 꼴이다
    def test_ids_format(self):
        self.check("형식")

    # ID 중복: 같은 ID가 두 행에 없다
    def test_ids_unique(self):
        self.check("중복")

    # ID 참조: 매핑의 테스트 이름이 테스트 파일에 있고, 주석의 ID가 매핑에 있다
    def test_ids_references(self):
        self.check("참조")
