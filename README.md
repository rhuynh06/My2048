# My2048

[Play My2048](https://rhuynh06.github.io/My2048/) on a 3×3, 4×4 or 5×5 board. Swipe or use the arrow keys or WASD. Try custom skins and undo up to ten moves.

Expectimax powers both AI hints and autoplay. Watch it play at 1×, 2× or 10× speed.

## Run locally

Start the React frontend from the repository root.

```bash
cd frontend
npm ci
npm run dev
```

For hints and autoplay, start the FastAPI service in a second terminal from the repository root.

```bash
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --reload --port 5050
```

## Experiments

The [notebook](python_version/main.ipynb) trained DQN, Double DQN, their prioritized replay variants, A2C and PPO for 1,000 episodes each. It tested all six alongside Greedy, Expectimax and Monte Carlo tree search (MCTS) on the same 100 held-out 4×4 game seeds.

**Expectimax led with 7,312 points per game** and reached 2048 once. MCTS averaged 5,151 points. A2C led the trained agents with 2,606 points and made the fastest decisions.

Inspired by [Gabriele Cirulli’s 2048](https://play2048.co/).
