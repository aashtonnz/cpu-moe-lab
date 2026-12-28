#!/usr/bin/env bash
set -eu
build="${1:-build-stage2}"
mkdir -p "$build/out"
# Keep the original run source and build a separate corrected observer.
sed 's/((j-1)\&(j-2))==0/((j+1)\&j)==0/' research/channels/channels.cpp > "$build/out/pairs108.cpp"
grep -F '((j+1)&j)==0' "$build/out/pairs108.cpp"
sed 's@research/channels/channels.cpp@-Iresearch/channels "$build/out/pairs108.cpp"@;s@out/channels@out/pairs108@' research/channels/build.sh > "$build/out/make-pairs.sh"
bash "$build/out/make-pairs.sh" "$build"
