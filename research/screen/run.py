"""Run the fixed diagnostic on local verified GGUF files, one at a time."""
import argparse
import hashlib
import json
import os
import platform
import subprocess
from pathlib import Path

from prompts import subset, write

HERE = Path(__file__).resolve().parent
MODELS = json.loads((HERE / 'models.json').read_text())


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1048576), b''):
            h.update(chunk)
    return h.hexdigest()


def run(key, models, output, binary, cases):
    entry = MODELS[key]
    model = models / entry['filename']
    if model.stat().st_size != entry['bytes'] or digest(model) != entry['sha256']:
        raise ValueError(f'File mismatch for {key}')
    output.mkdir(parents=True, exist_ok=True)
    prefix = output / key
    inputs = prefix.with_suffix('.in')
    # Keep dots in any directory names. The model keys themselves contain no dots.
    results = prefix.with_suffix('.tsv')
    if results.exists():
        raise FileExistsError(results)
    with inputs.open('xb') as f:
        write(cases, entry['template'], f)
    meta = dict(model=entry, platform=platform.platform(), binary=digest(binary),
                input_sha256=digest(inputs), threads=4, n_ctx=2048, n_batch=256,
                source=subprocess.check_output(['git','rev-parse','HEAD'], text=True).strip())
    prefix.with_suffix('.json').write_text(json.dumps(meta, indent=2)+'\n')
    with prefix.with_suffix('.log').open('xb') as f:
        subprocess.run([binary, model, inputs, results], stderr=f,
                       env=dict(os.environ, OMP_NUM_THREADS='4'), check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('models', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('keys', choices=list(MODELS), nargs='+')
    parser.add_argument('--binary', type=Path, default=Path('build-stage2/out/screen'))
    args = parser.parse_args()
    for key in args.keys:
        run(key, args.models, args.output, args.binary, subset())
