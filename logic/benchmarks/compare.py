"""Run one or more policies on the same held-out boards."""
import argparse
from pathlib import Path

from logic.benchmarks.benchmark import benchmark
from logic.search import ExpectimaxAgent
from logic.search.heuristics import PositionalWeights


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agents", nargs="+", choices=("baseline", "improved", "ntuple"))
    parser.add_argument("--size", type=int, choices=(3, 4, 5), default=4)
    parser.add_argument("--weights", type=Path)
    parser.add_argument("--games", type=int, default=100)
    parser.add_argument("--seed", type=int, default=10000)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    suffix = "" if args.size == 4 else f"-{args.size}"
    args.weights = args.weights or Path(f"logic/outputs/ntuple{suffix}.bin")
    args.out = args.out or Path(f"logic/outputs/comparison{suffix}")
    if args.games < 1:
        parser.error("--games must be positive")
    factories = {
        "baseline": lambda seed: ExpectimaxAgent(seed=seed),
        "improved": lambda seed: ExpectimaxAgent(seed=seed, positional=PositionalWeights()),
    }
    if "ntuple" in args.agents:
        from logic.ntuple.agent import NTupleAgent
        try:
            model = NTupleAgent(args.weights)
            if model.size != args.size:
                parser.error("Weights do not match board size")
        except (OSError, ValueError) as error:
            parser.error(f"Cannot load {args.weights}. {error}")
        factories["ntuple"] = lambda seed: model
    _, summary = benchmark({key: factories[key] for key in args.agents},
                           range(args.seed, args.seed + args.games), args.size, args.out)
    print(summary.to_string())


if __name__ == "__main__":
    main()
