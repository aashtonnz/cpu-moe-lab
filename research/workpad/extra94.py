"""Exploratory rerun after seeing echoed lists in several early answers."""
from pathlib import Path
import sys
import random
import json
import launch94
import jobs94

PLAIN=('Answer the question in two short sentences. Show your calculation or identify what is missing. '
       'Use the question as the source of truth and check any work note before relying on it.')


def extra_jobs():
    rows=[r for r in jobs94.jobs() if r[2] in 'SAG']
    warm=rows.pop(0)
    assert warm[1]<0 and len(rows)==72
    random.Random(9407).shuffle(rows)
    yield warm
    yield from rows


def extra_prepare(m,q,note):
    note,raw=jobs94.prepare(m,q,note)
    return note,raw.replace(jobs94.PROMPT.encode(),PLAIN.encode(),1)


if __name__=='__main__':
    launch94.prepare=extra_prepare
    launch94.jobs=extra_jobs
    models,d=map(Path,sys.argv[1:])
    launch94.launch(models,d/'plain')
    (d/'plain'/'extra.sha256').write_text(jobs94.sha(jobs94.HERE/'extra.lock')+'\n')
