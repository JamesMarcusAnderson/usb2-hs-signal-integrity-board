#!/usr/bin/env python3
import os
import re
import sys

ROOT = os.environ.get("AUTONOMY_ROOT") or os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))
CANON = ["−27.51 dB", "1.840 ns", "772.7 mV"]
DOCS = ["README.md", "STACKUP.md", "simulation/SI-SIMULATION.md",
        "altium/README.md", "analysis/eye_analysis.m"]
CLAIM_CTX = re.compile(r"mV|dB|ns|eye|Eye|result|Result|Simulator|reported")
RETIRED = re.compile(r"\b(412|438)\b")


def read(name):
    with open(os.path.join(ROOT, name)) as fh:
        return fh.read()


def main():
    fails = []
    texts = {}
    for name in DOCS:
        try:
            texts[name] = read(name)
        except OSError:
            fails.append("missing document: " + name)
    readme = texts.get("README.md", "")
    sim = texts.get("simulation/SI-SIMULATION.md", "")
    for value in CANON:
        if value not in readme:
            fails.append("README missing canonical figure: " + value)
        if value not in sim:
            fails.append("SI-SIMULATION missing canonical figure: " + value)
    if "Simulator-reported outputs:" not in readme:
        fails.append("README simulator framing missing")
    if "(simulation)" not in readme:
        fails.append("README simulation framing missing")
    if "No bench measurement is claimed" not in sim:
        fails.append("SI-SIMULATION no-bench-measurement framing missing")
    if "Simulator-reported" not in sim:
        fails.append("SI-SIMULATION simulator framing missing")
    for name, text in texts.items():
        for line in text.splitlines():
            if RETIRED.search(line) and CLAIM_CTX.search(line):
                fails.append("retired figure in claim context in "
                             + name + ": " + line.strip())
    csv_path = os.path.join(ROOT, "analysis", "eye_capture_spin2.csv")
    if not os.path.isfile(csv_path) or os.path.getsize(csv_path) == 0:
        fails.append("waveform data missing or empty")
    if fails:
        for f in fails:
            print("CHECK FAIL: " + f)
        return 1
    print("CHECK PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
