"""Stage only the modules the Lambda needs. Run from repository root."""
from pathlib import Path
from shutil import copyfile

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "cloud/build"


def stage():
    files = ["app.py", "cloud/__init__.py", "cloud/backend.py"]
    files.extend("forestqa/" + name + ".py" for name in (
        "__init__", "approval", "audit_log", "business_rules", "comparison",
        "developer", "oracle", "validation"))
    if TARGET.is_symlink():
        raise ValueError("Unexpected build symlink")
    if TARGET.exists():
        for path in TARGET.rglob("*"):
            if path.is_symlink() or (path.is_file() and path.relative_to(TARGET).as_posix() not in files):
                raise ValueError(f"Unexpected build artifact: {path}")
    for name in files:
        dest = TARGET / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        copyfile(ROOT / name, dest)


if __name__ == "__main__":
    stage()
