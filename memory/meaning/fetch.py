"""Fetch the two pinned, public MiniLM assets for a repository-only rebuild."""
import argparse
import hashlib
from pathlib import Path
from urllib.request import urlopen
from classify import DIGEST, MODEL, REVISION


def fetch(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for name,digest in DIGEST.items():
        target=folder/name
        if target.exists():
            data=target.read_bytes()
        else:
            key='onnx/'+name if name.endswith('.onnx') else name
            with urlopen(f'https://huggingface.co/{MODEL}/resolve/{REVISION}/{key}',timeout=120) as f:
                data=f.read()
        if hashlib.sha256(data).hexdigest()!=digest:
            raise ValueError(f'Unexpected digest for {name}')
        if not target.exists():
            target.write_bytes(data)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    fetch(p.parse_args().folder/'encoder')
