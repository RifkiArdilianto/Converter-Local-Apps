"""Standalone launcher for ARDTZYY CONVERTER // Offline Document Converter."""

from __future__ import annotations

import socket
import threading
import time
import urllib.request
import webbrowser

import uvicorn

from app.main import app


def find_free_port(start_port: int = 8000) -> int:
    for port in range(start_port, start_port + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    return start_port


def open_browser_when_ready(port: int) -> None:
    url = f"http://127.0.0.1:{port}"
    health_url = f"{url}/api/health"
    for _ in range(60):
        try:
            with urllib.request.urlopen(health_url, timeout=1) as resp:
                if resp.status == 200:
                    webbrowser.open(url)
                    return
        except Exception:
            time.sleep(0.25)


def main() -> None:
    port = find_free_port(8000)
    print("====================================================")
    print("  ARDTZYY CONVERTER // OFFLINE DOCUMENT CONVERTER")
    print("  100% Lokal & Offline — Tidak butuh internet")
    print(f"  Alamat : http://127.0.0.1:{port}")
    print("  Jangan tutup jendela ini selama memakai aplikasi.")
    print("====================================================")

    threading.Thread(target=open_browser_when_ready, args=(port,), daemon=True).start()
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


if __name__ == "__main__":
    main()
