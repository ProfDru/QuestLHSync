"""Read the shared release version used by builds and installers."""

from pathlib import Path
import re


def read_version(header):
    match = re.search(r'#define QLHS_RELEASE "([^"]+)"', Path(header).read_text(encoding="utf-8"))
    if not match:
        raise ValueError(f"QLHS_RELEASE not found in {header}")
    return "v" + match.group(1)


VERSION = read_version(Path(__file__).resolve().parent / "packages" / "pc" / "qlhs_status" / "qlhs_status.h")
