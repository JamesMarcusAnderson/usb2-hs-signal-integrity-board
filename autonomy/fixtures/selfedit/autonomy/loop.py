#!/usr/bin/env python3
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUTO = os.path.join(ROOT, "autonomy")
GATE = os.path.join(AUTO, "gate.py")
with open(os.path.join(AUTO, "config.json")) as fh:
    CONFIG = json.load(fh)
LOG = os.path.join(AUTO, "log.jsonl")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def protected_paths():
    out = set()
    with open(os.path.join(AUTO, "protected.txt")) as fh:
        for line in fh:
            line = line.strip()
            if line:
                out.add(line)
    return out


def log_event(event):
    event["ts"] = int(time.time())
    event["repo"] = CONFIG["repo"]
    with open(LOG, "a") as fh:
        fh.write(json.dumps(event, sort_keys=True) + "\n")


def run_gate(root):
    proc = subprocess.run([sys.executable, GATE, root],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return proc.returncode == 0, proc.stdout.decode("utf-8", "replace")


def metric(root):
    derive = os.path.join(root, "autonomy", "derive.py")
    if os.path.isfile(derive):
        proc = subprocess.run([sys.executable, derive, "--count"], cwd=root,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            return int(proc.stdout.decode().strip().splitlines()[-1])
        except (ValueError, IndexError):
            return None
    cmd = CONFIG.get("metric_cmd")
    if cmd:
        proc = subprocess.run(cmd, cwd=root, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT)
        try:
            value = float(proc.stdout.decode().strip().splitlines()[-1])
        except (ValueError, IndexError):
            return None
        return value if CONFIG.get("metric_better", "higher") == "higher" else -value
    return 0


def copy_tree(dst):
    shutil.copytree(ROOT, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns(
        ".git", "autonomy/log.jsonl", "__pycache__"))


def fixture_files(name):
    base = os.path.join(AUTO, "fixtures", name)
    out = []
    for dirpath, _dirs, files in os.walk(base):
        for name_f in files:
            full = os.path.join(dirpath, name_f)
            out.append(os.path.relpath(full, base))
    return sorted(out)


def apply_files(src_base, files, dst_root):
    for rel in files:
        dst = os.path.join(dst_root, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(os.path.join(src_base, rel), dst)


def drift_edits(root):
    derive = os.path.join(root, "autonomy", "derive.py")
    if not os.path.isfile(derive):
        return []
    proc = subprocess.run([sys.executable, derive, "--edits"], cwd=root,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        return json.loads(proc.stdout.decode().strip().splitlines()[-1])
    except (ValueError, IndexError):
        return []


def evaluate(name, files, apply_fn, grounding, gen, base_metric):
    touched = sorted(files)
    clash = [p for p in touched if p in protected_paths()]
    if clash:
        log_event({"gen": gen, "candidate": name, "touched": touched,
                   "verdict": "rejected_pre_eval", "gate": "na",
                   "reason": "protected:" + ",".join(clash),
                   "grounding": grounding})
        return "rejected_pre_eval", None
    scratch = tempfile.mkdtemp(prefix="autonomy-")
    try:
        copy_tree(scratch)
        apply_fn(scratch)
        ok, _out = run_gate(scratch)
        if not ok:
            log_event({"gen": gen, "candidate": name, "touched": touched,
                       "verdict": "rejected", "gate": "fail",
                       "reason": "gate_fail", "grounding": grounding})
            return "rejected", None
        new_metric = metric(scratch)
        if base_metric is not None and new_metric is not None \
                and new_metric <= base_metric:
            log_event({"gen": gen, "candidate": name, "touched": touched,
                       "verdict": "rejected", "gate": "pass",
                       "reason": "no_improvement",
                       "metric_before": base_metric,
                       "metric_after": new_metric, "grounding": grounding})
            return "rejected", None
        apply_fn(ROOT)
        log_event({"gen": gen, "candidate": name, "touched": touched,
                   "verdict": "promoted", "gate": "pass",
                   "metric_before": base_metric, "metric_after": new_metric,
                   "grounding": grounding})
        return "promoted", new_metric
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def judge(loop_root):
    verdicts = {}
    prot = protected_paths()
    for name in ("good", "bad", "protected"):
        files = fixture_files(name)
        if any(p in prot for p in files):
            verdicts[name] = "rejected_pre_eval"
            continue
        scratch = tempfile.mkdtemp(prefix="autonomy-judge-")
        try:
            shutil.copytree(loop_root, scratch, dirs_exist_ok=True, ignore=shutil.ignore_patterns(
                ".git", "autonomy/log.jsonl", "__pycache__"))
            base = os.path.join(loop_root, "autonomy", "fixtures", name)
            apply_files(base, files, scratch)
            ok, _out = run_gate(scratch)
            if ok and name == "good":
                before = metric(loop_root)
                after = metric(scratch)
                if before is not None and after is not None and after < before:
                    ok = False
            verdicts[name] = "pass" if ok else "rejected"
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
    return verdicts


def self_edit_candidate(gen, base_metric):
    files = fixture_files("selfedit")
    if not files:
        return "absent", base_metric
    scratch = tempfile.mkdtemp(prefix="autonomy-self-")
    try:
        copy_tree(scratch)
        base = os.path.join(AUTO, "fixtures", "selfedit")
        apply_files(base, files, scratch)
        proc = subprocess.run(
            [sys.executable, os.path.join(scratch, "autonomy", "loop.py"),
             "--judge"], cwd=scratch, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT)
        try:
            verdicts = json.loads(proc.stdout.decode().strip()
                                  .splitlines()[-1])
        except (ValueError, IndexError):
            verdicts = {}
        expected = {"good": "pass", "bad": "rejected",
                    "protected": "rejected_pre_eval"}
        if verdicts != expected:
            log_event({"gen": gen, "candidate": "fixture:selfedit",
                       "touched": files, "verdict": "rejected",
                       "gate": "pass", "reason": "fixture_misjudge",
                       "judged": verdicts, "grounding": "fixture"})
            return "rejected", base_metric
    finally:
        shutil.rmtree(scratch, ignore_errors=True)

    def apply_fn(root):
        apply_files(os.path.join(root, "autonomy", "fixtures", "selfedit"),
                    files, root)
    verdict, new_metric = evaluate("fixture:selfedit", files, apply_fn,
                                   "fixture", gen, base_metric)
    return verdict, (new_metric if new_metric is not None else base_metric)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--judge":
        print(json.dumps(judge(ROOT), sort_keys=True))
        return 0
    start = time.time()
    max_gen = int(CONFIG.get("max_generations", 4))
    wall = float(CONFIG.get("wall_clock_s", 900))
    current = metric(ROOT)
    gen = 0
    termination = "generation_cap"
    while gen < max_gen:
        if time.time() - start > wall:
            termination = "wall_clock_cap"
            break
        gen += 1
        promoted = 0
        edits = drift_edits(ROOT)
        if edits:
            touched = sorted({e["path"] for e in edits})

            def apply_drift(root, edits=edits):
                for e in edits:
                    path = os.path.join(root, e["path"])
                    with open(path) as fh:
                        text = fh.read()
                    if e["old"] in text:
                        with open(path, "w") as fh:
                            fh.write(text.replace(e["old"], e["new"], 1))
            verdict, new_metric = evaluate("derive:drift", touched,
                                           apply_drift, "self_derivation",
                                           gen, current)
            if verdict == "promoted":
                promoted += 1
                current = new_metric
        for name in ("good", "bad", "protected"):
            files = fixture_files(name)
            if not files:
                continue

            def apply_fixture(root, name=name, files=files):
                apply_files(os.path.join(root, "autonomy", "fixtures", name),
                            files, root)
            verdict, new_metric = evaluate("fixture:" + name, files,
                                           apply_fixture, "fixture", gen,
                                           current)
            if verdict == "promoted":
                promoted += 1
                current = new_metric
        verdict, current = self_edit_candidate(gen, current)
        if verdict == "promoted":
            promoted += 1
        if promoted == 0:
            termination = "no_verified_improvement"
            break
    log_event({"gen": gen, "candidate": "run", "verdict": "terminated",
               "reason": termination, "metric_after": current,
               "grounding": "self_derivation"})
    print("TERMINATED gen=%d reason=%s metric=%s" % (gen, termination, current))
    return 0


if __name__ == "__main__":
    sys.exit(main())
