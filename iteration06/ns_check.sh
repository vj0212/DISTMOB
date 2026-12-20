#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
root="${NS3_ROOT:?Set NS3_ROOT to the ns3 directory containing include and lib64}"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
g++ -std=c++20 -O1 -I"$root/include" ns_check.cc -L"$root/lib64" -Wl,-rpath,"$root/lib64" \
    -lns3.44-point-to-point -lns3.44-network -lns3.44-core -o "$tmp/check"
"$tmp/check" > "$tmp/ns3.csv"
mkdir -p results
cp "$tmp/ns3.csv" results/ns3.csv
cat results/ns3.csv
