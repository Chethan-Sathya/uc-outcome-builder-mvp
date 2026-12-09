import unittest
from engine import start,report,coverage,KB

def row(k,q=None): return {'key':k,'quantity':q}
class EngineTests(unittest.TestCase):
    def test_safety(self): self.assertEqual(start('Sparks from exposed wire','Bengaluru','Yes')['route'],'safety_escalation')
    def test_no_need(self): self.assertEqual(start('No need','Bengaluru','No')['route'],'no_need')
    def test_city(self): self.assertEqual(start('Clean bathroom','Other city','Yes')['route'],'out_of_scope')
    def test_privacy(self): self.assertEqual(start('test@example.com','Bengaluru','Yes')['route'],'privacy_block')
    def test_missing_city(self): self.assertEqual(start('Clean bathroom','Select','Yes')['route'],'clarify')
    def test_confirm(self): self.assertEqual(report([row('bathroom',1)],False)['decision'],'confirm')
    def test_no_quantity(self): self.assertEqual(report([row('bathroom')],True)['decision'],'clarify')
    def test_empty(self): self.assertEqual(report([],True)['decision'],'no_need')
    def test_single(self): self.assertEqual(report([row('bathroom',1),row('floor_tiles')],True)['packages'],['S01','S02'])
    def test_mirror(self): self.assertEqual(coverage('mirror',2,'S01')['state'],'potential_addon')
    def test_bundle_no_assumption(self): self.assertEqual(coverage('mirror',2,'S03')['state'],'unknown')
    def test_bundle_fans(self): self.assertIn('S06',report([row('bathroom',2),row('ceiling_fan',2)],True)['packages'])
    def test_no_unrequested_bundle(self): self.assertNotIn('S06',report([row('bathroom',2)],True)['packages'])
    def test_no_oversize_bundle(self): self.assertNotIn('S06',report([row('bathroom',2),row('ceiling_fan',1)],True)['packages'])
    def test_only_mirror(self): self.assertEqual(report([row('mirror',1)],True)['packages'],[None])
    def test_unknown_taps(self): self.assertEqual(coverage('tap_fittings',None,'S01')['state'],'unknown')
    def test_stain(self): self.assertEqual(coverage('hard_water_stain',None,'S01')['state'],'unknown')
    def test_no_key(self): self.assertIn('fallback',[t['tool'] for t in start('Clean one bathroom','Bengaluru','Yes','ai')['trace']])
    def test_mock_model(self): self.assertEqual(start('Clean one bathroom','Bengaluru','Yes','ai','mock',extractor=lambda *a:('extract',[row('bathroom',1)]))['rows'],[row('bathroom',1)])
    def test_invalid_mock(self): self.assertIn('fallback',[t['tool'] for t in start('Clean one bathroom','Bengaluru','Yes','ai','mock',extractor=lambda *a:('extract',[row('invented',1)]))['trace']])
    def test_duplicate(self): self.assertEqual(report([row('mirror',1),row('mirror',2)],True)['decision'],'clarify')
    def test_trace(self): self.assertEqual([t['tool'] for t in report([row('bathroom',1)],True)['trace']],['confirmation','knowledge_retrieval','coverage_validator','report_generator'])
    def test_known_refs(self):
        r=report([row('bathroom',1),row('mirror',2),row('hard_water_stain')],True)
        ids={x['record_id'] for x in KB['records']}
        self.assertTrue(all(set(c['refs'])<=ids for row in r['rows'] for c in row['cells']))
if __name__=='__main__': unittest.main()
