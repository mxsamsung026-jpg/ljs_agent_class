from pathlib import Path

from django.test import SimpleTestCase

from catalog.tests.ids import problems


class FeatureMapIdsTest(SimpleTestCase):
    def test_map_matches_tests(self):
        found = problems(("CATALOG", "PRICING", "COMMON"), [Path(__file__).parent])
        self.assertEqual(found, [], "\n" + "\n".join(found))
