"""Packages QuestLHSync for the Steam Frame.

Packages the daemon, driver, and other necessary files into a tar.gz archive.
"""

import argparse
import io
import os
from pathlib import Path
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
from qlhs_version import VERSION  # noqa: E402

OUT = os.path.join(ROOT, "out")
PACKAGE = os.path.join(OUT, f"QuestLHSync-frame-{VERSION}.tar.gz")

def main(daemon, driver, output=None):
    for label, path in (("Frame daemon", daemon), ("Frame driver", driver)):
        if not os.path.isfile(path):
            raise FileNotFoundError(f"{label} not found: {path}")
    output = output or PACKAGE
    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
    with tarfile.open(output, "w:gz") as t:

        def add(name, path, mode):
            data = Path(path).read_bytes()
            if not name.endswith((".so", "lhsyncd")):
                data = data.replace(b"\r\n", b"\n")
            info = tarfile.TarInfo(f"QuestLHSync-frame/{name}")
            info.size, info.mode, info.mtime = len(data), mode, 1790985600  # 2026-10-03
            t.addfile(info, io.BytesIO(data))

        add("lhsyncd", daemon, 0o755)
        add(
            "questlhsync_frame/driver.vrdrivermanifest",
            os.path.join(HERE, "driver", "driver.vrdrivermanifest"),
            0o644,
        )
        add(
            "questlhsync_frame/bin/linuxarm64/driver_questlhsync_frame.so",
            driver,
            0o755,
        )
        for f, mode in (
            ("install.sh", 0o755),
            ("uninstall.sh", 0o755),
            ("questlhsync.service", 0o644),
        ):
            add(f, os.path.join(HERE, "package", f), mode)
    print(f"built {output} ({os.path.getsize(output) / 1e3:.0f} KB)")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--daemon", required=True, help="path to the CMake-built Frame daemon")
    parser.add_argument("--driver", required=True, help="path to the CMake-built Frame driver")
    parser.add_argument("--output", help="destination archive path (defaults to out/)")
    args = parser.parse_args()
    main(args.daemon, args.driver, args.output)
