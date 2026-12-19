import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import install
import release
from packages.headset_drivers.quest_driver import build_module
from qlhs_version import VERSION, read_version


ROOT = Path(__file__).resolve().parents[1]


class PackagingPathTests(unittest.TestCase):
    def test_shared_version_reads_header_and_rejects_missing_definition(self):
        with tempfile.TemporaryDirectory() as directory:
            header = Path(directory) / "version.h"
            header.write_text('#define QLHS_RELEASE "2.34"\n', encoding="utf-8")
            self.assertEqual(read_version(header), "v2.34")
            header.write_text("#define OTHER_VERSION 1\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "QLHS_RELEASE not found"):
                read_version(header)

    def test_install_import_does_not_load_quest_packager(self):
        code = (
            "import install, sys; "
            "assert 'build_module' not in sys.modules; "
            "print(install.VERSION)"
        )
        with tempfile.TemporaryDirectory() as cwd:
            env = os.environ.copy()
            env["PYTHONPATH"] = str(ROOT)
            result = subprocess.run(
                [sys.executable, "-c", code], cwd=cwd, env=env,
                check=True, capture_output=True, text=True
            )
        self.assertEqual(result.stdout.strip(), VERSION)

    def test_frame_packager_uses_supplied_binaries(self):
        frame_build = runpy.run_path(str(ROOT / "packages" / "headset_drivers" / "steamframe_driver" / "build.py"))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            daemon, driver = root / "daemon", root / "driver"
            daemon.write_bytes(b"daemon")
            driver.write_bytes(b"driver")
            output = root / "output" / "frame.tar.gz"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(frame_build["main"](str(daemon), str(driver), str(output)), str(output))
            with tarfile.open(output) as archive:
                for name, content in (
                    ("QuestLHSync-frame/lhsyncd", b"daemon"),
                    ("QuestLHSync-frame/questlhsync_frame/bin/linuxarm64/driver_questlhsync_frame.so", b"driver"),
                ):
                    self.assertEqual(archive.extractfile(name).read(), content)
                    self.assertEqual(archive.getmember(name).mode, 0o755)
                self.assertIn("QuestLHSync-frame/install.sh", archive.getnames())

    def test_frame_packager_rejects_missing_binary_without_creating_archive(self):
        frame_build = runpy.run_path(str(ROOT / "packages" / "headset_drivers" / "steamframe_driver" / "build.py"))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            daemon = root / "daemon"
            daemon.touch()
            output = root / "output" / "frame.tar.gz"
            with self.assertRaisesRegex(FileNotFoundError, "Frame driver not found"):
                frame_build["main"](str(daemon), str(root / "missing"), str(output))
            self.assertFalse(output.exists())

    def test_frame_toolchain_rejects_invalid_explicit_zig(self):
        toolchain = ROOT / "packages" / "headset_drivers" / "steamframe_driver" / "zig_toolchain.cmake"
        with tempfile.TemporaryDirectory() as directory:
            env = os.environ.copy()
            env["ZIG"] = str(Path(directory) / "missing")
            result = subprocess.run(
                ["cmake", "-P", str(toolchain)], env=env, capture_output=True, text=True
            )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Zig not found", result.stderr)

    def test_android_toolchain_rejects_invalid_explicit_ndk(self):
        toolchain = ROOT / "packages" / "headset_drivers" / "quest_driver" / "android_toolchain.cmake"
        with tempfile.TemporaryDirectory() as directory:
            env = os.environ.copy()
            env["ANDROID_NDK_HOME"] = str(Path(directory) / "missing")
            result = subprocess.run(
                ["cmake", "-P", str(toolchain)], env=env, capture_output=True, text=True
            )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Android NDK not found", result.stderr)

    def test_android_toolchain_rejects_changed_ndk_in_existing_build(self):
        toolchain = ROOT / "packages" / "headset_drivers" / "quest_driver" / "android_toolchain.cmake"
        with tempfile.TemporaryDirectory() as directory:
            ndk = Path(directory) / "ndk"
            cmake_dir = ndk / "build" / "cmake"
            cmake_dir.mkdir(parents=True)
            (cmake_dir / "android.toolchain.cmake").touch()
            env = os.environ.copy()
            env["ANDROID_NDK_HOME"] = str(ndk)
            result = subprocess.run(
                ["cmake", "-DQUEST_CONFIGURED_NDK=another-ndk", "-P", str(toolchain)],
                env=env, capture_output=True, text=True
            )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Android NDK changed", result.stderr)

    def test_quest_packager_uses_supplied_daemon(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            daemon = root / "custom-daemon"
            output = root / "custom-output" / "module.zip"
            daemon.write_bytes(b"test daemon")
            with patch.object(build_module, "OUT", str(root)), \
                 patch.object(build_module, "frida_inject", return_value=b"frida"), \
                 contextlib.redirect_stdout(io.StringIO()):
                archive_path = build_module.main(str(daemon), str(output))
            self.assertEqual(Path(archive_path), output)
            with zipfile.ZipFile(archive_path) as archive:
                self.assertEqual(archive.read("lhsyncd"), b"test daemon")
                self.assertEqual(archive.read("frida-inject"), b"frida")
                self.assertEqual(archive.getinfo("lhsyncd").external_attr >> 16 & 0o777, 0o755)
                self.assertIn(f"version={build_module.VERSION}".encode(), archive.read("module.prop"))

    def test_quest_packager_rejects_missing_daemon_without_creating_zip(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(build_module, "OUT", directory):
                with self.assertRaisesRegex(FileNotFoundError, "Quest daemon not found"):
                    build_module.main(str(Path(directory) / "missing"))
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_scripts_resolve_checkout_from_another_working_directory(self):
        scripts = (
            "packages/headset_drivers/quest_driver/build_module.py",
            "packages/headset_drivers/steamframe_driver/packager.py",
            "packages/headset_drivers/steamframe_driver/installer/build.py",
        )
        code = (
            "import json, runpy, sys; "
            "m = runpy.run_path(sys.argv[1]); "
            "print(json.dumps([m['ROOT'], m['OUT']]))"
        )
        with tempfile.TemporaryDirectory() as cwd:
            for script in scripts:
                with self.subTest(script=script):
                    result = subprocess.run(
                        [sys.executable, "-c", code, str(ROOT / script)],
                        cwd=cwd,
                        check=True,
                        capture_output=True,
                        text=True,
                    )
                    root, out = json.loads(result.stdout)
                    self.assertEqual(Path(root), ROOT)
                    self.assertEqual(Path(out), ROOT / "out")

    def test_release_rejects_stale_relocated_device_sources(self):
        cases = (
            ("packages/headset_drivers/quest_driver/src/quest.c", "package_quest_module"),
            ("packages/headset_drivers/steamframe_driver/src/frame.c", "package_frame_module"),
        )
        for source, target in cases:
            with self.subTest(source=source), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                bin_dir = root / "driver" / "bin"
                installer = root / "out" / "installer.exe"
                module = root / "out" / "module.zip"
                frame = root / "out" / "frame.tar.gz"
                for path in (bin_dir / "driver_questlhsync.dll", bin_dir / "QuestLHSync.exe",
                             installer, module, frame, root / source):
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.touch()
                    os.utime(path, (1_000_000_000, 1_000_000_000))
                os.utime(root / source, (1_000_000_100, 1_000_000_100))
                with patch.multiple(release, HERE=str(root), BIN=str(bin_dir),
                                    INSTALLER=str(installer), MODULE=str(module), FRAME=str(frame)):
                    with self.assertRaisesRegex(SystemExit, target):
                        release.main()

    def test_release_rejects_stale_relocated_pc_sources(self):
        cases = (
            ("packages/pc/driver/driver_main.cpp", "driver_questlhsync.dll"),
            ("packages/pc/overlay/overlay_main.cpp", "QuestLHSync.exe"),
            ("packages/pc/common/qlhs_status.h", "driver_questlhsync.dll"),
            ("packages/pc/common/qlhs_status.h", "QuestLHSync.exe"),
            ("packages/pc/installer/installer_main.cpp", "installer.exe"),
        )
        for source, stale in cases:
            with self.subTest(source=source, stale=stale), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                bin_dir = root / "driver" / "bin"
                installer = root / "out" / "installer.exe"
                module = root / "out" / "module.zip"
                frame = root / "out" / "frame.tar.gz"
                for path in (bin_dir / "driver_questlhsync.dll", bin_dir / "QuestLHSync.exe",
                             installer, module, frame, root / source):
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.touch()
                    timestamp = 1_000_000_000 if path.name == stale else 1_000_000_200
                    os.utime(path, (timestamp, timestamp))
                os.utime(root / source, (1_000_000_100, 1_000_000_100))
                with patch.multiple(release, HERE=str(root), BIN=str(bin_dir),
                                    INSTALLER=str(installer), MODULE=str(module), FRAME=str(frame)):
                    with self.assertRaisesRegex(SystemExit, stale.replace(".", r"\.")):
                        release.main()

    def test_release_assembles_device_packages(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            driver = root / "out" / "steamvr" / "questlhsync"
            resources = root / "packages" / "pc" / "driver" / "steamvr"
            self.assertEqual(Path(release.DRIVER_RESOURCES),
                             ROOT / "packages" / "pc" / "driver" / "steamvr")
            bin_dir = driver / "bin" / "win64"
            out = root / "out"
            out.mkdir()
            installer = out / "installer.exe"
            module = out / "module.zip"
            frame = out / "frame.tar.gz"
            for path in (driver / "driver.vrdrivermanifest",
                         driver / "resources" / "settings" / "default.vrsettings",
                         bin_dir / "driver_questlhsync.dll", bin_dir / "QuestLHSync.exe",
                         bin_dir / "openvr_api.dll", installer, root / "LICENSE",
                         root / "THIRD_PARTY_NOTICES.md"):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"test")
            for rel in release.STEAMVR_RESOURCES:
                path = resources / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"test")
            with zipfile.ZipFile(module, "w") as archive:
                archive.writestr("module.prop", "test")
            with tarfile.open(frame, "w:gz") as archive:
                info = tarfile.TarInfo("QuestLHSync-frame/lhsyncd")
                info.size = 4
                archive.addfile(info, io.BytesIO(b"test"))
            with patch.multiple(release, HERE=str(root), DRIVER=str(driver), BIN=str(bin_dir),
                                DRIVER_RESOURCES=str(resources), INSTALLER=str(installer),
                                MODULE=str(module), FRAME=str(frame)):
                with contextlib.redirect_stdout(io.StringIO()):
                    release.main()
                (resources / "driver.vrdrivermanifest").write_bytes(b"updated")
                with self.assertRaisesRegex(SystemExit, "missing or outdated"):
                    release.main()
            dest = out / f"release-{release.VERSION.lstrip('v')}"
            version = release.VERSION.lstrip("v")
            with zipfile.ZipFile(dest / f"QuestLHSync-steamvr-{version}.zip") as archive:
                self.assertIn("questlhsync/driver.vrdrivermanifest", archive.namelist())
                self.assertIn("questlhsync/bin/win64/driver_questlhsync.dll", archive.namelist())
            with zipfile.ZipFile(dest / f"QuestLHSync-quest-module-{version}.zip") as archive:
                self.assertEqual(set(archive.namelist()),
                                 {"module.prop", "LICENSE", "THIRD_PARTY_NOTICES.md"})
            with tarfile.open(dest / f"QuestLHSync-frame-module-{version}.tar.gz") as archive:
                self.assertEqual(set(archive.getnames()), {
                    "QuestLHSync-frame/lhsyncd", "QuestLHSync-frame/LICENSE",
                    "QuestLHSync-frame/THIRD_PARTY_NOTICES.md",
                })

    def test_installer_registers_staged_driver(self):
        with tempfile.TemporaryDirectory() as directory:
            driver = Path(directory) / "out" / "steamvr" / "questlhsync"
            binary = driver / "bin" / "win64" / "driver_questlhsync.dll"
            binary.parent.mkdir(parents=True)
            binary.touch()
            with patch.object(install, "DRIVER", str(driver)), \
                 patch.object(install, "steamvr_running", return_value=False), \
                 patch.object(install, "vrpathreg", return_value="vrpathreg"), \
                 patch.object(install.subprocess, "run") as run, \
                 contextlib.redirect_stdout(io.StringIO()):
                install.pc()
                run.assert_called_once_with(["vrpathreg", "adddriver", str(driver)], check=True)


if __name__ == "__main__":
    unittest.main()
