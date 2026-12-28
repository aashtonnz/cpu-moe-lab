"""Separately score the action-evidence check on the replication inputs."""
from replicate import *
from source_check import source_checked


class Supported(Checked):
    def predict(self,*args):
        return source_checked(self.reader,*args)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('cases',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    data=json.loads(args.cases.read_text())
    validate_data(data)
    net=Supported(args.folder)
    summary={}
    args.out.mkdir(parents=True,exist_ok=False)
    for method in ['separate','agreement','words']:
        rows,summary[method]=run(net,data,method)
        (args.out/(method+'.json')).write_text(json.dumps(rows)+'\n')
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)
