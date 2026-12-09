"""PolicyDesk v6's release gate: the checks of every chapter, run together against Nilgiri's
infrastructure. Ships only when all pass.

    python3 labs/ch18/release.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ch02.images import FINAL, FINAL_SPEC, admit, digest, findings, lint, sign  # noqa: E402
from ch03.kube import MANIFEST, check as deployment_rules  # noqa: E402
from ch04.iac import DESIRED, drift, policy  # noqa: E402
from ch05.gitops import plaintext_secrets  # noqa: E402
from ch06.pipeline import BASE, PROMPT_2_4, gate  # noqa: E402
from ch07.streaming import fixed_hops, survives  # noqa: E402
from ch08.zerotrust import ALLOW, ATTEMPTS, FLOWS, egress, evaluate  # noqa: E402
from ch09.postgres import failover  # noqa: E402
from ch10.pipelines import consume, week  # noqa: E402
from ch12.recovery import drill  # noqa: E402
from ch13.engine import knee  # noqa: E402
from ch15.gpuplatform import day  # noqa: E402
from ch16.sovereign import import_check, manifest  # noqa: E402

NILGIRI_FILES = {"nilgiri/db.yaml": "password: ENC[AES256_GCM,data:9fQ2...]",
                 "nilgiri/gateway.yaml": "api_key: ref:secret-store/gateway"}


def checks(replication: str = "sync", observed: dict | None = None) -> list[tuple[str, bool]]:
    observed = observed or {k: dict(v) for k, v in DESIRED.items()}
    bundle = {"model-server.img": b"image", "engine.img": b"engine"}
    peak_concurrent = 53
    best_knee = max(r["concurrency"] for r in knee() if r["ok"])
    return [
        ("images: lint, advisories, signed digest", not lint(FINAL_SPEC) and not findings(FINAL)
         and admit(FINAL, sign(digest(FINAL))) == "admitted"),
        ("deployment rules", deployment_rules(json.loads(MANIFEST.read_text())) == []),
        ("infrastructure policy, no drift", policy("nilgiri", DESIRED) == [] and drift(DESIRED, observed) == []),
        ("no plaintext secrets", plaintext_secrets(NILGIRI_FILES) == []),
        ("prompt gate per language", gate(BASE, PROMPT_2_4) == []),
        ("ten-minute stream survives", survives(fixed_hops(), 600, 45, 15) == []),
        ("default deny and agent allowlist", len(evaluate(FLOWS, ALLOW, True)["denied"]) == 3
         and egress(ATTEMPTS, "allowlist")["reached"] == ["fee-api.nilgiri.internal", "circulars.nilgiri.internal"]),
        ("failover loses no writes", failover(replication)["lost"] == 0),
        ("index matches source after redelivery", consume(week(), True)["matches source"]),
        ("site recovery inside four hours", (lambda r: r["finished"] and r["minutes"] <= 240)(drill(True))),
        ("two GPUs carry the peak at the knee", 2 * best_knee >= peak_concurrent),
        ("serving never short", day(True)["serving gpu-hours short"] == 0),
        ("bundle accepted at the gap", import_check(bundle, manifest(bundle), {}, set()) == []),
    ]


def decision(results: list[tuple[str, bool]]) -> str:
    failed = [n for n, ok in results if not ok]
    return "ship" if not failed else "do not ship: " + "; ".join(failed)


if __name__ == "__main__":
    r = checks()
    for name, ok in r:
        print(f"{'pass' if ok else 'FAIL'}  {name}")
    print("PolicyDesk v6:", decision(r))
    print("with asynchronous replication:", decision(checks("async")))
    hand = {k: dict(v) for k, v in DESIRED.items()}
    hand["cluster.main"]["gpu_taint"] = False
    print("with a hand change in the cluster:", decision(checks(observed=hand)))
