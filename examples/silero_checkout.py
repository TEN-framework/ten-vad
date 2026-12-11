# Copyright © 2025 Agora
# Licensed under the Apache License, Version 2.0, with certain conditions.
# Refer to the LICENSE file in the root directory for more information.
"""Set up the Silero V5 baseline for the precision-recall comparison."""
from pathlib import Path
import subprocess

SILERO_URL = "https://github.com/snakers4/silero-vad.git"
SILERO_REVISION = "bbf22a00640614309d60aba5467189b48c7c6ecc"


def prepare_silero(directory):
    repo = Path(directory)
    if not repo.exists():
        subprocess.run(["git", "clone", "--no-checkout", SILERO_URL, repo], check=True)
        subprocess.run(["git", "checkout", "--detach", SILERO_REVISION], cwd=repo, check=True)

    # Never switch revisions or discard edits in an existing checkout.
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    if revision != SILERO_REVISION or subprocess.run(
        ["git", "diff", "--quiet", "HEAD", "--", "src/silero_vad"], cwd=repo
    ).returncode:
        raise RuntimeError(
            f"Expected an unmodified Silero VAD at {SILERO_REVISION} in {repo}. "
            "Move the existing directory aside and rerun the script."
        )
    return repo
