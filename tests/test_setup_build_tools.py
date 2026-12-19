import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import setup_build_tools


class ZigInstallTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        for mock in (
            patch.object(setup_build_tools, "ROOT", self.root),
            patch.object(setup_build_tools, "zig_release", return_value=("test", "unused", "unused")),
            patch.object(setup_build_tools.shutil, "which", return_value=None),
            patch.dict(setup_build_tools.os.environ, {"ZIG": ""}),
        ):
            mock.start()
            self.addCleanup(mock.stop)

    def install_archive(self, files):
        def download(url, destination, algorithm, checksum):
            with zipfile.ZipFile(destination, "w") as archive:
                for name, content in files.items():
                    archive.writestr(name, content)

        with patch.object(setup_build_tools, "download", side_effect=download):
            setup_build_tools.install_zig()

    def test_extracts_and_reuses_installation(self):
        self.install_archive({"zig-release/zig.exe": b"compiler", "zig-release/lib/test": b"library"})
        target = self.root / ".tools" / "zig"
        self.assertEqual((target / "zig.exe").read_bytes(), b"compiler")
        self.assertEqual((target / "lib" / "test").read_bytes(), b"library")
        with patch.object(setup_build_tools, "zig_release", side_effect=AssertionError("unexpected download")):
            setup_build_tools.install_zig()

    def test_missing_executable_removes_partial_install(self):
        with self.assertRaisesRegex(SystemExit, "missing zig.exe"):
            self.install_archive({"zig-release/lib/test": b"library"})
        self.assertFalse((self.root / ".tools" / "zig").exists())

    def test_rejects_archive_path_traversal(self):
        with self.assertRaisesRegex(SystemExit, "unsafe path"):
            self.install_archive({"zig-release/../escape": b"unsafe"})
        self.assertFalse((self.root / ".tools" / "zig").exists())
        self.assertFalse((self.root / ".tools" / "escape").exists())


if __name__ == "__main__":
    unittest.main()
