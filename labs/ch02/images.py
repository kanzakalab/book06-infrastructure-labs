"""Containers for AI services: image size by layer, rebuild cost by layer order, a lint for images that
run as root or carry secrets, a software bill of materials checked against advisories, and a signature
the cluster verifies before it runs anything. Sizes and packages are placeholders.

    python3 labs/ch02/images.py
"""

from __future__ import annotations

import hashlib
import hmac

# --- 1. What is in the image ---------------------------------------------------------------------------

FIRST = [  # (layer, megabytes, packages) as the first Dockerfile produced it
    ("gpu base image with compilers", 6200, ["cuda-dev 12", "gcc 12", "openssl 3.0.2"]),
    ("system tools", 450, ["curl 7.81", "git 2.34", "vim 8.2"]),
    ("application code", 40, ["policydesk 5.0"]),
    ("python dependencies", 2100, ["torch 2", "transformers 4", "requests 2.31", "pyyaml 5.3"]),
    ("model weights", 8000, ["open-8b weights"]),
    ("test data", 2200, ["golden set copies"]),
]

FINAL = [  # after a multi-stage build: runtime base, no tools, no weights, no test data
    ("gpu runtime base image", 700, ["cuda-runtime 12", "openssl 3.0.13"]),
    ("python dependencies", 450, ["inference engine 1", "requests 2.31", "pyyaml 6.0"]),
    ("application code", 40, ["policydesk 5.0"]),
]


def size_gb(layers) -> float:
    return round(sum(mb for _, mb, _ in layers) / 1000, 2)


def cut_share(before, after) -> float:
    return round(1 - size_gb(after) / size_gb(before), 2)


# --- 2. Layer order and rebuilds ------------------------------------------------------------------------------

def rebuild_mb(layers, changed: str) -> int:
    """A change invalidates its layer and every layer after it; those are rebuilt and pushed again."""
    names = [name for name, _, _ in layers]
    i = names.index(changed)
    return sum(mb for _, mb, _ in layers[i:])


# --- 3. A lint for image definitions ---------------------------------------------------------------------------

def lint(spec: dict) -> list[str]:
    problems = []
    if spec.get("user", "root") == "root":
        problems.append("runs as root")
    if ":" not in spec.get("base", "") or spec["base"].endswith(":latest"):
        problems.append("base image not pinned")
    for key, value in spec.get("env", {}).items():
        if any(w in key.upper() for w in ("KEY", "TOKEN", "SECRET", "PASSWORD")) and value:
            problems.append(f"secret baked into image: {key}")
    if spec.get("shell", True) and spec.get("role") == "runtime":
        problems.append("shell present in runtime image")
    return problems


FIRST_SPEC = {"base": "gpu-devel:latest", "user": "root", "env": {"PROVIDER_API_KEY": "sk-placeholder"},
              "shell": True, "role": "runtime"}
FINAL_SPEC = {"base": "gpu-runtime:12.4@sha256:placeholder", "user": "10001", "env": {"LOG_LEVEL": "info"},
              "shell": False, "role": "runtime"}


# --- 4. Bill of materials and advisories ---------------------------------------------------------------------

ADVISORIES = {"openssl 3.0.2": "upgrade to a patched 3.0 release", "pyyaml 5.3": "unsafe load; upgrade to 6",
              "curl 7.81": "upgrade"}


def sbom(layers) -> list[str]:
    return sorted({p for _, _, packages in layers for p in packages})


def findings(layers) -> list[str]:
    return [f"{p}: {ADVISORIES[p]}" for p in sbom(layers) if p in ADVISORIES]


# --- 5. Digests and signatures ---------------------------------------------------------------------------------

def digest(layers) -> str:
    h = hashlib.sha256()
    for name, mb, packages in layers:
        h.update(f"{name}|{mb}|{','.join(packages)}".encode())
    return "sha256:" + h.hexdigest()[:16]


KEY = b"ledgerline build key (placeholder; real signing uses an asymmetric key in a key service)"


def sign(d: str) -> str:
    return hmac.new(KEY, d.encode(), hashlib.sha256).hexdigest()[:16]


def admit(tag_points_to: list, signature: str) -> str:
    """The cluster resolves the tag to a digest and runs it only if the digest carries a valid signature."""
    return "admitted" if hmac.compare_digest(sign(digest(tag_points_to)), signature) else "refused: unsigned digest"


# --- 6. Weights fetched at start, checked ---------------------------------------------------------------------

def fetch_ok(received: bytes, expected_sha256: str) -> bool:
    return hashlib.sha256(received).hexdigest() == expected_sha256


if __name__ == "__main__":
    print("first image:", size_gb(FIRST), "GB; final:", size_gb(FINAL), "GB; cut:", cut_share(FIRST, FINAL))
    print("rebuild after a code change, first:", rebuild_mb(FIRST, "application code"), "MB; final:",
          rebuild_mb(FINAL, "application code"), "MB")
    print("lint first:", lint(FIRST_SPEC))
    print("lint final:", lint(FINAL_SPEC))
    print("advisories first:", findings(FIRST))
    print("advisories final:", findings(FINAL))
    sig = sign(digest(FINAL))
    print("signed digest:", digest(FINAL), sig)
    print("tag moved to another build:", admit(FIRST, sig), "| tag unchanged:", admit(FINAL, sig))
    weights = b"weights" * 1000
    good = hashlib.sha256(weights).hexdigest()
    print("weights intact:", fetch_ok(weights, good), "| cut short:", fetch_ok(weights[:-10], good))
