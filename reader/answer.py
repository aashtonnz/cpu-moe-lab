"""Try the portable CPU extractor on a passage. No LLM or network connection required."""
import argparse
import json
from pathlib import Path

from extractor import answer,read_model
from questions import retrieve


def suggest(model,text,question):
    if not text.strip() or not question.strip():
        raise ValueError('Supply both a passage and a question')
    candidate,_=answer(model,text,question)
    evidence,_=retrieve(text,question)
    return {'candidate':candidate,'retrieved_text':evidence,
            'limitation':'Always suggests a span, even when the passage lacks the answer.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('extractor',type=Path)
    p.add_argument('--passage',required=True)
    p.add_argument('--question',required=True)
    args=p.parse_args()
    print(json.dumps(suggest(read_model(args.extractor),args.passage,args.question),indent=2,ensure_ascii=False))
