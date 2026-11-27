"""Run one study notebook on Colab from a repository checkout."""
import argparse
import json
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PILOT = ["00_pilot_A_frame", "00_pilot_B_editions", "00_pilot_B2021_audit",
         "00_pilot_B2023_audit", "00_pilot_power_R"]


def directory_link(link, target):
    if not target.is_dir():
        raise FileNotFoundError(f"Run the preceding stage first: {target}")
    if link.exists():
        if link.resolve() != target.resolve():
            raise ValueError(f"Unexpected prior stage directory: {link}")
    else:
        link.symlink_to(target, target_is_directory=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("notebook", help="Notebook filename under notebooks/")
    parser.add_argument("--source", action="store_true", help="Use the fresh source build for stages 05 and 06")
    parser.add_argument("--phase", choices=["prepare","finalize"], default="prepare", help="Validation phase")
    parser.add_argument("--workdir", type=Path, default=REPO/"reproduction")
    args = parser.parse_args()
    path = REPO/"notebooks"/Path(args.notebook).name
    if not path.is_file() or path.suffix != ".ipynb":
        parser.error("Choose a released .ipynb filename")
    source_mode = args.source or not path.name.startswith(("05_", "06_"))
    work = args.workdir.resolve()
    root = work/("source" if source_mode else "published")
    if path.stem in PILOT:
        root = work/"pilot"/path.stem
    root.mkdir(parents=True, exist_ok=True)
    if path.stem in PILOT[1:]:
        previous = PILOT[PILOT.index(path.stem)-1]
        directory_link(root/"prior_outputs", work/"pilot"/previous/"outputs")
    if path.name == "01_frame_CPU.ipynb":
        directory_link(root/"prior_outputs", work/"pilot"/PILOT[3]/"outputs")
    if path.name == "06_results_CPU.ipynb" and not (root/"outputs/full/descriptive/ESTIMATES_FROZEN.json").is_file():
        parser.error("Run stage 05 first in the same work directory")
    os.environ.update(PAPER_ROOT=str(root), STUDY_REPO=str(REPO),
                      STUDY_MODE="source" if source_mode else "release",
                      J5_JOB_JSON=json.dumps({"validation_phase":args.phase}) if path.name.startswith("04_") else "{}")
    namespace = {"__name__":"__main__"}
    for number, cell in enumerate(json.loads(path.read_bytes())["cells"],1):
        if cell["cell_type"] == "code":
            code = compile("".join(cell["source"]), f"{path.name} cell {number}", "exec")
            exec(code, namespace)

if __name__ == "__main__":
    main()
