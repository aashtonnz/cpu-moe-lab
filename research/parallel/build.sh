#!/usr/bin/env bash
set -eu
build="${1:-build-stage2}"
if [ ! -f "$build/_deps/llama_cpp-build/src/libllama.a" ]; then
    cmake -S bench -B "$build" -DCMAKE_BUILD_TYPE=Release
    cmake --build "$build" --target llama -j 4
fi
src="$build/_deps/llama_cpp-src"
lib="$build/_deps/llama_cpp-build"
mkdir -p "$build/out"
g++ -O3 -std=c++17 -DGGML_USE_CPU -I"$src/include" -I"$src/ggml/include" research/parallel/"${2:-collect}".cpp \
    "$lib/src/libllama.a" "$lib/ggml/src/libggml.a" -ldl "$lib/ggml/src/libggml-cpu.a" \
    "$lib/ggml/src/libggml-base.a" -lm -fopenmp -lpthread -o "$build/out/parallel-"${2:-collect}""
