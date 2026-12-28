"""Simulate a request and print the extracted calendar records. No actions."""
import argparse
import json
from pathlib import Path
from local import Local, MODES


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('rules')
    ap.add_argument('question')
    ap.add_argument('--mode',choices=MODES,default='known')
    args=ap.parse_args()
    output=Local(args.folder).run(args.rules,args.question,args.mode)
    print(json.dumps(output,indent=2))
