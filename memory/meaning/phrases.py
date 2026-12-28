"""Synthetic clause pairs. Training never reads a benchmark file."""
from pathlib import Path
import random
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'meetings'))
from samples import PATTERNS, BOOK, DROP

OPS=('set','cancel','when','free')
PLACEHOLDERS={'N':'orion','D':'tomorrow','T':'10:30'}
EXTRA={
 'set':[
 'V N for D at T','please V N for T D','V N at T D','V N on my calendar for D at T',
 'V N in my diary at T D','V N for D T','V N to T D','V N to D at T',
 'set up N at T D','pencil in N for D at T','block out T D for N','put N down for T D',
 'reserve T D for N','D at T i have N','D at T schedule N','have N start at T D',
 'move the start of N to D at T','change the time of N to T D','move N back to T D',
 'N kicks off at T D','N will begin D at T','N is down for D at T',
 'N has been scheduled for T D','N has moved to D at T','N has been rescheduled to T D',
 'my calendar shows N at T D','N was booked for T D','N begins D at T','N is on for T D'],
 'cancel':['cancel N','call N off','take N off my calendar','remove N from the diary',
 'N is called off','N has been called off','N was cancelled','clear N from my diary',
 'N has been canceled','get rid of N','N is no longer happening','i have cancelled N',
 'i have dropped N','i cancelled N','N will no longer take place','delete N from my schedule'],
 'when':['D when do we start N','what time do we have N D','when is N due to start D',
 'what is the scheduled time of N D','when is N set to begin D','what time does N kick off D',
 'tell me when N starts D','D at what time will N start','what time is N on my calendar D',
 'when have i got N D','please give me the starting time for N D','when is N happening D',
 'what time is N due D','can you tell me the start of N D','what time have we scheduled N for D'],
 'free':['is D at T open for a meeting','am i free for a meeting starting at T D',
 'is there room for a meeting at T D','can i fit in a meeting at T D','am i free D from T',
 'would i be free at T D','is my calendar clear at T D','D is my diary open at T',
 'is there an opening at T D','is T D open','is there a clash free slot at T D',
 'is the T slot D open','does T D work for a meeting','is the slot starting at T D free',
 'D would a meeting at T fit','can i start a meeting D at T','is my schedule clear D at T',
 'does my calendar have space at T D','would a meeting fit D at T','is D T available for a call',
 'can we meet at T D','is there a free half hour from T D','could i book a meeting at T D']
}
NEGATIVE={
 'set':['do not V N at T D','never V N D at T','avoid scheduling N D at T',
 'N is not at T D','N may be at T D','N might start at T D','N could start D at T',
 'N is tentatively set for T D','N ends at T D','N is over by T D',
 'N should finish at T D','N is due before T D','N will not start at T D',
 'keep N away from T D','i was considering N at T D','N at T D has been cancelled',
 'is N at T D','N was supposed to start at T D','skip N at T D','N is expected around T D'],
 'cancel':['do not C N','never C N','keep N','leave N alone','N is still on','move N',
 'retain N','N is not canceled','N has not been cancelled','please confirm N',
 'keep N on the calendar','cancel everything except N','i might cancel N','is N cancelled',
 'N is postponed','do i have N','i am thinking of cancelling N','N is back on',
 'do not take N off my calendar','leave N in my calendar','forget about cancelling N'],
 'when':['when does N end D','does N end D','is N D','what time does N finish D',
 'is N still booked D','when do we wrap up N D','should i cancel N D','move N D',
 'what time is the end of N D','when do i get out of N D','when was N originally scheduled D',
 'how long is N D','is N confirmed D','is there a meeting called N D','what is N about D'],
 'free':['am i busy at T D','am i not free at T D','is T D taken','is my calendar blocked D at T',
 'would a meeting clash at T D','do i have a conflict at T D','am i booked D at T',
 'is there a meeting at T D','do i have an appointment at T D','is the slot D at T occupied',
 'what is booked for D at T','am i free before T D','am i free after T D',
 'am i free for an hour at T D','can i finish a meeting at T D','is my diary full at T D',
 'is the time around T D free','can i fit a long call in at T D','is my time spoken for at T D']
}
PREFIX=['if approved','unless things change','if possible','subject to confirmation','perhaps',
        'there is a chance','maybe','assuming approval','provided everyone agrees','possibly',
        'depending on the weather','tentatively','if i agree','if the client agrees','only if necessary']
SUFFIX=['if approved','if needed','unless cancelled','unless i object','on condition that we agree',
        'pending confirmation','subject to approval','at the earliest','if there is room','unless it rains',
        'at the latest','or later','or earlier','if the room is free','with your permission',
        'if i confirm','assuming we get permission','in case of trouble','whenever possible']
FILLERS=['','please','could you','can you','kindly','please go ahead and','go ahead and',
         'for me please','now','actually','just','i would like you to']
SUBJECTS=['N','the N meeting','my N meeting','the meeting called N','N call','our N appointment','N']


def generate(n=850,seed=803):
    rng=random.Random(seed)
    choose=rng.choice
    def expand(p):
        p=p.replace('N',choose(SUBJECTS)).replace('V',choose(BOOK)).replace('C',choose(DROP))
        return ' '.join(PLACEHOLDERS.get(w,w) for w in p.split())
    for k in OPS:
        pos=set()
        neg=set()
        valid=PATTERNS['assign' if k=='set' else 'withdraw' if k=='cancel' else k]+EXTRA[k]
        for _ in range(20000):
            frame=choose(valid)
            start=choose(FILLERS) if k in ('set','cancel') else choose(['','please tell me','can you tell me','please','could you tell me','just checking'])
            end=choose(['','','please','for me','thanks','on my calendar'])
            text=expand(' '.join([start,frame,end]))
            if len(pos)<n:
                pos.add(text)
            if len(neg)<n:
                choice=rng.randrange(5)
                if choice<2:
                    bad=expand(' '.join([start,choose(NEGATIVE[k]),end]))
                elif choice==2:
                    bad=choose(PREFIX)+' '+text
                elif choice==3 or k in ('cancel','when'):
                    bad=text+' '+choose(SUFFIX)
                else:
                    bad=text.replace('10:30',choose(['about','around','before','after','roughly','no earlier than'])+' 10:30')
                neg.add(bad)
            if len(pos)>=n and len(neg)>=n:
                break
        if pos&neg or min(len(pos),len(neg))<n:
            raise ValueError((k,len(pos),len(neg)))
        yield k,sorted(pos),sorted(neg)
