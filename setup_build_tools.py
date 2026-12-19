"""Install build toolchains used by the package_release CMake target."""

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parent
NDK_VERSION = "27.2.12479018"
NDK_REPOSITORY = "https://dl.google.com/android/repository/repository2-1.xml"
NDK_ARCHIVE_BASE = "https://dl.google.com/android/repository/"
ZIG_INDEX = "https://ziglang.org/download/index.json"


def download(url, destination, algorithm, expected_hash):
    digest = hashlib.new(algorithm)
    with urllib.request.urlopen(url, timeout=60) as response, open(
        destination, "wb"
    ) as output:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            output.write(chunk)
            digest.update(chunk)
    actual_hash = digest.hexdigest()
    if actual_hash.lower() != expected_hash.lower():
        raise SystemExit(
            f"checksum mismatch downloading {url}: expected {expected_hash}, got {actual_hash}"
        )


def has_ndk(path):
    return (
        path
        / "toolchains"
        / "llvm"
        / "prebuilt"
        / "windows-x86_64"
        / "bin"
        / "clang.exe"
    ).is_file()


def ndk_target():
    explicit = os.environ.get("ANDROID_NDK_HOME") or os.environ.get("ANDROID_NDK_ROOT")
    if explicit:
        return Path(explicit)
    sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    if not sdk:
        sdk = Path(os.environ.get("LOCALAPPDATA", "")) / "Android" / "Sdk"
    else:
        sdk = Path(sdk)
    return Path(sdk) / "ndk" / NDK_VERSION


def ndk_archive():
    with urllib.request.urlopen(NDK_REPOSITORY, timeout=60) as response:
        metadata = ET.parse(response).getroot()
    for package in metadata.iter("remotePackage"):
        if package.get("path") != f"ndk;{NDK_VERSION}":
            continue
        for archive in package.findall("./archives/archive"):
            if archive.findtext("host-os") != "windows":
                continue
            complete = archive.find("complete")
            if complete is None:
                break
            checksum = complete.findtext("checksum")
            filename = complete.findtext("url")
            if not checksum or not filename:
                break
            return urllib.parse.urljoin(NDK_ARCHIVE_BASE, filename), checksum
    raise SystemExit(
        f"Android NDK {NDK_VERSION} not found in Google's package metadata"
    )


def archive_root(archive):
    roots = set()
    for name in archive.namelist():
        normalized = name.replace("\\", "/")
        path = PurePosixPath(normalized)
        if (
            path.is_absolute()
            or ".." in path.parts
            or any(":" in part for part in path.parts)
        ):
            raise SystemExit("toolchain archive contains an unsafe path")
        if path.parts:
            roots.add(path.parts[0])
    if len(roots) != 1:
        raise SystemExit("toolchain archive has an unexpected directory layout")
    return next(iter(roots))


def install_ndk():
    target = ndk_target()
    if has_ndk(target):
        print(f"Android NDK already available: {target}")
        return
    if not (os.environ.get("ANDROID_NDK_HOME") or os.environ.get("ANDROID_NDK_ROOT")):
        sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
        if not sdk:
            sdk = Path(os.environ.get("LOCALAPPDATA", "")) / "Android" / "Sdk"
        for candidate in sorted((Path(sdk) / "ndk").glob("*"), reverse=True):
            if has_ndk(candidate):
                print(f"Android NDK already available: {candidate}")
                return
    if target.exists():
        raise SystemExit(f"NDK install path exists but is incomplete: {target}")

    url, checksum = ndk_archive()
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(
        tempfile.mkdtemp(prefix="questlhsync-ndk-", dir=str(target.parent))
    )
    try:
        package = temporary / "ndk.zip"
        extraction = temporary / "extract"
        extraction.mkdir()
        print(f"Downloading Android NDK {NDK_VERSION}")
        download(url, package, "sha1", checksum)
        with zipfile.ZipFile(package) as archive:
            root = archive_root(archive)
            archive.extractall(extraction)
        extracted = extraction / root
        if not has_ndk(extracted):
            raise SystemExit("downloaded NDK archive is missing clang.exe")
        target.parent.mkdir(parents=True, exist_ok=True)
        extracted.replace(target)
    except (OSError, urllib.error.URLError, zipfile.BadZipFile) as exc:
        raise SystemExit(f"could not install Android NDK: {exc}") from exc
    finally:
        shutil.rmtree(temporary, ignore_errors=True)
    print(f"Installed Android NDK: {target}")


def zig_release():
    with urllib.request.urlopen(ZIG_INDEX, timeout=60) as response:
        releases = json.load(response)
    versions = []
    for version, release in releases.items():
        if not re.fullmatch(r"\d+\.\d+\.\d+", version):
            continue
        package = release.get("x86_64-windows")
        if package and package.get("tarball") and package.get("shasum"):
            versions.append(
                (tuple(int(part) for part in version.split(".")), version, package)
            )
    if not versions:
        raise SystemExit("could not find a stable Windows Zig release")
    _, version, package = max(versions)
    if not package["tarball"].lower().endswith(".zip"):
        raise SystemExit(f"unsupported Zig archive format: {package['tarball']}")
    return version, package["tarball"], package["shasum"]


def install_zig():
    configured = os.environ.get("ZIG")
    if configured:
        executable = shutil.which(configured) or (
            configured if Path(configured).is_file() else None
        )
        if not executable:
            raise SystemExit(
                f"ZIG is set but does not point to an executable: {configured}"
            )
        print(f"Zig already available: {executable}")
        return
    system_zig = shutil.which("zig")
    if system_zig:
        print(f"Zig already available: {system_zig}")
        return

    target = ROOT / ".tools" / "zig"
    executable = target / "zig.exe"
    if executable.is_file():
        print(f"Zig already available: {executable}")
        return
    if target.exists():
        raise SystemExit(f"Zig install path exists but is incomplete: {target}")

    version, url, checksum = zig_release()
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix="zig-", dir=str(target.parent)))
    created_target = False
    installed = False
    try:
        package = temporary / "zig.zip"
        print(f"Downloading Zig {version}")
        download(url, package, "sha256", checksum)
        with zipfile.ZipFile(package) as archive:
            root = archive_root(archive)
            target.mkdir()
            created_target = True
            for entry in archive.infolist():
                parts = PurePosixPath(entry.filename.replace("\\", "/")).parts
                if not parts or parts[0] != root or len(parts) == 1:
                    continue
                destination = target.joinpath(*parts[1:])
                if entry.is_dir():
                    destination.mkdir(parents=True, exist_ok=True)
                else:
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(entry) as source, destination.open(
                        "wb"
                    ) as output:
                        shutil.copyfileobj(source, output)
        if not executable.is_file():
            raise SystemExit("downloaded Zig archive is missing zig.exe")
        installed = True
    except (OSError, urllib.error.URLError, zipfile.BadZipFile) as exc:
        raise SystemExit(f"could not install Zig: {exc}") from exc
    finally:
        if created_target and not installed:
            shutil.rmtree(target)
        shutil.rmtree(temporary, ignore_errors=True)
    print(f"Installed Zig {version}: {executable}")


def main():
    if platform.system() != "Windows":
        raise SystemExit("build tool setup currently supports Windows only")
    install_ndk()
    install_zig()


if __name__ == "__main__":
    main()
