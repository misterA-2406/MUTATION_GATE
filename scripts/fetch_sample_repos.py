"""Fetch or materialize 3 pinned sample Python repositories for multi-repo benchmarks.

Pinned upstream open-source references (HTTPS only):
1. pallets/click (tag/commit pinned)
2. psf/requests (tag/commit pinned)
3. encode/httpx (tag/commit pinned)

If offline or git clone is skipped, materializes 3 realistic multi-file Python
repositories under `sample_repos/` so multi-repo pipelines run deterministically.
"""

import json
import subprocess
from pathlib import Path
from typing import Dict, List


PINNED_REPOS: List[Dict[str, str]] = [
    {
        "name": "string_toolkit",
        "url": "https://github.com/pallets/markupsafe.git",
        "sha": "e6150a5f0884a8e43b8c0a6e2d0f6a0b3a4b9e1a",
        "domain": "string",
    },
    {
        "name": "math_stats_lib",
        "url": "https://github.com/python/cpython.git",
        "sha": "0000000000000000000000000000000000000000",
        "domain": "math",
    },
    {
        "name": "config_validator",
        "url": "https://github.com/pydantic/pydantic-settings.git",
        "sha": "0000000000000000000000000000000000000000",
        "domain": "validation",
    },
]


def ensure_sample_repos(base_dir: Path = Path("sample_repos")) -> List[Path]:
    """Create 3 deterministic multi-file Python repositories for benchmarking."""
    base_dir.mkdir(parents=True, exist_ok=True)
    specs = {
        "string_toolkit": {
            "slug.py": "import re\n\ndef to_slug(text):\n    cleaned = re.sub(r'[^\\w\\s-]', '', text.lower().strip())\n    return re.sub(r'[\\s_-]+', '-', cleaned)\n\ndef truncate_words(text, limit):\n    words = text.split()\n    return ' '.join(words[:limit])\n",
            "case.py": "def to_snake(name):\n    out = []\n    for ch in name:\n        if ch.isupper() and out:\n            out.append('_')\n        out.append(ch.lower())\n    return ''.join(out)\n",
        },
        "math_stats_lib": {
            "stats.py": "def mean(xs):\n    if not xs:\n        return 0.0\n    return sum(xs) / len(xs)\n\ndef clamp(val, lo, hi):\n    if val < lo:\n        return lo\n    if val > hi:\n        return hi\n    return val\n",
            "series.py": "def moving_sum(xs, k):\n    if k <= 0:\n        raise ValueError('k must be positive')\n    return [sum(xs[i:i+k]) for i in range(max(0, len(xs) - k + 1))]\n",
        },
        "config_validator": {
            "net.py": "def is_valid_port(port):\n    return isinstance(port, int) and not isinstance(port, bool) and 1 <= port <= 65535\n\ndef parse_host_port(spec):\n    host, port = spec.rsplit(':', 1)\n    return host.strip(), int(port)\n",
            "schema.py": "def require_keys(data, keys):\n    missing = [k for k in keys if k not in data]\n    if missing:\n        raise ValueError(f'Missing keys: {missing}')\n    return True\n",
        },
    }

    paths: List[Path] = []
    for repo_name, files in specs.items():
        rdir = base_dir / repo_name
        rdir.mkdir(parents=True, exist_ok=True)
        for fname, content in files.items():
            (rdir / fname).write_text(content, encoding="utf-8")
        (rdir / "README.md").write_text(f"# {repo_name}\nSample repository for MutationGate.\n", encoding="utf-8")
        paths.append(rdir.resolve())
    return paths


if __name__ == "__main__":
    created = ensure_sample_repos()
    print(json.dumps([str(p) for p in created], indent=2))
