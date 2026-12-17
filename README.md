# My2048

[Play My2048](https://rhuynh06.github.io/My2048/) on a 3×3, 4×4 or 5×5 board. Swipe or use the arrow keys or WASD. Try custom skins and undo up to ten moves.

Hints and autoplay run locally in a TypeScript Web Worker. The 4×4 board uses an 8 MiB Float16 n-tuple model. The other sizes use improved Expectimax, which also handles a missing model. Choose autoplay at 1×, 2× or 10×.

Settings includes Bomb, Combo, Chain, Delete, Frozen and Quantum. Changing mods restarts the game. Any active mod disables hints and autoplay.

## Run locally

Start the React frontend from the repository root.

```bash
cd frontend
npm ci
npm run dev
```

Open [localhost:5173/My2048/](http://localhost:5173/My2048/). To preview the static site, run `npm run build` and `npm run preview` from `frontend/`. Vite writes the production build to `docs/`.

## Original benchmarks

Run the experiments from the repository root. A quick comparison loads existing reinforcement learning weights or trains missing models for 100 episodes each.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r logic/requirements.txt
python -m logic.search.evaluate --agent all --include-rl --games 5
```

For the full experiment, install JupyterLab and select **Run All** in the notebook.

```bash
python -m pip install jupyterlab matplotlib
python -m jupyterlab logic/main.ipynb
```

The [notebook](logic/main.ipynb) trained DQN, Double DQN, their prioritized replay variants, A2C and PPO for 1,000 episodes each. It tested all six alongside Greedy, Expectimax and Monte Carlo tree search (MCTS) on the same 100 held-out 4×4 game seeds.

**Expectimax led with 7,312 points per game** and reached 2048 once. MCTS averaged 5,151 points. A2C led the trained agents with 2,606 points and made the fastest decisions.

## Improved Expectimax

Compare positional search with the original depth-one evaluator on 100 shared 4×4 seeds.

```bash
python -m logic.benchmarks.compare baseline improved
```

## N-tuple training and evaluation

The browser model is included. To reproduce the Python benchmark, train the Float32 weights with C++17 on a little-endian machine. Skip training if you already have `logic/outputs/ntuple.bin`.

```bash
mkdir -p logic/outputs
c++ -std=c++17 -O3 logic/ntuple/trainer.cpp -o logic/outputs/trainer
logic/outputs/trainer 100000 1 logic/outputs/ntuple.bin
python -m logic.benchmarks.compare ntuple
```

Run `python -m logic.benchmarks.compare baseline improved ntuple` for a side-by-side comparison. Add `--games 5` for a quick check.

### Quantize the browser model

After training, run the following from the repository root to replace the browser weights and rebuild the static site.

```bash
python -m logic.ntuple.quantize logic/outputs/ntuple.bin
npm --prefix frontend run build
```

Quantization reduces the weights from 16 MiB to 8 MiB. On 280,148 reference boards, TypeScript Float32 matched every Python move and Float16 matched 99.66%. In separate games on the same 100 seeds, Float16 won 94 games and Float32 won 95.

The `research/quantization-replay` branch preserves the benchmark scripts, model hashes and methodology. Read the report with `git show research/quantization-replay:investigation/README.md`.

### Check the static UI

Start the built site with `npm --prefix frontend run preview -- --port 4188 --strictPort`. In another terminal, run `node frontend/tests/browser.cjs` with Chrome installed and Playwright available to Node. The check blocks external requests and exercises hints, autoplay, pause, undo, restart, board sizes, mods and fallback when the model fails to load.

## Credits

N-tuple learning inspired by [Szubert & Jaśkowski (2014)](https://www.cs.put.poznan.pl/wjaskowski/pub/papers/Szubert2014_2048.pdf) and [TDL2048](https://github.com/moporgic/TDL2048).

Inspired by [Gabriele Cirulli’s 2048](https://play2048.co/).
