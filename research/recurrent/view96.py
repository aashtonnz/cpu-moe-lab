import json
import sys
from pathlib import Path
from launch96 import ARCHIVE,CASES,ROOT

data=json.loads(Path(sys.argv[1]).read_text())
data.update(cases=CASES,notes=ARCHIVE)
safe=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
Path(sys.argv[2]).write_text((ROOT/'template.html').read_text().replace('__DATA__',safe))
