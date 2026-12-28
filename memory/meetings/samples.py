"""Scheduling supervision only. Single clauses, never calendar decisions."""
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'neural'))
from corpus import OPS

# Each field is sampled independently. Clock tokens are copied before classification.
CLOCK = 'Zzclock'
TITLES = 'Budget Focus Audit Review Atlas Payroll Orion Design Hiring Retro Planning Lunch Onboarding Sprint Forecast Alpha Briefing Delta Sync Launch'.split()
BOOK = 'book schedule arrange put set move shift reschedule hold plan add make place reserve change rebook'.split()
DROP = 'cancel remove delete drop scrap clear unschedule withdraw'.split()
NOUN = ['', '', '', 'the', 'my', 'our']
SUFFIX = ['', '', '', 'meeting', 'call', 'session', 'appointment']
PATTERNS = {
    'assign': ['V N at T D','V N D at T','V N for D at T','V N for T D','V N to T D',
               'V N to D at T','V N for D T','V N for T on D','D V N at T',
               'D at T V N','D T V N','N is at T D','N is D at T','N is set for T D',
               'N is scheduled for D at T','N starts at T D','N starts D at T',
               'N begins at T D','N D at T','N at T D','D N starts at T',
               'D N is at T','N is now at T D','N has moved to D at T',
               'N has been moved to T D','move N to T D instead','i have N at T D',
               'i have N D at T','N is booked for D at T','N D T','T D N'],
    'withdraw':['C N','C N','C N','C N from my calendar','C N from the schedule',
                'N is cancelled','N is canceled','N has been cancelled','N is off','call off N'],
    'when':['when is N D','when does N start D','when does N begin D','when is N scheduled D',
            'when is N set for D','when do i have N D','what time is N D',
            'what time does N start D','what time is N scheduled for D','what time is N at D',
            'D when is N','D what time does N start','at what time is N D',
            'what is the start time for N D','give me the start time of N D',
            'what time do i have N D','when will N start D','what time is N on D'],
    'free':['am i free D at T','am i free at T D','am i available at T D','am i available D at T',
            'is T D free','is T D available','is D at T free','is D T free',
            'is my calendar free at T D','D am i free at T','is the slot at T D free',
            'is there a free slot at T D','is the slot D at T available','is D T open',
            'can i book T D','can i fit a meeting at T D','can i schedule a meeting D at T',
            'is my schedule open D at T','is T free D','do i have time at T D',
            'am i free for half an hour at T D','is the half hour starting at T D free'],
    'reject':['do not C N','never V N at T D','V N around T D','V it at T D','C that one',
              'if confirmed V N at T D','V N at T D if approved','V N at T or later D',
              'V N before T D','V N at T','C N unless approved','am i busy at T D',
              'V N at T D for an hour','when is N','is it free D','V N D','maybe C N']
}
FILL = 'please kindly can you could would you tell me just now instead actually also then i need to'.split()
FUNCTION = set(BOOK+DROP+NOUN+SUFFIX+FILL)
FUNCTION.update(w for patterns in PATTERNS.values() for p in patterns for w in p.split() if w.islower())
FUNCTION.update('today tomorrow'.split())
FUNCTION.discard('')


def examples(seed,n):
    r=random.Random(seed)
    for _ in range(n):
        kind=r.choice(['assign']*5+['withdraw']*2+['when']*3+['free']*3+['reject']*2)
        pattern=r.choice(PATTERNS[kind])
        pattern=pattern.replace('N',' '.join([r.choice(NOUN),'A',r.choice(SUFFIX)]))
        pattern=pattern.replace('V',r.choice(BOOK)).replace('C',r.choice(DROP))
        prefix=r.choice(['','','','','','please','could you','can you','actually','now']) if kind in ('assign','withdraw') else r.choice(['','','','','','please tell me'])
        name=r.choice(TITLES)
        values={'A':name if r.random()<.72 else name.lower(),'D':r.choice(['today','tomorrow']),'T':CLOCK}
        fields=(prefix+' '+pattern).split()
        words=[values.get(w,w) for w in fields]
        if r.random()<.9:
            words[0]=words[0].capitalize()
        tags=[{'A':1,'T':2,'D':3}.get(w,0) for w in fields]
        op='query' if kind in ('when','free') else kind
        yield words, ([-100]*len(tags) if op=='reject' else tags), OPS.index(op)
