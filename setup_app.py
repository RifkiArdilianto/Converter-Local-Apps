"""One-command setup, custom branding, EXE builder, and Start Menu installer for developers."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "app.config.json"
VENV_DIR = ROOT / ".venv"


def run(cmd: list[str]) -> None:
    print(f"> {' '.join(cmd)}")
    subprocess.run(cmd, check=True, cwd=str(ROOT))


def main() -> None:
    print("====================================================")
    print("  SETUP & BUILD // OFFLINE DOCUMENT CONVERTER")
    print("====================================================")

    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    cur_name = cfg.get("app_name", "ARDTZYY CONVERTER")
    cur_exe = cfg.get("exe_name", "ARDTZYY-Converter")

    new_name = input(f"Nama aplikasi [{cur_name}]: ").strip()
    if new_name:
        cfg["app_name"] = new_name
        cfg["exe_name"] = "".join(c if c.isalnum() or c in "-_" else "-" for c in new_name).strip("-") or "Document-Converter"

    logo_input = input(f"Path logo baru PNG/JPG (Enter untuk tetap '{cfg.get('logo_file')}'): ").strip().strip('"')
    if logo_input and Path(logo_input).exists():
        cfg["logo_file"] = logo_input

    CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    # 1. Create venv if missing
    if not VENV_DIR.exists():
        print("\n[1/4] Membuat virtual environment (.venv)...")
        run([sys.executable, "-m", "venv", str(VENV_DIR)])

    py = str(VENV_DIR / "Scripts" / "python.exe")
    pip = str(VENV_DIR / "Scripts" / "pip.exe")

    # 2. Install dependencies
    print("\n[2/4] Menginstal dependencies...")
    run([pip, "install", "-r", "requirements.txt", "pyinstaller"])

    # 3. Prepare logo PNG & ICO
    print("\n[3/4] Menyiapkan ikon logo...")
    logo_src = Path(cfg["logo_file"])
    if not logo_src.is_absolute():
        logo_src = ROOT / logo_src
    run([
        py, "-c",
        "from PIL import Image; "
        f"im = Image.open(r'{str(logo_src)}').convert('RGBA'); "
        "im.save('app/static/logo.png', format='PNG'); "
        "im.resize((256,256), Image.Resampling.LANCZOS).save('app/static/logo.ico', format='ICO', "
        "sizes=[(256,256),(128,128),(64,64),(48,48),(32,32),(16,16)])"
    ])

    # 4. Build EXE
    exe_name = cfg["exe_name"]
    print(f"\n[4/4] Mem-build dist\\{exe_name}.exe ...")
    run([
        str(VENV_DIR / "Scripts" / "pyinstaller.exe"),
        "--noconfirm", "--onefile",
        "--name", exe_name,
        "--icon", "app/static/logo.ico",
        "--add-data", "app/static;app/static",
        "--add-data", "app.config.json;.",
        "--hidden-import", "uvicorn.logging",
        "--hidden-import", "uvicorn.loops.auto",
        "--hidden-import", "uvicorn.protocols.http.auto",
        "--hidden-import", "uvicorn.lifespan.on",
        "--hidden-import", "fitz",
        "--hidden-import", "pdf2docx",
        "--hidden-import", "docx",
        "--hidden-import", "reportlab",
        "--hidden-import", "pptx",
        "--hidden-import", "openpyxl",
        "run_app.py",
    ])

    # 5. Register Start Menu shortcut
    appdata = os.environ.get("APPDATA", "")
    if appdata:
        exe_path = ROOT / "dist" / f"{exe_name}.exe"
        ico_path = ROOT / "app" / "static" / "logo.ico"
        lnk_path = Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / f"{cfg['app_name']}.lnk"
        ps = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$lnk = $ws.CreateShortcut('{str(lnk_path)}'); "
            f"$lnk.TargetPath = '{str(exe_path)}'; "
            f"$lnk.WorkingDirectory = '{str(exe_path.parent)}'; "
            f"$lnk.IconLocation = '{str(ico_path)}'; "
            f"$lnk.Save()"
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=False)
        print(f"\n[SELESAI] Shortcut ditambahkan ke Start Menu: {lnk_path}")

    print(f"\nFile EXE siap digunakan di: dist\\{exe_name}.exe")


if __name__ == "__main__":
    main()
