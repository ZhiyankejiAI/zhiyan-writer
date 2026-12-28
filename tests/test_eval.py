"""离线检查评审链条与完整性，使用临时合成评分，禁止写入真实实验。"""
from pathlib import Path
import sys
import tempfile
import unittest
import json
import re

ROOT=Path(__file__).resolve().parents[1]
SKILL=ROOT/'chinese-writing-director'
sys.path.insert(0,str(SKILL/'scripts'))
import run_eval as ev


class Eval(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.tmp=Path(td.name)
        self.cases=ev.bank()

    def test_fields(self):
        self.assertEqual(len(self.cases),34)
        self.assertEqual([r['original'] for k,r in self.cases.items() if k.startswith('D')][:4],[
            '游客可以拒绝识别，也能继续游览。','先做一套示范点，验收后再复制。',
            '先拆清建设费和运行费，再比较报价。','试点结束后，凭什么决定扩点？'])
        self.assertTrue(all(c['human_feedback'] is None for c in self.cases.values()))

    def test_links(self):
        for p in SKILL.rglob('*.md'):
            for link in re.findall(r'\]\(([^)]+)\)',p.read_text('utf-8')):
                if not link.startswith('http'):
                    self.assertTrue((p.parent/link).is_file(),(p,link))

    def test_duplicate(self):
        bad=self.tmp/'dup.json'
        bad.write_text('{"id":1,"id":2}',encoding='utf-8')
        with self.assertRaises(ValueError):
            ev.load(bad)

    def test_scale(self):
        self.assertEqual(ev.total(ev.MAX,True),100)
        self.assertEqual(ev.total([25,15,15,15,None,10,10],False),100)
        self.assertEqual(ev.total([20,15,15,15,None,10,10],False),94.44)
        for bad in [ev.MAX, [True,1,2,3,None,4,5],[26,1,1,1,None,1,1]]:
            with self.assertRaises(ValueError):
                ev.total(bad,False)

    def test_external(self):
        template=ev.external_template(self.cases)
        for f in template.keys()-{'rows'}:
            template[f]='mock'
        for r in template['rows']:
            r['output']='test'
        p=self.tmp/'ok.json'
        ev.save(p,template)
        self.assertEqual(set(ev.external(self.cases,p)),set(self.cases))
        template['rows'][0]['prompt']+='X'
        q=self.tmp/'bad.json'
        ev.save(q,template)
        with self.assertRaises(ValueError):
            ev.external(self.cases,q)

    def test_blind(self):
        dest=self.tmp/'packet'
        data={a:{k:k for k in self.cases} for a in ev.ARMS}
        ev.blind(self.cases,data,dest,123)
        reviews=[]
        for p in (dest/'review').glob('*.json'):
            for r in ev.load(p):
                self.assertEqual(set(r),set(ev.PUBLIC)|{'title','answers'})
                for token in r['answers']:
                    scores=ev.MAX.copy()
                    if not r['title']:
                        scores[4]=None
                    reviews.append(dict(token=token,scores=scores,reason='fixture',reviewer='mock',critical=True))
        missing=self.tmp/'missing.json'
        ev.save(missing,reviews[1:])
        with self.assertRaises(ValueError):
            ev.summarize(self.cases,dest,[missing])
        ok=self.tmp/'ok.json'
        ev.save(ok,reviews)
        result=ev.summarize(self.cases,dest,[ok])
        self.assertEqual(len(result['rows']),4*len(self.cases))
        self.assertTrue(all(r['total']==100 and not r['passed'] for r in result['rows']))
        with self.assertRaises(ValueError):
            ev.summarize(self.cases,dest,[ok,ok])
        (dest/'review'/'A.json').write_text('[]',encoding='utf8')
        with self.assertRaises(ValueError):
            ev.summarize(self.cases,dest,[ok])

if __name__=='__main__':
    unittest.main()
