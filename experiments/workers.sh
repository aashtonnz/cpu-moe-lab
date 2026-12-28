#!/usr/bin/env bash
# Linux, GCC and GNU OpenMP. Build the pinned CPU libraries once per worker configuration.
set -eu
cd "$(dirname "$0")/.."
pool=${POOL_BUILD:-build-stage2/pool}
if [ "${1:-}" != "--link-only" ]; then
    cmake -S bench -B build-stage2 -DCMAKE_BUILD_TYPE=Release -DGGML_OPENMP=ON
    cmake --build build-stage2 --target cpu-moe --parallel 4
    cmake -S bench -B "$pool" -DCMAKE_BUILD_TYPE=Release -DGGML_OPENMP=OFF \
        -DFETCHCONTENT_SOURCE_DIR_LLAMA_CPP="$PWD/build-stage2/_deps/llama_cpp-src"
    cmake --build "$pool" --target ggml-cpu --parallel 4
fi
src=build-stage2/_deps/llama_cpp-src
libs=build-stage2/_deps/llama_cpp-build
for mode in openmp pool; do
    flags=()
    ggml="$libs/ggml/src"
    if [ "$mode" = pool ]; then
        flags=(-DREUSE_POOL)
        ggml="$pool/_deps/llama_cpp-build/ggml/src"
    fi
    g++ -O3 -DNDEBUG -std=c++17 -DGGML_USE_CPU "${flags[@]}" -I"$src/include" -I"$src/ggml/include" \
        experiments/workers.cpp -o "build-stage2/out/$mode" "$libs/src/libllama.a" \
        "$libs/ggml/src/libggml.a" "$ggml/libggml-cpu.a" "$ggml/libggml-base.a" -ldl -lm -lgomp -lpthread
done
ldd build-stage2/out/openmp | grep libgomp
if ldd build-stage2/out/pool | grep libgomp; then
    echo 'Unexpected OpenMP dependency in pool build' >&2
    exit 1
fi
