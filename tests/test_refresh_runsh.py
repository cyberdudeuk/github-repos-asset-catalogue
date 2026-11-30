"""D-REFRESH-01: build/refresh/run.sh ran steps 1 to 3 twice.

#52 added GHRAC_FROM so that steps 1 to 3 could be skipped once they were committed for the ref date, but the old
unconditional lines for those steps stayed below the new block, so GHRAC_FROM=4 still re-fetched the scraper file,
re-reconciled and re-probed. Each of the three steps must run once, and only inside the GHRAC_FROM block.

D-REFRESH-01b: step 3b (sbom.py) is public too but stayed outside the block, so GHRAC_FROM=4 still re-read the SBOM and a
missing upstream file (404 on 30 November) stopped a run that only needed steps 4 to 12.
"""
import pathlib
import re
import unittest

RUN = pathlib.Path(__file__).resolve().parent.parent / "build" / "refresh" / "run.sh"
STEPS = ("fetch.py", "reconcile.py", "probe.py", "sbom.py")   # sbom.py (step 3b) added for D-REFRESH-01b


def problems(text):
    out = []
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if re.match(r'if \[ "\$FROM" -le 3 \]', line)), None)
    end = next((i for i, line in enumerate(lines) if start is not None and i > start and line.strip() == "fi"), None)
    if start is None or end is None:
        return ["no GHRAC_FROM block"]
    for step in STEPS:
        at = [i for i, line in enumerate(lines) if f"build/refresh/{step}" in line and not line.lstrip().startswith("#")]
        if len(at) != 1:
            out.append(f"{step} runs {len(at)} times")
        elif not start < at[0] < end:
            out.append(f"{step} runs outside the GHRAC_FROM block")
    return out


class RunSh(unittest.TestCase):
    def test_each_public_step_runs_once_inside_the_block(self):
        self.assertEqual(problems(RUN.read_text()), [])

    def test_negative_step_3b_outside_the_block_is_caught(self):
        text = RUN.read_text()
        line = next(l for l in text.splitlines() if "build/refresh/sbom.py" in l)
        bad = text.replace(line + "\n", "", 1).replace("fi\n", "fi\npython3 -I build/refresh/sbom.py\n", 1)
        self.assertEqual(problems(bad), ["sbom.py runs outside the GHRAC_FROM block"])

    def test_negative_duplicated_steps_are_caught(self):
        bad = RUN.read_text().replace("fi\n", "fi\npython3 -I build/refresh/fetch.py\npython3 -I build/refresh/probe.py\n", 1)
        self.assertEqual(problems(bad), ["fetch.py runs 2 times", "probe.py runs 2 times"])


if __name__ == "__main__":
    unittest.main()
