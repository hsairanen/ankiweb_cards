import sys
import sysconfig
import shutil
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED


ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"

VERSION = "0.1.0"
ADDON_NAME = "ankiweb_cards"

FOLDERS = [
    "application",
    "controller",
    "infrastructure",
    "ui",
]

FILES = [
    "__init__.py",
    "app_factory.py",
    "config.json",
    "manifest.json",
]


def build():

    # Verify the build environment
    if sys.version_info[:2] != (3, 13):
        raise RuntimeError("Python 3.13 is required.")

    if sysconfig.get_platform() != "win-amd64":
        raise RuntimeError("Windows x64 is required.")

    DIST.mkdir(exist_ok=True)

    output = DIST / f"{ADDON_NAME}-{VERSION}.ankiaddon"

    with tempfile.TemporaryDirectory() as temp_dir:

        build_dir = Path(temp_dir)
        vendor_dir = build_dir / "vendor"

        # Install dependencies
        print("Installing dependencies...")

        subprocess.run(
            [
                sys.executable,
                "-m", "pip", "install",
                "--requirement", str(ROOT / "requirements.txt"),
                "--target", str(vendor_dir),
                "--only-binary=:all:",
                "--no-compile",
            ],
            check=True,
        )

        # Copy application folders
        print("Copying source code...")

        for folder in FOLDERS:
            shutil.copytree(
                ROOT / folder,
                build_dir / folder,
                ignore=shutil.ignore_patterns(
                    "__pycache__", "*.pyc"
                ),
            )

        # Copy root files
        for file in FILES:
            shutil.copy2(ROOT / file, build_dir / file)

        # Create installation package
        print("Creating add-on package...")

        with ZipFile(output, "w", ZIP_DEFLATED) as archive:
            for file in build_dir.rglob("*"):
                if file.is_file():
                    archive.write(
                        file,
                        file.relative_to(build_dir)
                    )

    print(f"Build completed: {output}")


if __name__ == "__main__":
    build()