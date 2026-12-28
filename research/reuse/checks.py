"""Check data integrity, scoring, and decisions from the archived session run."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

from analyse import check_answer,load,summary
from study import MODES


class ReuseChecks(unittest.TestCase):
    def test_sessions(self):
        from study import sessions,jobs,stream
        groups=list(sessions())
        self.assertEqual(len(groups),6)
        self.assertEqual(len({x['text'] for g in groups for x in g}),30)
        for a,b,c,d,e in groups:
            self.assertEqual(a['text'].split('\n\n')[0],b['text'].split('\n\n')[0])
            self.assertEqual(len({v['text'].split('\n\n')[-1] for v in (b,c,d)}),1)
            self.assertEqual(c['stale'],[b['answer']])
            self.assertEqual(d['stale'],[b['answer'],c['answer']])
            self.assertEqual(d['answer'],'UNKNOWN')
            self.assertNotIn('UNKNOWN',e['text'])
        starts=[m for k,m,reset,_,r in jobs() if r and reset]
        self.assertEqual(len(set(zip(starts[::3],starts[1::3],starts[2::3]))),6)
        self.assertEqual(len(list(jobs())),91)
        self.assertIsInstance(stream(),bytes)

    def test_grade(self):
        row=dict(answer='UNKNOWN',stale=['Maple','Lake'])
        self.assertTrue(check_answer(row,'  unknown. ','eog')['ok'])
        self.assertFalse(check_answer(row,'unknown','length')['ok'])
        self.assertFalse(check_answer(row,'','eog')['ok'])
        self.assertTrue(check_answer(row,'old\nLAKE.','eog')['stale'])
        self.assertFalse(check_answer(row,'I think Maple','eog')['stale'])

    def test_totals(self):
        rows=load(RUN)
        s=summary(rows)
        self.assertEqual(s,json.loads((HERE/'results.json').read_text()))
        for m in MODES:
            vals=[x['arms'][m] for x in rows]
            self.assertAlmostEqual(sum(x['ms'] for x in vals)/1000,s['overall'][m]['seconds'],places=4)
            self.assertEqual(sum(x['ok'] for x in vals),s['overall'][m]['ok'])
            self.assertEqual(sum(x['kept'] for x in vals),s['overall'][m]['reused'])
            self.assertTrue(all(x['arms'][m]['kept']==0 for x in rows if x['step']=='first'))

    def test_reject_unsafe_trim(self):
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            for name in ('meta.json','tokens.json'):
                (folder/name).write_bytes((RUN/name).read_bytes())
            lines=(RUN/'trace.tsv').read_text().splitlines()
            j=next(i for i,l in enumerate(lines) if l.split('\t')[1]=='reuse')
            fields=lines[j].split('\t')
            fields[4]='32'
            lines[j]='\t'.join(fields)
            (folder/'trace.tsv').write_text('\n'.join(lines)+'\n')
            with self.assertRaises(AssertionError):
                load(folder)


if __name__=='__main__':
    HERE=Path(__file__).resolve().parent
    RUN=Path(sys.argv[1])
    unittest.main(argv=[sys.argv[0],'-v'])
