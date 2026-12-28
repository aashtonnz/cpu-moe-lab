"""Build a standalone, auditable comparison."""
import json
from pathlib import Path
import sys
from score91 import HERE,grade,summary
from bounds import diagnose


def create(folder,tokens):
    rows=grade(folder,tokens)
    data=dict(rows=rows,results=summary(rows),limits=diagnose(rows,tokens))
    return (HERE/'template.html').read_text().replace('__DATA__',
        json.dumps(data,separators=(',',':')).replace('<','\\u003c'))


if __name__=='__main__':
    Path(sys.argv[3]).write_text(create(Path(sys.argv[1]),Path(sys.argv[2])))
