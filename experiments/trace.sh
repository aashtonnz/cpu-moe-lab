#!/usr/bin/env bash
# Linux with GNU ld, GCC, OpenMP and the pinned static Stage 2 libraries.
set -eu
cd "$(dirname "$0")/.."
src=build-stage2/_deps/llama_cpp-src
libs=build-stage2/_deps/llama_cpp-build
g++ -O3 -DNDEBUG -std=c++17 -DGGML_USE_CPU -fopenmp \
    -I"$src/include" -I"$src/ggml/include" -I"$src/ggml/src" -I"$src/ggml/src/ggml-cpu" \
    experiments/trace.cpp bench/main.cpp -o build-stage2/out/cpu-trace \
    -Wl,--wrap=llama_decode,--wrap=ggml_cpu_extra_compute_forward \
    -Wl,--wrap=ggml_vec_dot_iq3_xxs_q8_K,--wrap=ggml_vec_dot_iq3_s_q8_K \
    "$libs/src/libllama.a" "$libs/ggml/src/libggml.a" "$libs/ggml/src/libggml-cpu.a" \
    "$libs/ggml/src/libggml-base.a" -ldl -lm -lpthread
