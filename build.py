"""Package only the files Alfred needs, with stable ZIP metadata."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "workflow"
FILES = ("info.plist", "launcher.py", "icon.png")
OUTPUT = ROOT / "dist" / "Cursor-Grok-Build.alfredworkflow"


def build():
    OUTPUT.parent.mkdir(exist_ok=True)
    with ZipFile(OUTPUT, "w") as archive:
        for name in FILES:
            source = SOURCE / name
            if source.is_symlink() or not source.is_file():
                raise ValueError(f"Expected a regular file: {name}")
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, source.read_bytes(), compress_type=ZIP_DEFLATED)
    return OUTPUT


if __name__ == "__main__":
    package = build()
    print(sha256(package.read_bytes()).hexdigest(), package.name)
