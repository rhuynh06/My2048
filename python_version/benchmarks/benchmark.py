"""Compare agents on identical seeds, measuring decision time separately."""

from time import perf_counter

from python_version.helpers.evaluate import evaluate_agent


class TimedAgent:
    def __init__(self, agent):
        self.agent = agent
        self.seconds = 0.0

    def choose_action(self, board, legal_actions):
        start = perf_counter()
        action = self.agent.choose_action(board, legal_actions)
        self.seconds += perf_counter() - start
        return action


def benchmark(factories, seeds, size, directory):
    import pandas as pd

    directory.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, factory in factories.items():
        print(f"Evaluating {name}...", flush=True)
        for seed in seeds:
            start = perf_counter()
            agent = TimedAgent(factory(seed))
            result = evaluate_agent(lambda _: agent, [seed], size=size)
            rows.append(dict(agent=name, seed=seed, score=result.average_score,
                             max_tile=result.max_tile_ever, moves=result.average_moves,
                             win=result.wins_2048,
                             seconds=perf_counter() - start, decision_seconds=agent.seconds))
        results = pd.DataFrame(rows)
        results.to_csv(directory / "evaluation-games.csv", index=False)
    grouped = results.groupby("agent", sort=False)
    summary = grouped.agg(games=("seed", "size"), win_rate=("win", "mean"),
                          average_score=("score", "mean"), score_std=("score", "std"),
                          max_tile_ever=("max_tile", "max"),
                          average_max_tile=("max_tile", "mean"), average_moves=("moves", "mean"),
                          average_seconds=("seconds", "mean"))
    summary["ms_per_move"] = 1000 * grouped.decision_seconds.sum() / grouped.moves.sum()
    summary.to_csv(directory / "evaluation-summary.csv")
    return results, summary
