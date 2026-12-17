# Static inference experiment

The replay uses the trained Python model from the main README. Use a little-endian machine and Chrome. Install frontend dependencies with npm ci if needed. The browser check uses Playwright with the installed Chrome channel.

Run from the repository root after training. The quantization command replaces the browser model. Skip it to test the checked-in weights.

```bash
MAIN="$PWD"
mkdir -p investigation/outputs
cp "$MAIN/logic/outputs/ntuple.bin" investigation/outputs/
"$MAIN/.venv/bin/python" investigation/quantize.py investigation/outputs/ntuple.bin
PYTHONPATH="$MAIN" "$MAIN/.venv/bin/python" investigation/fixtures.py
bash investigation/prepare.sh
```

In a second terminal, make Playwright available on NODE_PATH and run these commands from the repository root.

```bash
node investigation/check.cjs bench
node investigation/check.cjs ui
```

The probe replays Python's random bits so different policies can consume different numbers of draws. It compares float32 actions, scores and final maximum tiles against the Python agent. The app downloads only the versioned Float16 model. The worker stores the raw half bits and uses a 256 KiB decoding table with Float32 accumulation. The comparison loads the original weights separately for reference. Only the test site includes fixtures. Keep it out of deployment.
