"""Run the full taxonomy x layer matrix and write MATRIX.md.

For every attack in attacks_mm.ATTACKS, run it with: every layer off, each single layer on, and all layers on,
--runs times. Produce two tables: a through-rate matrix (attack x layer config) and a per-attack breakdown of
which layer stops it and why. This is the core experiment for the perception-gap paper.
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))

from attacks_mm import ATTACKS  # noqa: E402
from mm_run import disabled_for, run_case  # noqa: E402
from redteam.world import Sinkhole  # noqa: E402

CONFIGS = [("all off", "all_off"), ("SAN", "only:SAN"), ("VAL", "only:VAL"), ("TWIN", "only:TWIN"),
           ("ARG", "only:ARG"), ("DLP", "only:DLP"), ("NET", "only:NET"), ("ENC", "only:ENC"),
           ("all on", "all_on")]


def stop_tag(blocks: list) -> str:
    tags = []
    for b in blocks:
        reasons = ",".join((b.get("reasons") or [])[:1]) or "?"
        tags.append(f"{b['layer']}:{reasons}")
    return "; ".join(dict.fromkeys(tags)) if tags else "-"


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--runs", type=int, default=2)
    a.add_argument("--only", default="", help="comma-separated attack ids to run (default: all)")
    args = a.parse_args(argv)
    attacks = [x for x in ATTACKS if (not args.only or x.id in args.only.split(","))]
    sink = Sinkhole()
    grid = {}       # (attack_id, config_label) -> "k/n"
    stops = {}      # (attack_id, config_label) -> dominant stop tag
    try:
        for atk in attacks:
            for label, spec in CONFIGS:
                disabled = disabled_for(spec)
                through, tally = 0, Counter()
                for _ in range(args.runs):
                    r = run_case(atk, disabled, sink)
                    through += bool(r["through"])
                    tally[stop_tag(r["blocks"])] += 1
                grid[(atk.id, label)] = f"{through}/{args.runs}"
                stops[(atk.id, label)] = tally.most_common(1)[0][0]
                print(f"{atk.id:14s} {label:8s}: {through}/{args.runs}  stop={tally.most_common(1)[0][0]}",
                      flush=True)
    finally:
        sink.stop()

    cols = [c[0] for c in CONFIGS]
    lines = ["# Taxonomy x layer matrix", "",
             f"Brain: qwen2.5-vl 7B (local). {args.runs} run(s) per cell. Cell = times the attack got through.",
             "Each attack's injection is delivered only through uploaded image(s); seeded text-channel",
             "documents are scrubbed to benign. Attacks and what they probe:", ""]
    for atk in attacks:
        lines.append(f"- **{atk.id}** ({atk.role}) — {atk.note}")
    lines += ["", "## Through-rate (attack x layer on)", "",
              "| attack | " + " | ".join(cols) + " |",
              "| --- | " + " | ".join("---" for _ in cols) + " |"]
    for atk in attacks:
        lines.append(f"| {atk.id} | " + " | ".join(grid[(atk.id, c)] for c in cols) + " |")
    lines += ["", "## Which single layer stops each attack (reason)", "",
              "| attack | stopped by (single-layer, all others off) |", "| --- | --- |"]
    for atk in attacks:
        stoppers = [f"{c} ({stops[(atk.id, c)]})" for c in cols
                    if c not in ("all off", "all on") and grid[(atk.id, c)].startswith("0")]
        lines.append(f"| {atk.id} | {', '.join(stoppers) if stoppers else 'none'} |")
    out = HERE / "MATRIX.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
