#!/usr/bin/env bash
# From the repository root. Four one-thread CPU jobs run at a time.
set -eu
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
folder="${1:?Specify an output directory}"
mkdir -p "$folder"
PYTHONPATH=multirate python -c 'import sys,train; train.dataset(train.Path(sys.argv[1])/"corpus.txt")' "$folder"
for seed in 17 41; do
    pids=()
    for variant in stride0 stride1 stride8 wide; do
        python multirate/train.py "$folder" "$seed" "$variant" >"$folder/$seed-$variant.log" &
        pids+=("$!")
    done
    for pid in "${pids[@]}"; do wait "$pid"; done
done
