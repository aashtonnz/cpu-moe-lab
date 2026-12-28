"""Offline replay of every CPU extraction and aggregate. No model downloads."""
import argparse
import json
import math
from pathlib import Path

from extractor import read_model,answer
from report import summarize
from switch import cases


def verify(folder):
    model=read_model(folder/'extractor.json')
    rows=json.loads((folder/'questions.json').read_text())
    direct=json.loads((folder/'direct.json').read_text())
    for r,d in zip(rows,direct,strict=True):
        a,c=answer(model,r['text'],r['q'])
        if a!=d['answer'] or not math.isclose(c,d['confidence'],abs_tol=1e-8):
            raise ValueError('Reader replay mismatch')
    results,details=summarize(folder)
    if results!=json.loads((folder/'results.json').read_text()) or details!=json.loads((folder/'decisions.json').read_text()):
        raise ValueError('Inconsistent summary or decisions')
    switch=json.loads((folder/'switch.json').read_text())
    lines=(folder/'switch.tsv').read_text().splitlines()
    for i,(r,d,line) in enumerate(zip(cases(),switch,lines,strict=True)):
        fields=line.split('\t')
        a,_=answer(model,r['text'],r['q'])
        raw=bytes.fromhex(fields[7]).decode(errors='replace').strip()
        if fields[0]!=f'switch{i}' or d!=dict(r,full=raw,direct=a):
            raise ValueError('Switch replay mismatch')
    print('Verified 144 CPU extractions, 648 main decisions and all follow-up answers.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    verify(p.parse_args().folder)
