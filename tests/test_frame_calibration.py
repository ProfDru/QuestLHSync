import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from packages.pc.replay import get_frame_calibration


class FrameCalibrationTests(unittest.TestCase):
    def test_retrieves_and_combines_calibration(self):
        stdout = '  {"cameras": [{"id": 1}]}\n{"cv": {}, "head": {}}  '
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "nested" / "calibration.json"
            with patch.object(get_frame_calibration.subprocess, "run") as run:
                run.return_value.stdout = stdout
                get_frame_calibration.retrieve_calibration("user@frame", output)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), {
                "kind": "steam_frame",
                "xrservice": {"cameras": [{"id": 1}]},
                "device_config": {"cv": {}, "head": {}},
            })
            run.assert_called_once_with(
                ["ssh", "-T", "--", "user@frame", get_frame_calibration.REMOTE_COMMAND],
                stdout=subprocess.PIPE, text=True, encoding="utf-8", check=True,
            )

    def test_invalid_or_failed_ssh_does_not_create_output(self):
        cases = (
            {"stdout": '{"cameras": []} not-json'},
            {"stdout": '{"cameras": []} []'},
            {"stdout": '{} {} {}'},
            {"error": subprocess.CalledProcessError(1, "ssh")},
        )
        for case in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as directory:
                output = Path(directory) / "calibration.json"
                with patch.object(get_frame_calibration.subprocess, "run") as run:
                    if "error" in case:
                        run.side_effect = case["error"]
                    else:
                        run.return_value.stdout = case["stdout"]
                    with self.assertRaises((ValueError, subprocess.CalledProcessError)):
                        get_frame_calibration.retrieve_calibration("user@frame", output)
                self.assertFalse(output.exists())

    def test_existing_calibration_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "calibration.json"
            output.write_text("original", encoding="utf-8")
            with patch.object(get_frame_calibration.subprocess, "run") as run:
                run.return_value.stdout = "{}\n{}"
                with self.assertRaises(FileExistsError):
                    get_frame_calibration.retrieve_calibration("user@frame", output)
            self.assertEqual(output.read_text(encoding="utf-8"), "original")


if __name__ == "__main__":
    unittest.main()
