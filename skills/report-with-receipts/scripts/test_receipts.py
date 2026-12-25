"""Run: python3 -m unittest discover -s scripts"""
import copy, json, sys, tempfile, unittest
from decimal import Decimal as D
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import receipts as r
CSV = 'date,who,amount\n2026-11-01,Ann,"$1,200.50"\n2026-11-30 18:00,Bob,10\n2026-12-01,Ann,(5)\n'
class T(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = Path(self.t.name); (self.d / 'a.csv').write_text(CSV)
        self.s = {'title': 'Report', 'summary': 'Sales were {{s}}.', 'data': {'a': 'a.csv'}, 'facts': {'s': {'sum': 'amount', 'format': 'money'}}}
    def tearDown(self): self.t.cleanup()
    def go(self, s=None): return r.work(s or self.s, self.d)[1]
    def probs(self, **k): s = {**self.s, **k}; return r.check(s, self.go(s))[0]
    def bad(self, words, **f):
        s = copy.deepcopy(self.s); s['facts']['x'] = f
        with self.assertRaises(r.Stop) as e: self.go(s)
        self.assertIn(words, str(e.exception))
    def test_numbers(self):
        for a, b in [('$1,204.50', '1204.50'), ('(12)', '-12'), ('-$5', '-5'), ('4.5%', '4.5'), ('₹1,20,000', '120000'), ('1e3', '1000'), ('1 200', '1200'), ('.5', '.5')]: self.assertEqual(r.num(a), D(b), a)
        for a in ['', '-', 'abc', '1.234,56', '12 apples', '2026-11-01', '1,23']: self.assertIsNone(r.num(a), a)
    def test_sum_and_exact_cents(self): self.assertEqual(self.go()['s']['shown'], '$1,205.50')
    def test_last_day_is_kept(self):
        self.s['facts']['s']['where'] = {'date': {'from': '2026-11-01', 'to': '2026-11-30'}}; f = self.go()['s']; self.assertEqual((f['shown'], f['lines']), ('$1,210.50', [2, 3]))
    def test_typed_numbers_are_caught(self):
        for t in ['{{s}} and 40% more', 'We got 312 orders {{s}}', 'Sales doubled to {{s}}', '{{s}}, about $3k', 'five times {{s}}']: self.assertTrue(self.probs(summary=t), t)
        self.assertEqual(self.probs(), [])
    def test_typed_numbers_everywhere(self):
        for k, v in [('title', 'Up 9%'), ('sections', [{'title': 'Up 9%'}]), ('sections', [{'list': ['Spend 50 more']}]), ('sections', [{'note': '7 days'}]), ('sections', [{'bars': [{'title': 'Top 3', 'facts': ['s']}]}])]: self.assertTrue(self.probs(**{k: v}), (k, v))
        s = copy.deepcopy(self.s); s['facts']['s']['label'] = 'Sales, up 20%'; self.assertTrue(r.check(s, self.go(s))[0])
    def test_allow(self): self.assertEqual(self.probs(summary='{{s}} in 2026', allow={'2026': 'the year'}), [])
    def test_unknown_fact(self): self.assertTrue(self.probs(summary='{{nope}}')); self.assertTrue(self.probs(sections=[{'cards': ['nope']}]))
    def test_bad_specs(self):
        self.bad('no column', sum='amout'); self.bad('no rows match', count=True, where={'who': 'ann'}); self.bad('not a number', sum='who'); self.bad('exactly one', sum='amount', count=True)
        self.bad('no fact with that name', divide=['s', 'zz']); self.bad('depends on itself', divide=['x', 's']); self.bad('unknown rule', count=True, where={'who': {'like': 'A'}}); self.bad('Cannot compare', count=True, where={'who': {'from': '2026-01-01'}})
    def test_divide_by_zero(self): self.s['facts']['z'] = {'count': True, 'where': {'who': 'Zed'}, 'zero_ok': True}; self.bad('cannot divide', divide=['s', 'z'])
    def test_total_row_and_ragged_and_dupes(self):
        (self.d / 'b.csv').write_text('n,v\nA,1\nA,1\na ,2\nTotal,4\n'); o = '\n'.join(r.look(r.read(self.d / 'b.csv'))); self.assertIn('TOTAL ROW', o); self.assertIn('DUPLICATE', o); self.assertIn('TWO WAYS', o)
        (self.d / 'c.csv').write_text('Report title\nn,v\nA,1\n')
        with self.assertRaises(r.Stop): r.read(self.d / 'c.csv')
    def test_encodings(self):
        for enc in ('utf-8-sig', 'utf-16', 'cp1252'): (self.d / 'e.csv').write_bytes('n;v\nCafé;3\n'.encode(enc)); self.assertEqual(r.read(self.d / 'e.csv')['rows'][0][1], {'n': 'Café', 'v': '3'}, enc)
    def test_hidden_column_never_reaches_the_file(self):
        self.s['hide_columns'] = ['who']; t, f = r.work(self.s, self.d); p = r.build(self.s, t, f, {'s'}); self.assertNotIn('Ann', p); self.assertIn('1,200.50', p)
    def test_html_is_escaped(self):
        (self.d / 'a.csv').write_text(CSV.replace('Bob', '</script><img src=x>')); self.s['title'] = '<b>x</b>'; t, f = r.work(self.s, self.d); p = r.build(self.s, t, f, {'s'}); self.assertNotIn('<img', p); self.assertNotIn('<b>x</b>', p)
    def test_example(self):
        d = Path(__file__).parent.parent / 'example'; s = json.loads((d / 'report.json').read_text()); f = r.work(s, d)[1]; self.assertEqual(r.check(s, f)[0], [])
if __name__ == '__main__': unittest.main()
