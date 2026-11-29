# Этап 7, задача 2: сборка сдаваемой копии проекта в ZIP по общему перечню.
# Без .venv, __pycache__, настроек редактора, .git и личного API-ключа.
# Запуск:  python -m tools.pack      -> dist/team_1_rag.zip
import re
import sys
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DIST_DIR = BASE_DIR / "dist"
ZIP_NAME = "team_1_rag.zip"

REQUIRED = [
    "main.py",
    "source/source.txt",
    "database/database.txt",
    "requirements.txt",
    "README.md",
    "report.md",
    "team_log.txt",
]
EXCLUDED_DIRS = {".venv", "venv", "env", "__pycache__", ".idea", ".vscode", ".git", "dist"}
EXCLUDED_FILES = {".DS_Store", ".env"}
TEXT_SUFFIXES = {".py", ".txt", ".md", ".cfg", ".toml", ".json", ".env"}
KEY_PATTERN = re.compile(r"AIza[0-9A-Za-z_\-]{20,}")


def collect_files():
    files = []
    for path in sorted(BASE_DIR.rglob("*")):
        relative = path.relative_to(BASE_DIR)
        if any(part in EXCLUDED_DIRS for part in relative.parts):
            continue
        if path.is_file() and path.name not in EXCLUDED_FILES and path.suffix != ".pyc":
            files.append(relative)
    return files


def main():
    missing = [name for name in REQUIRED if not (BASE_DIR / name).exists()]
    if missing:
        print("Не хватает файлов для сдачи:", ", ".join(missing))
        return 1

    files = collect_files()
    leaks = []
    for relative in files:
        if relative.suffix in TEXT_SUFFIXES:
            text = (BASE_DIR / relative).read_text(encoding="utf-8", errors="ignore")
            if KEY_PATTERN.search(text):
                leaks.append(str(relative))
    if leaks:
        print("Похоже на API-ключ в файлах:", ", ".join(leaks))
        print("Удалите ключ и повторите сборку.")
        return 1

    DIST_DIR.mkdir(exist_ok=True)
    target = DIST_DIR / ZIP_NAME
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for relative in files:
            archive.write(BASE_DIR / relative, Path("team_1_rag") / relative)

    print(f"Готово: {target} ({len(files)} файлов)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
