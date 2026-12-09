"""GitOps in miniature: an agent in the cluster pulls declarations from a repository and reconciles,
reverts hand changes, applies in waves, promotes releases by pull request, keeps secrets out of plain
text, respects change windows, and rolls back by reverting a commit.

    python3 labs/ch05/gitops.py
"""

from __future__ import annotations

import re


class Agent:
    """Reconciles live state toward the repository every `interval` minutes."""

    def __init__(self, repo: dict, interval: int = 3):
        self.repo, self.live, self.interval, self.log = repo, {}, interval, []

    def sync(self, minute: int) -> None:
        for name, spec in self.repo.items():
            if self.live.get(name) != spec:
                self.log.append((minute, name, "applied" if name not in self.live else "reverted"))
                self.live[name] = dict(spec)
        for name in [n for n in self.live if n not in self.repo]:
            self.log.append((minute, name, "pruned"))
            del self.live[name]


def hand_change(minutes: int = 12) -> dict:
    """Someone edits the cluster by hand at minute 4. How long does the change survive?"""
    agent = Agent({"model-server": {"replicas": 3, "image": "sha256:1ab8"}})
    edited_at, reverted_at = 4, None
    for m in range(minutes):
        if m == edited_at:
            agent.live["model-server"]["replicas"] = 1
        if m % agent.interval == 0:
            before = agent.live.get("model-server", {}).get("replicas")
            agent.sync(m)
            if before == 1 and reverted_at is None:
                reverted_at = m
    return {"edited at": edited_at, "reverted at": reverted_at, "survived minutes": reverted_at - edited_at}


WAVES = {  # resource: wave; lower waves must be healthy before higher ones apply
    "crds": 0, "namespaces": 0, "secrets operator": 1, "external secrets": 2, "database": 2,
    "model server": 3, "answering service": 4, "ingress routes": 5,
}
NEEDS = {"external secrets": ["secrets operator"], "database": ["namespaces"], "model server": ["external secrets"],
         "answering service": ["model server", "database"], "ingress routes": ["answering service"],
         "secrets operator": ["crds"]}


def apply_order(use_waves: bool) -> list[str]:
    """Return the resources that fail because something they need was not ready yet."""
    order = sorted(WAVES, key=lambda r: (WAVES[r], r)) if use_waves else sorted(WAVES)
    ready, failed = set(), []
    for r in order:
        if all(n in ready for n in NEEDS.get(r, [])):
            ready.add(r)
        else:
            failed.append(r)
    return failed


HISTORY = {"dev": ["5.1.0", "5.1.1", "5.2.0"], "staging": ["5.1.0", "5.1.1"], "prod": ["5.1.0"]}
HEALTHY_HOURS = {("staging", "5.1.1"): 52, ("staging", "5.1.0"): 300}


def promote(version: str, to: str) -> str:
    """A pull request that moves an environment's pin. Production accepts only a version that ran
    healthy in staging for at least 48 hours; staging only one that is in dev."""
    before = {"staging": "dev", "prod": "staging"}[to]
    if version not in HISTORY[before]:
        return f"refused: {version} never ran in {before}"
    if to == "prod" and HEALTHY_HOURS.get(("staging", version), 0) < 48:
        return "refused: not healthy in staging for 48 hours"
    return "accepted"


SECRET = re.compile(r"(password|token|api[_-]?key|secret)\s*[:=]\s*(?!ENC\[)(?!ref:)\S+", re.I)


def plaintext_secrets(files: dict[str, str]) -> list[str]:
    return sorted(name for name, text in files.items() if SECRET.search(text))


REPO_FILES = {
    "nilgiri/db.yaml": "password: ENC[AES256_GCM,data:9fQ2...]",
    "nilgiri/model.yaml": "image: sha256:1ab8\nreplicas: 3",
    "nilgiri/gateway.yaml": "api_key: ref:secret-store/gateway",
    "dev/debug.yaml": "token: abc123devonly",
}


def in_window(day: str, hour: int, emergency: bool = False, audit_week: bool = False) -> bool:
    """Nilgiri's change window: weekday evenings after branches close and weekends; never in audit
    week except emergencies approved by two people."""
    if audit_week:
        return emergency
    if emergency:
        return True
    return day in ("Fri", "Sat") or hour >= 20 or hour < 7


def rollback_minutes(method: str, interval: int = 3, rollout: int = 20) -> int:
    """Time from deciding to roll back to the old version serving everywhere."""
    if method == "git revert":
        return 2 + interval + rollout                 # review a one-line revert, wait for sync, roll out
    return 25 + rollout                               # find the old image, edit by hand, then reconcile fights it


if __name__ == "__main__":
    print("hand change:", hand_change())
    print("failures without waves:", apply_order(False))
    print("failures with waves:", apply_order(True))
    for v, env in (("5.2.0", "prod"), ("5.1.1", "prod"), ("5.2.0", "staging"), ("5.3.0", "staging")):
        print(f"promote {v} to {env}:", promote(v, env))
    print("plaintext secrets:", plaintext_secrets(REPO_FILES))
    print("windows:", in_window("Tue", 11), in_window("Tue", 21), in_window("Sat", 11),
          in_window("Tue", 21, audit_week=True), in_window("Tue", 11, emergency=True, audit_week=True))
    print("rollback minutes:", {m: rollback_minutes(m) for m in ("git revert", "by hand")})
