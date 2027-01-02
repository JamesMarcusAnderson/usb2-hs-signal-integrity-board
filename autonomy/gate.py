#!/usr/bin/env python3
import hashlib
import json
import os
import subprocess
import sys


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    root = os.path.abspath(sys.argv[1])
    auto = os.path.join(root, "autonomy")
    with open(os.path.join(auto, "config.json")) as fh:
        config = json.load(fh)
    pinned = {}
    with open(os.path.join(auto, "protected.sha256")) as fh:
        for line in fh:
            line = line.strip()
            if line:
                digest, rel = line.split(None, 1)
                pinned[rel.strip()] = digest
    for rel, digest in pinned.items():
        target = os.path.join(root, rel)
        if not os.path.isfile(target) or sha256(target) != digest:
            print("GATE FAIL protected drift: " + rel)
            return 1
    proc = subprocess.run(config["gate_cmd"], cwd=root,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    sys.stdout.write(proc.stdout.decode("utf-8", "replace"))
    if proc.returncode != 0:
        print("GATE FAIL suite exit %d" % proc.returncode)
        return 1
    print("GATE PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
