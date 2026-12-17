#!/bin/bash
set -eu
cd "$(dirname "$0")/../frontend"
out=../investigation/outputs/site
npm run build -- --outDir "$out"
cp ../investigation/outputs/{cases.json,games.json,ntuple.bin,rng.bin} "$out/"
node_modules/.bin/esbuild ../investigation/investigation.ts --bundle --format=esm \
  --define:import.meta.env.BASE_URL='"/My2048/"' --outfile="$out/probe.js"
worker=$(basename "$out"/assets/worker-*.js)
sed "s|../ai/worker.ts|assets/$worker|" "$out/probe.js" > "$out/bench.js"
echo '<script type="module" src="bench.js"></script>' > "$out/probe.html"
npm run preview -- --outDir "$out" --port 4188 --strictPort
