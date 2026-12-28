"""Reuse the first fit procedure with a broader generator and more samples."""
from pathlib import Path
import argparse
import diverse
import train


def main(out):
    train.training = diverse.generate
    train.lexicon = diverse.vocab
    train.main(out, n=40000)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    main(p.parse_args().out)
