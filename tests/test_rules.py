import unittest
from app import records, audit

class MigrationTests(unittest.TestCase):
    def test_REQ_01_legacy_matches_independent_fixture(self):
        self.assertEqual({r['id']:r['harvestable'] for r in records('legacy')},{'F-001':1000,'F-002':960,'F-003':0})
    def test_REQ_01_detect_seeded_defect(self):
        self.assertEqual({r['id']:r['delta'] for r in audit() if r['status']=='FAIL'},{'F-001':200,'F-003':400})
    def test_REQ_01_fixed_matches_independent_fixture(self):
        self.assertEqual({r['id']:r['harvestable'] for r in records('v2',True)},{'F-001':1000,'F-002':960,'F-003':0})
    def test_REQ_02_fixed_no_discrepancies(self):
        self.assertTrue(all(r['status']=='PASS' for r in audit(True)))

if __name__=='__main__':unittest.main()
