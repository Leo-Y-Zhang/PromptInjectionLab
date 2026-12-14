"""Entry point: ``python -I run.py <step> [args]``.

Python's isolated mode (-I) keeps the working directory and environment out of
the import path, so third-party files sitting next to a script can never shadow
a module. This launcher adds only this repository's own directory.

Steps: fetch, labelcheck, translate, build, score, analyze, figures, agent.
"""

import os
import runpy
import sys

STEPS = {"fetch", "labelcheck", "translate", "build", "score", "analyze", "figures", "agent"}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in STEPS:
        raise SystemExit("usage: python -I run.py {%s} [args]" % ",".join(sorted(STEPS)))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    step = sys.argv.pop(1)
    runpy.run_module("pilab." + step, run_name="__main__", alter_sys=True)
