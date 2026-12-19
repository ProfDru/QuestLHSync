"""Packages the QuestLHSync Magisk module: out/QuestLHSync-quest-module-<version>.zip

  lhsyncd       supplied by the Quest Android CMake build
  lhsight.js    src/lhsight.js with src/lhsight.c inlined (Frida CModule), no time limit
  frida-inject  Frida 17.10.0 android-arm64, downloaded once from Frida's GitHub release into frida/ (checked by hash)

"""

import argparse
import hashlib
import lzma
import os
from pathlib import Path
import sys
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
from qlhs_version import VERSION  # noqa: E402

OUT = os.path.join(ROOT, "out")
CODE = 8
# 17.10.0 android-arm64, the build lhsight was developed on. 17.19.0 crashed the sensors HAL on injection (SIGSEGV in
# its bootstrap thread), so test any upgrade before shipping it.
FRIDA_VERSION = "17.10.0"
FRIDA_URL = f"https://github.com/frida/frida/releases/download/{FRIDA_VERSION}/frida-inject-{FRIDA_VERSION}-android-arm64.xz"
FRIDA_SHA256 = "b71f0d1a75e444605ae57cdf80f21256ed056082f559dcecdb72ab8838549fb8"  # the unpacked binary
FRIDA_INJECT = os.path.join(HERE, "frida", f"frida-inject-{FRIDA_VERSION}")


def lf(text):
    return text.replace("\r\n", "\n").encode("utf-8")


def frida_inject():
    if not os.path.exists(FRIDA_INJECT):
        print(f"downloading {FRIDA_URL}")
        data = lzma.decompress(urllib.request.urlopen(FRIDA_URL).read())
        os.makedirs(os.path.dirname(FRIDA_INJECT), exist_ok=True)
        with open(FRIDA_INJECT, "wb") as f:
            f.write(data)
    data = Path(FRIDA_INJECT).read_bytes()
    if hashlib.sha256(data).hexdigest() != FRIDA_SHA256:
        sys.exit(
            f"{FRIDA_INJECT} isn't Frida's {FRIDA_VERSION} release (hash mismatch): delete it and build again"
        )
    return data


def main(daemon, output=None):
    if not os.path.isfile(daemon):
        raise FileNotFoundError(f"Quest daemon not found: {daemon}")
    zpath = output or os.path.join(OUT, f"QuestLHSync-quest-module-{VERSION.lstrip('v')}.zip")
    os.makedirs(os.path.dirname(os.path.abspath(zpath)), exist_ok=True)
    js = Path(HERE, "src", "lhsight.js").read_text(encoding="utf-8")
    c = Path(HERE, "src", "lhsight.c").read_text(encoding="utf-8")
    js = js.replace("@CSRC@", c).replace("@DUR@", "0")
    prop = Path(HERE, "module", "module.prop.in").read_text(encoding="utf-8")
    prop = prop.replace("@VERSION@", VERSION).replace("@CODE@", str(CODE))
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:

        def add(name, data, mode=0o644):
            info = zipfile.ZipInfo(name, date_time=(2026, 10, 3, 0, 0, 0))
            info.external_attr = (0o100000 | mode) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)

        m = os.path.join(HERE, "module")
        for rel in (
            "META-INF/com/google/android/update-binary",
            "META-INF/com/google/android/updater-script",
            "service.sh",
            "customize.sh",
            "uninstall.sh",
        ):
            add(
                rel,
                lf(Path(m, rel).read_text(encoding="utf-8")),
                0o755 if rel.endswith((".sh", "binary")) else 0o644,
            )
        add("module.prop", lf(prop))
        add("lhsight.js", lf(js))
        add("lhsyncd", Path(daemon).read_bytes(), 0o755)
        add("frida-inject", frida_inject(), 0o755)
    print(f"built {zpath} ({os.path.getsize(zpath) / 1e6:.1f} MB)")
    return zpath


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--daemon", required=True, help="path to the CMake-built Quest daemon")
    parser.add_argument("--output", help="destination ZIP path (defaults to out/)")
    args = parser.parse_args()
    sys.exit(0 if main(args.daemon, args.output) else 1)
