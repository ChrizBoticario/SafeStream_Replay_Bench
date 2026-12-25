"""Build the portable Windows release from an installed dependency lock."""

import argparse
from importlib import metadata
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile


CODES = Path(__file__).resolve().parent
PROJECT = CODES.parent
RELEASE = "SafeStream_Replay_Bench-1.0.0-windows-x64.zip"


def write_notices(path):
    license_path = Path(sys.base_prefix) / "LICENSE.txt"
    if not license_path.is_file():
        raise RuntimeError(f"Python runtime license is missing at {license_path}")
    blocks = [f"Python {platform.python_version()}\n{license_path.read_text(encoding='utf-8')}"]
    expected = {}
    for entry in (CODES / "requirements.lock").read_text(encoding="utf-8").splitlines():
        match = re.match(r"^([\w.-]+)==([^\s\\]+)", entry)
        if match:
            expected[match[1]] = match[2]
    if not expected:
        raise RuntimeError("The Windows dependency lock is empty")
    for name, version in sorted(expected.items()):
        distribution = metadata.distribution(name)
        if distribution.version != version:
            raise RuntimeError(f"{name} {distribution.version} differs from locked {version}")
        licenses = [
            file for file in distribution.files or ()
            if ".dist-info" in str(file)
            and file.name.casefold().startswith(("license", "copying", "notice", "licence"))
            and distribution.locate_file(file).is_file()
        ]
        if not licenses:
            raise RuntimeError(f"Third-party notice is missing for {name} {version}")
        texts = [
            f"{file.name}\n{distribution.locate_file(file).read_text(encoding='utf-8-sig')}"
            for file in sorted(licenses)
        ]
        blocks.append(f"{name} {version}\n" + "\n\n".join(texts))
    path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def build():
    if sys.platform != "win32" or platform.machine().upper() not in {"AMD64", "X86_64"}:
        raise RuntimeError("Use Windows x64 to build this release")
    if sys.version_info[:2] != (3, 14) or sys.maxsize < 2**32:
        raise RuntimeError("Use CPython 3.14 x64 to build this release")
    output = PROJECT / "Assets" / "Packages"
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".release-", dir=output) as temporary:
        work = Path(temporary)
        notices = work / "THIRD_PARTY_NOTICES.txt"
        write_notices(notices)
        subprocess.run(
            [
                sys.executable, "-m", "PyInstaller", "--noconfirm", "--onedir", "--noupx",
                "--name", "SafeStreamReplayBench", "--distpath", str(work / "dist"),
                "--workpath", str(work / "build"), "--specpath", str(work),
                str(CODES / "safestream_replay.py"),
            ],
            cwd=CODES,
            check=True,
        )
        bundle = work / "dist" / "SafeStreamReplayBench"
        shutil.copy2(PROJECT / "README.md", bundle)
        (bundle / "Documentation").mkdir()
        shutil.copy2(PROJECT / "Documentation" / "Usage.md", bundle / "Documentation")
        shutil.copy2(notices, bundle)
        archive = work / RELEASE
        with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=6) as zip_file:
            for file in sorted(bundle.rglob("*")):
                if file.is_file():
                    zip_file.write(file, file.relative_to(bundle))
        archive.replace(output / RELEASE)
    return output / RELEASE


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        print(build())
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Build failed: {error}\n")
