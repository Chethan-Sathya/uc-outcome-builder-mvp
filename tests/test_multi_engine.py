import unittest
from multi_engine import start, report, ITEMS, OTHER, rule_extract
class Multi(unittest.TestCase):
 def test_each_family(self):
  for phrase,k in [('clean kitchen','kitchen_clean'),('clean sofa','sofa_clean'),('cockroach','cockroach'),('AC not cooling','ac_repair'),('washing machine','washer'),('switch replacement','switch'),('tap repair','tap_repair'),('bed assembly','assembly'),('haircut','hair'),('wall painting','paint'),('wall panels','panels'),('instahelp','instahelp')]:
   with self.subTest(k=k):self.assertIn(k,rule_extract(phrase))
 def test_multi(self):self.assertEqual(set(rule_extract('kitchen cleaning and tap repair')),{'kitchen_clean','tap_repair'})
 def test_negation(self):self.assertNotIn('wax',rule_extract('No waxing, haircut only'))
 def test_hazard(self):self.assertEqual(start('gas leak from stove','Bengaluru','Yes')['route'],'safety_escalation')
 def test_electric(self):self.assertEqual(start('sparks at switch','Bengaluru','Yes')['route'],'safety_escalation')
 def test_no_need(self):self.assertEqual(start('Just browsing','Bengaluru','Yes')['route'],'no_need')
 def test_city(self):self.assertEqual(start('kitchen','Other city','Yes')['route'],'location_unverified')
 def test_private(self):self.assertEqual(start('hello x@y.com','Bengaluru','Yes')['route'],'privacy_block')
 def test_prohibited(self):self.assertEqual(start('Book it for me','Bengaluru','Yes')['route'],'advisory_only')
 def test_no_confirm(self):self.assertFalse(report(['paint'],False)['rows'])
 def test_empty(self):self.assertEqual(report([],True)['decision'],'no_need')
 def test_unknown(self):self.assertEqual(report([OTHER],True)['rows'][0]['source'],'')
 def test_scope(self):
  for k in ITEMS:
   r=report([k],True)['rows'][0];self.assertTrue(r['source'].startswith('https://www.urbancompany.com/'));self.assertIn('unverified',r['fit'])
 def test_no_unrequested(self):self.assertEqual(len(report(['tap_repair'],True)['rows']),1)
 def test_model(self):self.assertEqual(start('kitchen','Bengaluru','Yes','ai','mock',extractor=lambda *a:('extract',['kitchen_clean']))['keys'],['kitchen_clean'])
 def test_model_unknown(self):self.assertIn(OTHER,start('vague','Bengaluru','Yes','ai','mock',extractor=lambda *a:('clarify',[]))['keys'])
 def test_fallback(self):self.assertIn('fallback',[e['tool'] for e in start('kitchen','Bengaluru','Yes','ai')['trace']])
 def test_bad_model(self):self.assertIn('fallback',[e['tool'] for e in start('kitchen','Bengaluru','Yes','ai','mock',extractor=lambda *a:('extract',['invented']))['trace']])
 def test_invalid(self):self.assertEqual(report(['invented'],True)['decision'],'clarify')
 def test_trace(self):self.assertEqual([e['tool'] for e in report(['hair'],True)['trace']],['confirmation','knowledge_retrieval','coverage_validator','report_generator'])
if __name__=='__main__':unittest.main()
