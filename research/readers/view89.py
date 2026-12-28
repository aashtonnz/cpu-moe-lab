"""Single-file local viewer. Public source text remains in the upstream downloads."""
import json
from pathlib import Path
import sys
from score89 import ARMS,HERE,load,summary
from audit89 import audit

TITLES=[
    'Motion and friction','Government in Iran','Funding a trust','Harvard staff',
    'Florida cities','A historical dispute','The airport','Amazon roads',
    'Departure port','One-day change','Temporary cover','Draft or signed copy',
    'Application status','Delivered crates','Desk assignment','Quote or payment',
    'Weekly run','Two car prices','Lemon harvest','Feeding fish',
    'Coin collection','Rose bushes','Dividing money','Marbles left',
    'Mean or median','Mode or mean','Median or mode','Mean or mode',
    'A minute later','A minute earlier','Lake rescheduled','Moss rescheduled',
    'Subtract three','Compare to ten','Type or value','Halve the inputs']
# Summaries identify the intervention without reproducing the public question bank.
NOTES=[
    ('Constant velocity with friction','Fluctuating velocity'),
    ('Control of Iran','Control of Afghanistan'),
    ('Trust establishment year','Trust receiving money from the IPCC'),
    ('Number of teaching staff','Newspaper founding date'),
    ('Largest population','Smallest population'),
    ('Author in 2002','Originator of the theory'),
    ('Year formed','Year it fell out of use'),
    ('Farmers whose needs were cited','Farmers who opposed road projects'),
    ('12 miles per day','16 miles per day'),
    ('40% discount','25% discount'),('6 lemons a year per tree','9 lemons a year per tree'),
    ('3 fish','5 fish'),('110 coins','140 coins'),('25 roses per bush','30 roses per bush'),
    ('$10 spent','$15 spent'),('30 marbles initially','40 marbles initially')]


def render(src,folder):
    rows=load(src,folder)
    data=summary(rows)
    data["timing"]=audit(src,folder,data)
    pairs=[]
    for j,title in enumerate(TITLES):
        items=[]
        for i,r in enumerate(rows[j*2:j*2+2]):
            text=r['text']
            if r['group'] in ('passage','math'):
                text='Source summary · '+NOTES[j if j<8 else j-8][i]
            def compact(m):
                return dict(response=m['text'],ok=m['ok'],stop=m['stop'],ms=round(m['ms'],3))
            items.append(dict(text=text,key=' / '.join(r['answers']),
                answers=[compact(r['methods'][a]) for a in ARMS],
                shadow=[compact(r['shadow'][a]) for a in ARMS] if r['shadow'] else []))
        pairs.append(dict(title=title,group=rows[j*2]['group'],items=items))
    data['examples']=pairs
    data['arms']=ARMS
    return (HERE/'template.html').read_text().replace('__DATA__',json.dumps(data,separators=(',',':')).replace('<','\\u003c'))


if __name__=='__main__':
    Path(sys.argv[3]).write_text(render(Path(sys.argv[1]),Path(sys.argv[2])))
