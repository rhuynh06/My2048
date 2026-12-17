# My2048

[Play My2048](https://rhuynh06.github.io/My2048/) — 2048 with some additional features!

- **Custom skins** let you swap numbers for themed tiles.
- **Mods** include Bomb, Combo, Chain, Delete (1x), Frozen, Quantum, and Undo (10x).
- **AI assistance** gives you hints or plays for you at 1×, 2× or 10× speed.
- **Three board sizes** each track separate high scores for manual, AI-assisted and modded games.

## Run locally

With Node.js and npm installed, run these commands from the repository root.

```bash
cd frontend
npm ci
npm run dev
```

Open [localhost:5173/My2048/](http://localhost:5173/My2048/). The trained models are included.

## How the AI evolved

1. **Expectimax and DQN.** The first AI used Expectimax. I then added a deep Q-network (DQN) to try learning from gameplay.
2. **Nine agents.** I compared four DQN variants, A2C and PPO against Greedy, Expectimax and Monte Carlo tree search. Expectimax earned the highest average score on 4×4.
3. **Improved Expectimax.** I added positional scoring that rewards keeping large tiles in a corner and arranging tiles in descending order.
4. **N-tuple learning.** Inspired by [Szubert and Jaśkowski’s 2014 paper](https://www.cs.put.poznan.pl/wjaskowski/pub/papers/Szubert2014_2048.pdf) and [moporgic’s TDL2048](https://github.com/moporgic/TDL2048), the current AI learns the value of small tile patterns after each move.

I trained one n-tuple model per board size in C++, evaluated it in Python and quantized its weights from Float32 to Float16. A TypeScript worker runs the models in the browser, so the game can be deployed as a static site.

See [analysis.ipynb](logic/analysis.ipynb) for benchmarks, charts and agent comparisons.

Based on [Gabriele Cirulli’s 2048](https://play2048.co/).
