#!/usr/bin/env python3
"""Turn runs/*.json into the tables used in the post."""
import json
import statistics as st
import sys
from pathlib import Path


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(len(xs) * p))]


def prefill(rows):
    out = {}
    for r in rows:
        out.setdefault((r["n"], r["kind"]), []).append(r)
    return [{"n": n, "kind": k, "ttft_ms": round(1000 * st.median(x["ttft"] for x in v), 1),
             "min_ms": round(1000 * min(x["ttft"] for x in v), 1), "max_ms": round(1000 * max(x["ttft"] for x in v), 1),
             "cached": st.median(x["cached"] for x in v), "reps": len(v)} for (n, k), v in sorted(out.items())]


def load(levels):
    return [{"concurrency": x["concurrency"], "requests": x["requests"], "tokens_per_s": round(x["tokens_per_s"]),
             "ttft_p50_ms": round(1000 * st.median(x["ttft"])), "ttft_p90_ms": round(1000 * pct(x["ttft"], .9)),
             "tpot_p50_ms": round(1000 * st.median(x["tpot"]), 1), "total_p50_s": round(st.median(x["total"]), 2),
             **{k: round(x[k], 3) for k in ("max_running", "max_waiting", "max_kv", "preemptions", "cached")}} for x in levels]


def interfere(runs):
    out = []
    for kind in ("none", "cached", "cold"):
        rs = [r for r in runs if r["kind"] == kind]
        if not rs:
            continue
        gaps, worst = [], []
        for r in rs:
            # same time window for every kind, so "none" is a fair baseline
            lo = r["long"]["start"] if r["long"] else st.median(q["long"]["start"] for q in runs if q["long"])
            g = [b - a for s in r["streams"] for a, b in zip(s, s[1:]) if b >= lo]
            gaps += g
            worst.append(max(g))
        long = [r["long"]["ttft"] for r in rs if r["long"]]
        out.append({"kind": kind, "reps": len(rs), "gap_p50_ms": round(1000 * st.median(gaps), 1),
                    "worst_gap_ms": round(1000 * st.median(worst)),
                    "long_ttft_ms": round(1000 * st.median(long)) if long else None})
    return out


if __name__ == "__main__":
    for f in sorted(Path(sys.argv[1] if len(sys.argv) > 1 else "runs").glob("*.json")):
        d = json.loads(f.read_text())
        print(f"\n== {f.stem}")
        rows = globals()[d["config"]["experiment"]](d["data"])
        print(" | ".join(rows[0]))
        for r in rows:
            print(" | ".join(str(v) for v in r.values()))
