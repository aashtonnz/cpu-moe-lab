#!/usr/bin/env bash
set -eu
# Arguments are the directory containing llama-bench b8180, GGUF folder and output.
export LD_LIBRARY_PATH="$1${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export OMP_NUM_THREADS=4
for stem in LFM2-700M LFM2.5-1.2B-Instruct
do
    "$1/llama-bench" -m "$2/$stem-Q4_0.gguf" -t 4 -ngl 0 -p 0 -n 128 -d 1024,4096 -r 3 -o json > "$3/$stem.json"
done
