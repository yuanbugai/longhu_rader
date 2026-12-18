"""构建跨平台源码包（Windows / macOS / Linux / Docker）。

用法：
    py -3.14 packaging/build_cross_platform.py

输出：
    release/LonghuRadar-CrossPlatform/       解压后的目录
    release/LonghuRadar-CrossPlatform.zip    可分发压缩包
"""

from __future__ import annotations

import shutil
import sqlite3
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "release"
NAME = "LonghuRadar-CrossPlatform"
OUT_DIR = RELEASE / NAME
ZIP_PATH = RELEASE / f"{NAME}.zip"

ROOT_FILES = [
    "app.py",
    "sync_once.py",
    "README.md",
    "Dockerfile",
    "docker-compose.yml",
    ".dockerignore",
    "start.bat",
    "start_lan.bat",
    "start.sh",
    "start-local.sh",
    "start.command",
    "start-local.command",
    "启动龙虎雷达.bat",
    "启动-仅本机.bat",
    "install_daily_task.bat",
    "install_daily_task.ps1",
    "uninstall_daily_task.bat",
    "uninstall_daily_task.ps1",
]

DIRS = ["lhb", "web", "tests", "assets", "docs", "packaging"]
SKIP_NAMES = {
    "__pycache__",
    "_lan_auth_test.db",
    "_lan_auth_test.db-wal",
    "_lan_auth_test.db-shm",
    "access_token.txt",
    "sync_task.log",
    "shot-phone-modal.png",
    "shot-pairing-cli-old.png",
}
DOCS_FILES = [
    "shot-dashboard.png",
    "shot-stock.png",
    "shot-seats.png",
    "shot-records.png",
    "shot-method.png",
    "shot-pairing.png",
    "shot-mobile-lan.png",
    "deepseek_conversation.txt",
    "deepseek_conversation.json",
]


def iter_included() -> list[Path]:
    files: list[Path] = []
    for name in ROOT_FILES:
        path = ROOT / name
        if path.is_file():
            files.append(path)
    for directory in DIRS:
        base = ROOT / directory
        if not base.exists():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            if path.name in SKIP_NAMES or "__pycache__" in path.parts:
                continue
            if path.suffix.lower() in {".pyc", ".pyo"}:
                continue
            if directory == "docs" and path.name not in DOCS_FILES:
                continue
            if directory == "packaging":
                # 打包产物不进入源码包
                if {".zip", ".exe", ".png"} & {path.suffix.lower()}:
                    continue
            files.append(path)
    return files


def copy_crlf(source: Path, target: Path) -> None:
    text = source.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\n", "\r\n")
    target.write_bytes(text.encode("ascii"))


def backup_database(dst: Path) -> None:
    src_db = ROOT / "data" / "lhb_radar.db"
    source = sqlite3.connect(str(src_db))
    target = sqlite3.connect(str(dst))
    try:
        source.backup(target)
    finally:
        target.close()
        source.close()


def main() -> int:
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True)
    (OUT_DIR / "data").mkdir()

    files = iter_included()
    for source in files:
        relative = source.relative_to(ROOT)
        target = OUT_DIR / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.suffix.lower() == ".bat":
            copy_crlf(source, target)
        else:
            shutil.copy2(source, target)

    backup_database(OUT_DIR / "data" / "lhb_radar.db")
    shutil.copy2(ROOT / "data" / "famous_seats.json", OUT_DIR / "data" / "famous_seats.json")

    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(OUT_DIR.rglob("*")):
            if not path.is_file():
                continue
            relative = path.relative_to(OUT_DIR)
            arcname = str(Path(NAME) / relative)
            info = zipfile.ZipInfo.from_file(path, arcname)
            info.compress_type = zipfile.ZIP_DEFLATED
            mode = 0o755 if path.suffix.lower() in {".sh", ".command"} or path.name == "start.sh" else 0o644
            info.external_attr = (0o100000 | mode) << 16
            archive.writestr(info, path.read_bytes())

    size_mb = ZIP_PATH.stat().st_size / (1024 * 1024)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[OK] {ZIP_PATH} ({size_mb:.1f} MB) at {stamp}")
    print(f"[OK] source folder: {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
