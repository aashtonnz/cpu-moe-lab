"""Simulate one sentence against one existing event. No persistence or API calls."""
import argparse
import json
from pathlib import Path
from post_review import Simulator


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('title')
    ap.add_argument('day',choices=['today','tomorrow'])
    ap.add_argument('time')
    ap.add_argument('sentence')
    ap.add_argument('--method',choices=['words','separate','agreement'],default='separate')
    a=ap.parse_args()
    reader=Simulator(a.folder)
    print(json.dumps(reader.predict(a.sentence,a.title,[a.day,a.time],a.method),indent=2))
