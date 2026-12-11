# Copyright © 2025 Agora
# Licensed under the Apache License, Version 2.0, with certain conditions.
# Refer to the LICENSE file in the root directory for more information.
"""Exercise the comparison script's checkout against a local Git repository."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import silero_checkout


class SileroCheckoutTests(unittest.TestCase):
    def test_pinned_checkout_is_reusable_and_preserves_local_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source"
            repo = Path(tmp) / "silero-vad"
            subprocess.run(["git", "init", "-q", source], check=True)
            model = Path("src/silero_vad/model")
            (source / model).parent.mkdir(parents=True)
            for version in ("v5", "v6"):
                (source / model).write_text(version)
                subprocess.run(["git", "add", model], cwd=source, check=True)
                subprocess.run(
                    ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com",
                     "commit", "-qm", version, "--no-gpg-sign"], cwd=source, check=True
                )
            pin = subprocess.check_output(["git", "rev-parse", "HEAD^"], cwd=source, text=True).strip()
            with patch.object(silero_checkout, "SILERO_URL", str(source)), patch.object(
                silero_checkout, "SILERO_REVISION", pin
            ):
                silero_checkout.prepare_silero(repo)
                self.assertEqual((repo / model).read_text(), "v5")
                silero_checkout.prepare_silero(repo)
                (repo / model).write_text("local edits")
                with self.assertRaisesRegex(RuntimeError, "Move the existing directory"):
                    silero_checkout.prepare_silero(repo)
                self.assertEqual((repo / model).read_text(), "local edits")

                other = Path(tmp) / "other"
                subprocess.run(["git", "clone", "-q", source, other], check=True)
                with self.assertRaisesRegex(RuntimeError, "Move the existing directory"):
                    silero_checkout.prepare_silero(other)
                self.assertEqual((other / model).read_text(), "v6")
