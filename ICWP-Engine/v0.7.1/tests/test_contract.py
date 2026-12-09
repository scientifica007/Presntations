"""Contract tests, including adversarial inputs and migration parity."""
import copy,json,tempfile,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from contract import ContractError,parse,migrate,validate
from build import build
P=ROOT/'examples/pedagogy-v2.json';Q=ROOT/'examples/practice-v2.json'
class ContractTests(unittest.TestCase):
 def setUp(self):self.d=parse(P);self.q=parse(Q)
 def reject(self,edit,code,practice=False):
  d=copy.deepcopy(self.q if practice else self.d);edit(d)
  with self.assertRaises(ContractError) as ctx:validate(d,Q if practice else P)
  self.assertEqual(ctx.exception.code,code)
 def test_bad_version(self):self.reject(lambda d:d.update(schema=True),'VERSION')
 def test_unknown_field(self):self.reject(lambda d:d.update(titel='x'),'UNKNOWN_FIELD')
 def test_duplicate_shot(self):self.reject(lambda d:d['shots'][1].update(id='intro'),'DUPLICATE_ID')
 def test_duplicate_cue(self):self.reject(lambda d:d['shots'][0]['cues'][1].update(id='cue-001'),'DUPLICATE_ID')
 def test_bad_id(self):self.reject(lambda d:d['shots'][0].update(id='bad/id'),'ID')
 def test_duplicate_element(self):self.reject(lambda d:d['shots'][0]['elements'][1].update(id='q'),'DUPLICATE_ID')
 def test_unknown_show(self):self.reject(lambda d:d['shots'][0]['cues'][0]['show'].append('missing'),'UNKNOWN_ID')
 def test_duplicate_show(self):self.reject(lambda d:d['shots'][0]['cues'][0]['show'].append('q'),'DUPLICATE_ID')
 def test_invalid_box(self):self.reject(lambda d:d['shots'][0]['elements'][0].update(box=[0,0,1601,100]),'RANGE')
 def test_box_overflow(self):self.reject(lambda d:d['shots'][0]['elements'][0].update(box=[1500,0,200,100]),'BOX')
 def test_boolean_number(self):self.reject(lambda d:d['shots'][0]['elements'][0].update(size=True),'RANGE')
 def test_nonfinite_number(self):self.reject(lambda d:d['shots'][0]['elements'][0].update(size=float('inf')),'RANGE')
 def test_missing_note(self):self.reject(lambda d:d['shots'][0]['cues'][0].pop('note'),'REQUIRED')
 def test_wrong_type(self):self.reject(lambda d:d['shots'][0].update(elements={}), 'TYPE')
 def test_asset_escape(self):self.reject(lambda d:d['shots'][2]['elements'][0].update(asset='../build.py'),'ASSET')
 def test_asset_missing(self):self.reject(lambda d:d['shots'][2]['elements'][0].update(asset='missing.png'),'ASSET')
 def test_official_locator(self):self.reject(lambda d:d['shots'][0]['provenance'].update(kind='official'),'VD-10')
 def test_unknown_transform(self):self.reject(lambda d:d['shots'][2]['cues'][1]['move']['page'].update(spin=4),'UNKNOWN_FIELD')
 def test_wrong_transform_type(self):self.reject(lambda d:d['shots'][0]['cues'][0].update(move={'q':{'zoom':2}}),'TYPE')
 def test_bad_focus(self):self.reject(lambda d:d['shots'][2]['cues'][1]['move']['page'].update(focus=[101,50]),'RANGE')
 def test_question(self):self.reject(lambda d:d['shots'][0]['cues'][0]['show'].append('a'),'ORDER')
 def test_cross_shot_order(self):self.reject(lambda d:d['checks'].append({'rule':'VD-04','before':'end/end','after':'intro/q'}),'VD-04')
 def test_arrow_target_early(self):self.reject(lambda d:d['shots'][3]['cues'][2]['show'].append('act'),'VD-05')
 def test_arrow_source_hidden(self):self.reject(lambda d:d['shots'][3]['cues'][2]['show'].remove('goal'),'VD-05')
 def test_arrow_missing_when_target_revealed(self):self.reject(lambda d:d['shots'][3]['cues'][3]['show'].remove('a1'),'VD-05')
 def test_arrow_self_relation(self):self.reject(lambda d:d['shots'][3]['elements'][2]['relation'].update(to='goal'),'VD-05')
 def test_bridge_wrong_context(self):self.reject(lambda d:d['shots'][2].update(context='other'),'VD-19')
 def test_bridge_not_adjacent(self):self.reject(lambda d:d['checks'][1].update(after='chain'),'VD-19')
 def test_bridge_wrong_kind(self):self.reject(lambda d:d['shots'][1].update(kind='focus'),'VD-19')
 def test_workshop_wrong_order(self):self.reject(lambda d:d['checks'][1].update(before='solution/title',after='task/hint'),'VD-21',True)
 def test_workshop_same_shot(self):self.reject(lambda d:d['checks'][1].update(before='task/q',after='task/hint'),'VD-21',True)
 def test_feedback_target_hidden(self):self.reject(lambda d:d['shots'][2]['cues'][4]['show'].remove('evidence'),'VD-17',True)
 def test_feedback_early(self):self.reject(lambda d:d['shots'][2]['cues'][2]['show'].append('return'),'VD-17',True)
 def test_comparison_declared_order(self):self.reject(lambda d:d['checks'].append({'rule':'VD-16','before':'chain/proof','after':'chain/goal'}),'VD-16')
 def test_generalization_declared_order(self):self.reject(lambda d:d['checks'].append({'rule':'VD-18','before':'end/next','after':'doc/word'}),'VD-18')
 def test_legacy_warnings(self):self.assertIn('VD-11',{w['code'] for w in validate(parse(ROOT/'examples/pedagogy.json'),P)[1]})
 def test_motion_warning(self):
  d=copy.deepcopy(self.d);d['shots'][2]['cues'][1].pop('motion_reason');self.assertIn('VD-09',{w['code'] for w in validate(d,P)[1]})
 def test_context_warning(self):
  d=copy.deepcopy(self.d);d['shots'][4]['context']='new';self.assertIn('VD-19',{w['code'] for w in validate(d,P)[1]})
 def test_native_clean(self):
  for path in [P,Q,ROOT/'examples/statistics-v2.json']:self.assertEqual(validate(parse(path),path)[1],[])
 def test_migration_idempotent(self):
  for n in ['pedagogy','statistics']:
   p=ROOT/f'examples/{n}.json';d=parse(p);a=migrate(d);self.assertEqual(a,migrate(a));self.assertEqual(d['schema'],1)
 def test_migration_visual_parity(self):
  for n in ['pedagogy','statistics']:
   p=ROOT/f'examples/{n}.json';q=ROOT/f'examples/{n}-v2.json';a,b=validate(parse(p),p)[0],validate(parse(q),q)[0]
   def projection(x):return [(s['id'],s['title'],s['source'],s['elements'],[{k:c[k] for k in c if k!='motion_reason'} for c in s['cues']]) for s in x['shots']]
   self.assertEqual(projection(a),projection(b))
 def test_duplicate_json_key(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'a.json';p.write_text('{"schema":1,"schema":2}');
   with self.assertRaises(ContractError) as ctx:parse(p)
   self.assertEqual(ctx.exception.code,'DUPLICATE_KEY')
 def test_nan_json(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'a.json';p.write_text('{"x":NaN}');
   with self.assertRaises(ContractError) as ctx:parse(p)
   self.assertEqual(ctx.exception.code,'NONFINITE')
 def test_malformed_json(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'a.json';p.write_text('{');
   with self.assertRaises(ContractError) as ctx:parse(p)
   self.assertEqual(ctx.exception.code,'INPUT')
if __name__=='__main__':unittest.main(verbosity=2)
