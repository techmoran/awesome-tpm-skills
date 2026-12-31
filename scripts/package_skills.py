#!/usr/bin/env python3
"""Generate and verify single-skill ZIP archives for manual installation."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist"
OUT.mkdir(exist_ok=True)
for skill in sorted((ROOT / "skills").iterdir()):
    if not skill.is_dir() or not (skill / "SKILL.md").is_file():
        continue
    archive = OUT / (skill.name + ".zip")
    wanted = {f.relative_to(skill.parent).as_posix(): f for f in skill.rglob("*") if f.is_file() and "__pycache__" not in f.parts and f.suffix != ".pyc"}
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as z:
        for name, file in sorted(wanted.items()):
            z.write(file, name)
        # Preserve applicable license text when redistributing each standalone skill.
        z.write(ROOT / "LICENSE", skill.name + "/LICENSE")
    with ZipFile(archive) as z:
        assert z.testzip() is None, f"Corrupt archive {archive.name}"
        assert set(z.namelist()) == set(wanted) | {skill.name + "/LICENSE"}
        for name, file in wanted.items():
            assert z.read(name) == file.read_bytes()
    print(f"Verified {archive.relative_to(ROOT)}")
