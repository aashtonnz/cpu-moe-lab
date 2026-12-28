import itertools
import unittest
from cases import CASES, question
from engine import Memory
from english import Clarify, answer, ingest, read
from measure import classify, examples


class Tests(unittest.TestCase):
    def test_default_withdrawal(self):
        for change in ('Cancel the default rule.', 'Withdraw default.', 'Revoke the default instruction.'):
            result = answer('Default to Lima. '+change, 'Where should books go today?')
            self.assertEqual(result.answer, 'UNKNOWN')
            self.assertEqual(result.trace, ('withdrawn','withdrawal'))

    def test_ambiguous_place(self):
        for place in ('it','there','them','here','me'):
            with self.subTest(place=place), self.assertRaises(Clarify):
                ingest('Send drinks to '+place+'.')

    def test_parcel_wording(self):
        history = 'Normally, send fragile parcels to Taupo. Today only, send them to Picton.'
        self.assertEqual(answer(history, "Where should tomorrow’s fragile parcel go?").answer,'Taupo')
        with self.assertRaises(Clarify):
            ingest('Send gifts to Oak and books to Birch. Send them to Park.')

    def test_ambiguous_cancellation(self):
        for phrase in ('Cancel it.', 'Cancel the rule.', 'Revoke that rule.',
                       'Cancel the instruction.', 'Cancel priority.', 'Withdraw giftsx.'):
            with self.subTest(phrase=phrase), self.assertRaises(Clarify):
                ingest('Send gifts to Oslo. '+phrase)

    def test_reserved(self):
        for bad in ('Send default to Oak.', 'Default takes priority.', 'Use Unknown for books.',
                    'Send books to Moss unless late.', 'Do not send books to Ana.',
                    'Ship every third day.', 'Use Oak for not.', 'Today only, withdraw music.'):
            with self.subTest(bad=bad), self.assertRaises(Clarify):
                ingest(bad)

    def test_development(self):
        for case in CASES:
            self.assertNotEqual(case.questions[0][2], case.questions[1][2])
            for day, tags, value, ids in case.questions:
                for style in ('plain','paraphrase'):
                    memory,d,t = read(getattr(case,style),question(day,tags,style))
                    self.assertEqual((memory.events,d,t),(case.events,day,tags))
                    result = memory.decide(d,t)
                    self.assertEqual((result.answer,result.support),(value,ids))

    def test_worked(self):
        self.assertEqual([r['answer'] for r in examples()],['Taupo','Rotorua'])

    def test_session_and_atomicity(self):
        initial = ingest('Default to Oak.')
        later = ingest('Send prints to Fern.', initial)
        with self.assertRaises(Clarify):
            ingest('Send prints to Cedar. Never mind.', later)
        self.assertEqual(initial.decide('today',['prints']).answer,'Oak')
        self.assertEqual(later.decide('today',['prints']).answer,'Fern')
        self.assertEqual(Memory().decide('today',['prints']).answer,'UNKNOWN')

    def test_conflict(self):
        first = ('set','cold','Plum','any')
        second = ('set','new','Oak','today')
        m = Memory((first,second))
        self.assertEqual(m.decide('today',['new','cold']).reason,'conflict')
        d = m.extend(('prefer','new')).decide('today',['new','cold'])
        self.assertEqual((d.answer,d.support,d.priority_id),('Oak',(2,),3))
        self.assertEqual(m.decide('tomorrow',['new','cold']).answer,'Plum')

    def test_expiry_and_revoke_exhaustive(self):
        # Separate oracle scanning backwards until the first applicable update.
        ops = [('set','art',v,w) for v in ('Hill','Oak') for w in ('today','tomorrow','any')]
        ops += [('withdraw','art'),('set','other','Dune','any')]
        for sequence in itertools.product(ops, repeat=4):
            memory = Memory(sequence)
            for day in ('today','tomorrow'):
                expected = 'UNKNOWN'
                for event in reversed(sequence):
                    if event[1]!='art':
                        continue
                    if event[0]=='withdraw':
                        break
                    if event[3] in (day,'any'):
                        expected = event[2]
                        break
                self.assertEqual(memory.decide(day,['art']).answer,expected)

    def test_validation(self):
        for events in [(['prefer','red'],), (('set','cold','West','later'),),
                       (('set','a','UNKNOWN','any'),), (('prefer','*'),), (('move','red'),)]:
            with self.assertRaises(ValueError):
                Memory(events)
        for day,tags in [('today',[]),('today',['*']),('today','a'),('later',['a'])]:
            with self.assertRaises(ValueError):
                Memory().decide(day,tags)

    def test_scoring(self):
        opts=['Ash','Oak','UNKNOWN']
        for raw,stop,want in [('Ash','eog',('Ash',True)), ('Not Ash','eog',(None,False)),
                              ('Ash or West','eog',(None,False)), ('OAK','eog',('Oak',False)),
                              ('Cash','eog',(None,False)), ('Ash or Oak','eog',(None,False)),
                              ('Oak','length',(None,False)), ('UNKNOWN','eog',('UNKNOWN',True))]:
            self.assertEqual(classify(raw,opts,stop),want)


if __name__=='__main__':
    unittest.main()
