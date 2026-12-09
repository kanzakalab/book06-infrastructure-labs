"""Chapter 3, exercise 1: user-facing deployments must come with a disruption budget.

    python3 labs/solutions/s03_budget_rule.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

def budget_rule(deployments: list[dict], budgets: list[dict]) -> list[str]:
    covered = {b["selector"] for b in budgets if b.get("min_available", 0) >= 1}
    return [f"{d['name']}: user-facing with no disruption budget" for d in deployments
            if d.get("user_facing") and d["selector"] not in covered]


DEPLOYMENTS = [{"name": "model-server", "selector": "app=model-server", "user_facing": True},
               {"name": "api", "selector": "app=api", "user_facing": True},
               {"name": "report-job", "selector": "app=report", "user_facing": False}]

if __name__ == "__main__":
    print(budget_rule(DEPLOYMENTS, [{"selector": "app=model-server", "min_available": 1}]))
    print(budget_rule(DEPLOYMENTS, [{"selector": "app=model-server", "min_available": 1},
                                    {"selector": "app=api", "min_available": 1}]))
