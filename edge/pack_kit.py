"""Reproduce the public parts-kit.zip from the pinned offline directory."""
import hashlib
import io
import json
import os
import stat
import zipfile
from pathlib import Path

OFFLINE = Path(__file__).resolve().parents[1] / "offline"
RELEASE_SHA256 = os.environ.get(
    "PARTS_KIT_RELEASE_SHA256",
    "0f165efbb6fca889e42ced074d5c104bbd8201685e2cd9047821421ce598565e",
)


def archive(root=OFFLINE):
    if not stat.S_ISDIR(root.lstat().st_mode):
        raise ValueError("expected offline directory")
    files = {}
    for path in sorted(root.iterdir()):
        if not stat.S_ISREG(path.lstat().st_mode):
            raise ValueError(f"expected regular file: {path.name}")
        files[path.name] = path.read_bytes()
    manifest = files.get("release.json", b"")
    if hashlib.sha256(manifest).hexdigest() != RELEASE_SHA256:
        raise ValueError("offline release hash mismatch")
    rows = json.loads(manifest)["files"]
    if len(files) != 13 or len(rows) != 12 or set(files) != {"release.json", *(r["file"] for r in rows)}:
        raise ValueError("offline file list mismatch")
    for row in rows:
        data = files[row["file"]]
        if len(data) != row["bytes"] or hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise ValueError(f"offline file mismatch: {row['file']}")

    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as bundle:
        for name, data in files.items():
            entry = zipfile.ZipInfo("offline/" + name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            bundle.writestr(entry, data, compress_type=zipfile.ZIP_STORED)
    return output.getvalue()


if __name__ == "__main__":
    payload = archive()
    with open("parts-kit.zip", "xb") as target:
        target.write(payload)
    print("parts-kit.zip", len(payload), hashlib.sha256(payload).hexdigest())
