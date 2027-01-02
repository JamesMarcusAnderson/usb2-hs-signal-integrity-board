#!/usr/bin/env python3
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = ["README.md", "STACKUP.md", "simulation/SI-SIMULATION.md",
        "altium/README.md", "analysis/eye_analysis.m"]
CLAIM_CTX = re.compile(r"mV|dB|ns|eye|Eye|result|Result|Simulator|reported")
RETIRED = re.compile(r"\b(412|438)\b")


def read(name):
    with open(os.path.join(ROOT, name)) as fh:
        return fh.read()


def derived():
    sim = read("simulation/SI-SIMULATION.md")
    cells = {}
    for label in ("Insertion loss", "Eye width", "Eye height"):
        m = re.search(r"\|\s*" + label + r"\s*\|\s*([^|]+)\|", sim)
        cells[label] = m.group(1).strip() if m else ""
    canon = "%s insertion loss, %s eye width, %s eye height" % (
        cells["Insertion loss"], cells["Eye width"], cells["Eye height"])
    return {"canon": canon, "sim": sim}


def drifts():
    d = derived()
    readme = read("README.md")
    out = []
    m = re.search(r"Simulator-reported outputs: (.+?)\. Analysis scripts",
                  readme)
    if not m or m.group(1) != d["canon"]:
        out.append({"path": "README.md", "old": m.group(1) if m else "",
                    "new": d["canon"], "claim": "simulator_outputs"})
    retired = False
    for name in DOCS:
        for line in read(name).splitlines():
            if RETIRED.search(line) and CLAIM_CTX.search(line):
                retired = True
    if retired:
        out.append({"path": "README.md", "old": "", "new": "",
                    "claim": "retired_figure"})
    if "(simulation)" not in readme or \
            "No bench measurement is claimed" not in d["sim"] or \
            "No fabricated board" not in readme:
        out.append({"path": "README.md", "old": "", "new": "",
                    "claim": "simulation_framing"})
    return out


def main():
    d = drifts()
    score = 1000 - 100 * len(d)
    if not os.path.isfile(os.path.join(ROOT, "AUTONOMY.md")):
        score -= 25
    if len(sys.argv) > 1 and sys.argv[1] == "--edits":
        print(json.dumps([e for e in d if e["old"]]))
    else:
        print(score)
    return 0


if __name__ == "__main__":
    sys.exit(main())

