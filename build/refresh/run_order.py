"""The refresh script's resume option really skips steps 1 to 3b (D-RUN-01).

  python3 -I build/refresh/run_order.py      # writes run_order_checks.txt (C-RUN-01, C-RUN-01n)

Runs build/refresh/run.sh with stand-ins for python3 and git on PATH, so nothing is fetched, written or checked out: each
stand-in only records the command it was given. With GHRAC_FROM=4 none of the public steps (fetch, reconcile, probe, sbom)
may run; with GHRAC_FROM=1 all of them must, each once, before step 4.

Defect this prevents (D-RUN-01): merging the step 1 to 3 refresh (#52) on top of the SBOM change (#54) left both versions
of steps 1 to 3 in run.sh, one inside the GHRAC_FROM guard and one after it, so GHRAC_FROM=4 was ignored and the slow
public steps ran again. git merged the file without a conflict, so nothing flagged it.
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PUBLIC = ["build/refresh/fetch.py", "build/refresh/reconcile.py", "build/refresh/probe.py", "build/refresh/sbom.py"]
STEP4 = "build/refresh/readmes.py"


def trace(script, start):
    """The commands run.sh would run, in order, without running any of them."""
    with tempfile.TemporaryDirectory() as fake:
        log = os.path.join(fake, "log")
        for name in ("python3", "git"):
            with open(os.path.join(fake, name), "w") as f:
                f.write('#!/bin/sh\nprintf "%s\\n" "$*" >> "$TRACE_LOG"\n')
            os.chmod(os.path.join(fake, name), 0o700)
        env = dict(PATH=fake + os.pathsep + "/usr/bin:/bin", TRACE_LOG=log, GHRAC_INTERNAL=fake, GHRAC_FROM=str(start),
                   GHRAC_CACHE=os.path.join(fake, "cache"))
        r = subprocess.run(["sh", script], env=env, capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            return None
        return open(log).read().splitlines() if os.path.exists(log) else []


def problems(script):
    bad = []
    for start, want in ((4, 0), (1, 1)):
        lines = trace(script, start)
        if lines is None:
            bad.append(f"run.sh failed with GHRAC_FROM={start}")
            continue
        at4 = next((i for i, l in enumerate(lines) if STEP4 in l), None)
        if at4 is None:
            bad.append(f"step 4 never runs with GHRAC_FROM={start}")
            continue
        for step in PUBLIC:
            n = sum(step in l for l in lines)
            if n != want:
                bad.append(f"{step} runs {n} times with GHRAC_FROM={start}, expected {want}")
            elif want and not any(step in l for l in lines[:at4]):
                bad.append(f"{step} runs after step 4 with GHRAC_FROM={start}")
    return bad


def self_test():
    """Negative tests: the defect, and a step dropped from the guard, must both be caught."""
    real = os.path.join(HERE, "run.sh")
    text = open(real).read()
    out = []
    with tempfile.TemporaryDirectory() as root:
        os.makedirs(os.path.join(root, "build", "refresh"))
        os.makedirs(os.path.join(root, "build", "catalogue"))
        copy = os.path.join(root, "build", "refresh", "run.sh")
        dup = "\n".join(f"python3 -I {s}" for s in PUBLIC) + "\n"
        cases = {
            "steps 1 to 3b repeated after the guard (the D-RUN-01 merge)": text.replace("python3 -I " + STEP4, dup + "python3 -I " + STEP4, 1),
            "step 3b left out of the guard": text.replace("  python3 -I build/refresh/sbom.py", "  true", 1),
        }
        for name, mutated in cases.items():
            if mutated == text:
                out.append(f"negative test could not be built: {name}")
                continue
            with open(copy, "w") as f:
                f.write(mutated)
            if not problems(copy):
                out.append(f"not caught: {name}")
        shutil.copy(real, copy)
        if problems(copy):
            out.append("the unchanged script fails in a copy")
    return out, len(cases)


def main():
    bad = problems(os.path.join(HERE, "run.sh"))
    neg, n = self_test()
    for b in bad + neg:
        print("FAIL", b)
    with open(os.path.join(HERE, "run_order_checks.txt"), "w", encoding="utf-8") as f:
        f.write(("FAIL " if bad else "PASS ") + "C-RUN-01 the refresh's resume option (GHRAC_FROM=4) skips steps 1 to 3b, and a full run runs each once before step 4   [guards: D-RUN-01]\n")
        f.write(("FAIL " if neg else "PASS ") + f"C-RUN-01n negative tests: steps repeated after the guard, and step 3b outside it, are caught ({n})   [guards: D-RUN-01]\n")
    print("run order:", "FAILED" if bad or neg else f"GHRAC_FROM=4 skips steps 1 to 3b, GHRAC_FROM=1 runs each once; {n} negative tests pass")
    sys.exit(1 if bad or neg else 0)


if __name__ == "__main__":
    main()
