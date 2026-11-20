"""Release phase-2 files into an agent workspace, only once its phase-1 CSV exists
and validates (keeps the agents blind to the reference until phase 1 is fixed).

  python analysis/selective_commitment/agent_review/stage_phase2.py codex pilot10
  python analysis/selective_commitment/agent_review/stage_phase2.py all
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORKSPACES = Path.home() / "agent_reviews"
AGENTS, TASKS = ("codex", "antigravity"), ("pilot10", "na", "scale135")


def stage(agent, task):
    ws = WORKSPACES / f"{agent}_{task}"
    p1 = ws / f"{task}_{agent}_phase1.csv"
    if not p1.exists():
        print(f"{agent}/{task}: phase-1 CSV not there yet ({p1.name}); nothing released")
        return
    chk = subprocess.run([sys.executable, str(ws / "validate.py"), "1", str(p1)],
                         capture_output=True, text=True)
    if chk.returncode:
        print(f"{agent}/{task}: phase-1 CSV does not validate; fix it first:\n{chk.stdout}")
        return
    src = HERE / "packages" / task / "phase2"
    for name in ("reference.json", "template_phase2.csv", f"PROMPT2_{agent}.md"):
        shutil.copy2(src / name, ws / name)
    print(f"{agent}/{task}: phase 2 released -> paste {ws / f'PROMPT2_{agent}.md'}")


def main():
    if sys.argv[1:] == ["all"]:
        for a in AGENTS:
            for t in TASKS:
                stage(a, t)
    else:
        stage(*sys.argv[1:3])


if __name__ == "__main__":
    main()
