"""Packs release files into out/release-<version>/ from the CMake build,
the Quest and Frame packaging scripts, one per device:

  QuestLHSync-steamvr-installer.exe        installs and updates the SteamVR driver (downloads the zip below)
  QuestLHSync-steamvr-<version>.zip        the SteamVR driver folder questlhsync/ (driver, dashboard app, openvr_api.dll)
  QuestLHSync-quest-module-<version>.zip   the Quest's Magisk module
  QuestLHSync-frame-module-<version>.tar.gz  the Steam Frame's package
  QuestLHSync-frame-installer.flatpak      the Steam Frame's installer app, when out/ has one (built on arm64 Linux)

Each package carries LICENSE and THIRD_PARTY_NOTICES.md. Refuses when a build is older than its sources, so a release
never ships stale binaries.
"""

import filecmp
import glob
import io
import os
import shutil
import sys
import tarfile
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
from qlhs_version import VERSION

DRIVER = os.path.join(HERE, "out", "steamvr", "questlhsync")
BIN = os.path.join(DRIVER, "bin", "win64")
DRIVER_RESOURCES = os.path.join(HERE, "packages", "pc", "driver", "steamvr")
STEAMVR_RESOURCES = (
    "driver.vrdrivermanifest",
    "resources/settings/default.vrsettings",
)
INSTALLER = os.path.join(HERE, "out", "QuestLHSync-Installer.exe")
MODULE = os.path.join(
    HERE, "out", f"QuestLHSync-quest-module-{VERSION.lstrip('v')}.zip"
)
FRAME = os.path.join(HERE, "out", f"QuestLHSync-frame-{VERSION}.tar.gz")
NOTICES = ("LICENSE", "THIRD_PARTY_NOTICES.md")


def newest(*dirs, exclude=()):
    t = 0
    for d in dirs:
        for root, subdirs, files in os.walk(os.path.join(HERE, d)):
            subdirs[:] = [
                name for name in subdirs
                if os.path.relpath(os.path.join(root, name), HERE).replace("\\", "/") not in exclude
            ]
            t = max([t] + [os.path.getmtime(os.path.join(root, f)) for f in files])
    return t


def steamvr_zip(out):
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in (
            "driver.vrdrivermanifest",
            "resources/settings/default.vrsettings",
            "bin/win64/driver_questlhsync.dll",
            "bin/win64/QuestLHSync.exe",
            "bin/win64/openvr_api.dll",
        ):
            z.write(os.path.join(DRIVER, rel), "questlhsync/" + rel)
        for f in NOTICES:
            z.write(os.path.join(HERE, f), f)


def module_zip(out):
    with zipfile.ZipFile(MODULE) as src, zipfile.ZipFile(
        out, "w", zipfile.ZIP_DEFLATED
    ) as z:
        for (
            info
        ) in (
            src.infolist()
        ):  # as built: Magisk reads its META-INF and module.prop from it
            z.writestr(info, src.read(info))
        for f in NOTICES:
            z.write(os.path.join(HERE, f), f)


def frame_tar(out):
    with tarfile.open(FRAME, "r:gz") as src, tarfile.open(out, "w:gz") as t:
        for m in src.getmembers():
            t.addfile(m, src.extractfile(m) if m.isfile() else None)
        for f in NOTICES:
            with open(os.path.join(HERE, f), "rb") as fh:
                data = fh.read()
            info = tarfile.TarInfo(f"QuestLHSync-frame/{f}")
            info.size, info.mode, info.mtime = len(data), 0o644, int(time.time())
            t.addfile(info, io.BytesIO(data))


def main():
    checks = [
        (
            os.path.join(BIN, "driver_questlhsync.dll"),
            newest("packages/pc/driver", "packages/pc/common", "third_party",
                   exclude=("packages/pc/driver/steamvr",)),
            "cmake --build --preset windows-release",
        ),
        (
            os.path.join(BIN, "QuestLHSync.exe"),
            newest("packages/pc/overlay", "packages/pc/common", "third_party"),
            "cmake --build --preset windows-release",
        ),
        (
            INSTALLER,
            newest("packages/pc/installer"),
            "cmake --build --preset windows-release --target QuestLHSyncInstaller",
        ),
        (
            MODULE,
            newest("packages/headset_drivers/quest_driver/src",
                   "packages/headset_drivers/quest_driver/module", "packages/headset"),
            "cmake --build --preset windows-release --target package_quest_module",
        ),
        (
            FRAME,
            newest("packages/headset_drivers/steamframe_driver/src",
                   "packages/headset_drivers/steamframe_driver/driver",
                   "packages/headset_drivers/steamframe_driver/package", "packages/headset"),
            "cmake --build --preset windows-release --target package_frame_module",
        ),
    ]
    for path, src, how in checks:
        if not os.path.exists(path) or os.path.getmtime(path) < src:
            sys.exit(
                f"{os.path.relpath(path, HERE)} is missing or older than its sources: run {how}"
            )
    for rel in STEAMVR_RESOURCES:
        source = os.path.join(DRIVER_RESOURCES, rel)
        staged = os.path.join(DRIVER, rel)
        if not os.path.isfile(staged) or not filecmp.cmp(source, staged, shallow=False):
            sys.exit(f"{os.path.relpath(staged, HERE)} is missing or outdated: run cmake --build --preset windows-release")
    ver = VERSION.lstrip("v")
    dest = os.path.join(HERE, "out", f"release-{ver}")
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest)
    shutil.copy2(INSTALLER, os.path.join(dest, "QuestLHSync-steamvr-installer.exe"))
    steamvr_zip(os.path.join(dest, f"QuestLHSync-steamvr-{ver}.zip"))
    module_zip(os.path.join(dest, f"QuestLHSync-quest-module-{ver}.zip"))
    frame_tar(os.path.join(dest, f"QuestLHSync-frame-module-{ver}.tar.gz"))
    flatpaks = sorted(
        glob.glob(os.path.join(HERE, "out", "QuestLHSync-frame-installer*.flatpak")),
        key=os.path.getmtime,
    )
    if flatpaks:
        shutil.copy2(
            flatpaks[-1], os.path.join(dest, "QuestLHSync-frame-installer.flatpak")
        )
    for f in sorted(os.listdir(dest)):
        print(f"  {f}  ({os.path.getsize(os.path.join(dest, f)) / 1e6:.1f} MB)")
    if not flatpaks:
        print(
            "  (no out/QuestLHSync-frame-installer*.flatpak: attach the Frame's installer app on its own)"
        )
    print(f"built {dest}")


if __name__ == "__main__":
    main()
