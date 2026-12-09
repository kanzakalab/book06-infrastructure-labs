"""Zero-trust networking in the cage: default-deny network policies, identity by certificate rather than
by address, an agent namespace that reaches only approved endpoints, and what a mesh costs.

    python3 labs/ch08/zerotrust.py
"""

from __future__ import annotations

FLOWS = [  # (from namespace/app, to namespace/app, port)
    ("ingress/gateway", "answer/answering", 8080),
    ("answer/answering", "model/gateway", 9000),
    ("model/gateway", "model/server", 8000),
    ("answer/answering", "data/postgres", 5432),
    ("agent/tools", "bank/fee-api", 443),
    ("answer/answering", "model/server", 8000),      # bypassing the gateway
    ("agent/tools", "data/postgres", 5432),         # an agent tool reading the database directly
    ("data/postgres", "answer/answering", 8080),
    ("monitoring/scraper", "model/server", 9100),
]

ALLOW = [  # (from, to, port) explicitly allowed; everything else is denied
    ("ingress/gateway", "answer/answering", 8080), ("answer/answering", "model/gateway", 9000),
    ("model/gateway", "model/server", 8000), ("answer/answering", "data/postgres", 5432),
    ("agent/tools", "bank/fee-api", 443), ("monitoring/scraper", "model/server", 9100),
]


def evaluate(flows, allow, default_deny: bool) -> dict:
    allowed = [f for f in flows if not default_deny or f in allow]
    return {"allowed": len(allowed), "denied": [f"{a} -> {b}" for a, b, p in flows if (a, b, p) not in allowed]}


IDENTITIES = {"10.0.4.17": "spiffe://cage/answer/answering"}   # what the address belonged to yesterday


def authorise(cert_identity: str | None, source_ip: str, by: str) -> bool:
    """May this caller reach the model gateway? By address trusts whoever holds the IP now; by identity
    trusts only a valid certificate naming the answering service."""
    if by == "address":
        return IDENTITIES.get(source_ip) == "spiffe://cage/answer/answering"
    return cert_identity == "spiffe://cage/answer/answering"


EGRESS_ALLOW = {"fee-api.nilgiri.internal", "circulars.nilgiri.internal"}


def egress(destinations: list[str], mode: str) -> dict:
    """What the agent namespace's tool calls may reach: everything, an allowlist by name through the
    egress proxy, or nothing."""
    if mode == "open":
        ok = destinations
    elif mode == "allowlist":
        ok = [d for d in destinations if d in EGRESS_ALLOW]
    else:
        ok = []
    return {"reached": ok, "blocked": [d for d in destinations if d not in ok]}


ATTEMPTS = ["fee-api.nilgiri.internal", "circulars.nilgiri.internal", "paste.example.org",
            "api.model-provider.example", "fee-api.nilgiri.internal.attacker.example", "8.8.8.8"]


def mesh_cost(pods: int, sidecar_mb: int = 60, sidecar_ms: float = 1.5, hops: int = 3) -> dict:
    """What sidecars add: memory per pod, latency per hop on the request path."""
    return {"memory gb": round(pods * sidecar_mb / 1000, 1), "added ms per request": round(hops * sidecar_ms, 1)}


if __name__ == "__main__":
    print("default allow:", evaluate(FLOWS, ALLOW, False))
    print("default deny:", evaluate(FLOWS, ALLOW, True))
    print("pod rescheduled; a test pod now has 10.0.4.17:")
    print("  by address:", authorise(None, "10.0.4.17", "address"), "| by identity:", authorise(None, "10.0.4.17", "identity"))
    print("  real answering service by identity:", authorise("spiffe://cage/answer/answering", "10.0.9.3", "identity"))
    for mode in ("open", "allowlist", "none"):
        print(f"egress {mode}:", egress(ATTEMPTS, mode))
    print("mesh for 40 pods:", mesh_cost(40))
