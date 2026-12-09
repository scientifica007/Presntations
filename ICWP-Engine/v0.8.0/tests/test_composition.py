import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from operations import compile_deck
from composition import expand_composition
from contract import parse,ContractError
P=ROOT/'examples/composition-v3.json'
class Composition(unittest.TestCase):
 def setUp(self):self.raw=parse(P)
 def compile(self):return compile_deck(self.raw,P)
 def reject(self,fn,code):
  fn(self.raw)
  with self.assertRaises(ContractError) as e:self.compile()
  self.assertEqual(e.exception.code,code)
 def template(self):return self.raw['composition']['library']['analysis-cycle']
 def seq(self):return self.raw['composition']['sequence']
 def test_clean(self):
  d,w=self.compile();self.assertEqual(w,[]);self.assertEqual(len(d['shots']),12);self.assertEqual(sum(len(s['cues']) for s in d['shots']),46)
 def test_determinism(self):self.assertEqual(self.compile(),self.compile())
 def test_input_immutable(self):
  before=copy.deepcopy(self.raw);self.compile();self.assertEqual(before,self.raw)
 def test_equivalent_expansion(self):self.assertEqual(self.compile(),compile_deck(expand_composition(self.raw),P))
 def test_namespaces(self):
  d,_=self.compile();ids=[s['id'] for s in d['shots']];self.assertEqual(len(ids),len(set(ids)));self.assertIn('training--decomposition',ids);self.assertIn('assessment--decomposition',ids)
 def test_bindings(self):
  d,_=self.compile();self.assertEqual(d['shots'][2]['elements'][0]['text'],'اتساق التكوين');self.assertEqual(d['shots'][7]['elements'][0]['text'],'اتساق التقييم')
 def test_local_checks(self):
  d,_=self.compile();self.assertIn({'rule':'VD-04','before':'assessment--intro/question','after':'assessment--intro/concept'},d['checks'])
 def test_inserted_attention_preserves_visibility_and_geometry(self):
  d,_=self.compile();cs=d['shots'][2]['cues'];self.assertEqual(cs[-3]['show'],cs[-2]['show']);self.assertEqual(cs[-2]['show'],cs[-1]['show']);self.assertEqual(cs[-3]['move'],cs[-1]['move']);self.assertEqual(cs[-2]['emphasis']['mode'],'focus');self.assertEqual(cs[-1]['emphasis']['mode'],'reset')
 def test_attention_middle(self):
  self.template()['shots'][2]['attention_steps']=[{'after':'cue-003','id':'early','note':'أبرز المكوّن الأول.','emphasis':{'mode':'focus','targets':['goal'],'reason':'تركيز'}}];d,_=self.compile();c=d['shots'][2]['cues'];self.assertEqual(c[3]['id'],'early');self.assertEqual(c[3]['show'],c[2]['show']);self.assertEqual(c[4]['id'],'cue-004')
 def test_manual_attention(self):self.assertEqual(self.compile()[0]['shots'][4]['cues'][-1]['emphasis']['mode'],'confirm')
 def test_conflict(self):self.reject(lambda d:d.update(shots=[]),'COMPOSITION_CONFLICT')
 def test_unknown_template(self):self.reject(lambda d:self.seq()[0].update(use='missing'),'COMPOSITION_TEMPLATE')
 def test_duplicate_instance(self):self.reject(lambda d:self.seq()[1].update(id='training'),'DUPLICATE_ID')
 def test_missing_arg(self):self.reject(lambda d:self.seq()[0]['args'].pop('context'),'REQUIRED')
 def test_extra_arg(self):self.reject(lambda d:self.seq()[0]['args'].update(other='x'),'UNKNOWN_FIELD')
 def test_nontext_arg(self):self.reject(lambda d:self.seq()[0]['args'].update(context=[]),'TYPE')
 def test_unused_param(self):self.reject(lambda d:self.template()['params'].append('unused'),'COMPOSITION_PARAM')
 def test_duplicate_param(self):self.reject(lambda d:self.template()['params'].append('context'),'COMPOSITION_PARAM')
 def test_undeclared_param(self):self.reject(lambda d:self.template()['shots'][0]['elements'][0].update(text={'$param':'missing'}),'COMPOSITION_PARAM')
 def test_duplicate_local_id(self):self.reject(lambda d:self.template()['shots'][1].update(id='bridge'),'DUPLICATE_ID')
 def test_unknown_local_check(self):self.reject(lambda d:self.template()['checks'][0].update(after='missing'),'COMPOSITION_CHECK')
 def test_invalid_anchor(self):self.reject(lambda d:self.template()['shots'][2]['attention_steps'][0].update(after='missing'),'COMPOSITION_ANCHOR')
 def test_duplicate_cue(self):self.reject(lambda d:self.template()['shots'][2]['attention_steps'][0].update(id='cue-005'),'DUPLICATE_ID')
 def test_hidden_target(self):self.reject(lambda d:self.template()['shots'][2]['attention_steps'][0].update(after='cue-001'),'EMPHASIS_TARGET')
 def test_null_attention(self):self.reject(lambda d:self.template()['shots'][2].update(attention_steps=None),'TYPE')
 def test_bad_entry(self):self.reject(lambda d:self.seq()[0].update(entry=[{'from':'x','to':'y'}]),'COMPOSITION_LINK')
 def test_optional_route(self):
  self.raw['navigation']={'routes':[{'from':'training--conclusion','choices':[{'label':'تفصيل','to':'assessment--bridge'},{'label':'اختصار','to':'synthesis--bridge'}]}]};d,_=self.compile();self.assertEqual(len(d['navigation']['training--conclusion']),2)
 def test_bypassed_bridge(self):self.reject(lambda d:d.update(navigation={'routes':[{'from':'training--conclusion','choices':[{'label':'تمهيد','to':'assessment--bridge'},{'label':'تجاوز','to':'assessment--intro'}]}]}),'COMPOSITION_ROUTE_CHECK')
 def test_bypassed_declared_question(self):
  self.raw['checks']=[{'rule':'VD-04','before':'assessment--intro/question','after':'synthesis--compare/basis'}]
  self.reject(lambda d:d.update(navigation={'routes':[{'from':'training--conclusion','choices':[{'label':'تفصيل','to':'assessment--bridge'},{'label':'اختصار','to':'synthesis--bridge'}]}]}),'COMPOSITION_ROUTE_CHECK')
 def test_cross_instance_continuity(self):
  # A template's first shot may be linked explicitly from the preceding instance.
  lib=self.raw['composition']['library'];lib['analysis-cycle']['shots'][0]['elements'][0].update(text={'$param':'bridge'});self.seq()[1]['args']['bridge']='اتساق التكوين';self.seq()[1]['entry']=[{'from':'alignment','to':'title'}]
  # Same label but differing colors/weights would fail; current accent colors match.
  d,_=self.compile();self.assertEqual(d['shots'][5]['continuity'],self.seq()[1]['entry'])
if __name__=='__main__':unittest.main(verbosity=2)
