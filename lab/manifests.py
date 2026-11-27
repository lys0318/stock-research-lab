"""Experiment manifests: one seeded random parameter search, cut into nested sizes (100 ⊂ 1,000 ⊂ 10,000 ⊂ 50,000) so every size has the same job mix."""
import argparse
import json
import random
from .data import datasets, root
from .strategies import STRATEGIES, resolve

PERIODS = [("2021-01-01", "2025-12-31"), ("2023-01-01", "2025-12-31"), ("2024-01-01", "2025-12-31"), ("2025-01-01", "2025-12-31")]
# Chart rules only: "model" trains a classifier per job (a different cost profile), "hold" has nothing to search.
RULES = [k for k, s in STRATEGIES.items() if s["rule"]]

def pool(n, seed=42):
    from .api import RunConfig
    latest = {}
    for d in datasets():
        if not d["synthetic"] and (d["symbol"] not in latest or d["end"] > latest[d["symbol"]]["end"]): latest[d["symbol"]] = d
    stocks = [latest[s]["id"] for s in sorted(latest)]
    rng, configs = random.Random(seed), []
    while len(configs) < n:
        stock, (start, end), strategy = rng.choice(stocks), rng.choice(PERIODS), rng.choice(RULES)
        params = {k: round(rng.uniform(p["min"], p["max"]) / p["step"]) * p["step"] for k, p in STRATEGIES[strategy]["params"].items()}
        try: resolve(strategy, params)
        except ValueError: continue  # e.g. short ≥ long
        configs.append(RunConfig.model_validate(dict(dataset_id=stock, start=start, end=end, strategy=strategy, params=params)).model_dump(mode="json"))
    return configs

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--sizes", type=int, nargs="+", default=[100, 1000, 10000, 50000])
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args()
    configs = pool(max(a.sizes), a.seed)
    folder = root()/"manifests"; folder.mkdir(exist_ok=True)
    for size in a.sizes:
        path = folder/f"manifest-{size}.json"
        path.write_text(json.dumps(configs[:size]), encoding="utf-8")
        print(path)

if __name__ == "__main__": main()
