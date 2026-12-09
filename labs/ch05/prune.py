"""GitOps, continued: deleting a file deletes what it described, unless the agent is told to keep it.
Resources are placeholders.

    python3 labs/ch05/prune.py
"""

from __future__ import annotations

CLUSTER = {"deployment/model-server": {}, "service/model-server": {},
           "volume/model-cache": {"keep": True}, "volume/postgres-data": {"keep": True}, "configmap/old-prompt": {}}


def sync(repo: set[str], cluster: dict = CLUSTER, prune: bool = True, respect_keep: bool = True) -> dict:
    """Resources in the cluster but no longer in the repository are deleted when pruning, except those marked
    to keep (which are reported instead)."""
    gone = sorted(set(cluster) - repo)
    if not prune:
        return {"deleted": [], "left behind": gone}
    kept = [r for r in gone if respect_keep and cluster[r].get("keep")]
    return {"deleted": [r for r in gone if r not in kept], "kept, reported": kept}


AFTER_MOVE = {"deployment/model-server", "service/model-server"}   # the data folder moved; its files are not yet back

if __name__ == "__main__":
    print("prune, no protection:", sync(AFTER_MOVE, respect_keep=False))
    print("prune, protected:", sync(AFTER_MOVE))
    print("no prune:", sync(AFTER_MOVE, prune=False))
