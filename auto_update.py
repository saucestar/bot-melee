"""Téléchargement automatique du dernier exécutable publié sur GitHub."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
import threading
import urllib.request
from pathlib import Path

REPO = "saucestar/bot-melee"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
USER_AGENT = "BotMelee-AutoUpdater/1"


def _read(url: str, timeout: int = 20) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def _asset(release: dict, name: str) -> dict | None:
    return next((item for item in release.get("assets", []) if item.get("name") == name), None)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _schedule_replace(app, new_file: Path, destination: Path) -> None:
    """Remplace l'exe après sa fermeture, puis le relance sans fenêtre console."""
    script = destination.with_name("bot-melee-update.cmd")
    pid = os.getpid()
    script.write_text(
        "@echo off\r\n"
        f":wait{os.linesep}"
        f'tasklist /FI "PID eq {pid}" 2>NUL | find "{pid}" >NUL\r\n'
        "if not errorlevel 1 (timeout /t 1 /nobreak >NUL & goto wait)\r\n"
        f'copy /Y "{new_file}" "{destination}" >NUL\r\n'
        f'del "{new_file}"\r\n'
        f'start "" "{destination}"\r\n'
        'del "%~f0"\r\n',
        encoding="utf-8",
    )
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    subprocess.Popen(["cmd.exe", "/c", "start", "", "/min", str(script)], creationflags=flags)
    app.after(0, lambda: app.ecrire("Mise à jour vérifiée. Redémarrage de l’application…"))
    app.after(300, app.destroy)


def check_for_update(app) -> None:
    """Vérifie le dernier release en arrière-plan et remplace l'exe si différent."""
    if not getattr(__import__("sys"), "frozen", False):
        return

    executable = Path(__import__("sys").executable).resolve()

    def worker() -> None:
        try:
            release = json.loads(_read(API).decode("utf-8"))
            binary = _asset(release, "BotMelee.exe")
            checksum_asset = _asset(release, "BotMelee.exe.sha256")
            if not binary or not checksum_asset:
                raise ValueError("La release ne contient pas l’exécutable et son checksum.")

            expected = _read(checksum_asset["browser_download_url"]).decode("ascii").split()[0].lower()
            digest = _sha256(executable)
            if digest == expected:
                return

            fd, temporary_name = tempfile.mkstemp(prefix="bot-melee-", suffix=".exe", dir=executable.parent)
            os.close(fd)
            temporary = Path(temporary_name)
            temporary.write_bytes(_read(binary["browser_download_url"], timeout=120))
            actual = _sha256(temporary)
            if actual != expected:
                temporary.unlink(missing_ok=True)
                raise ValueError("Le checksum de l’exécutable téléchargé ne correspond pas.")
            def replace_when_idle() -> None:
                process = getattr(app, "proc", None)
                if process is not None and process.poll() is None:
                    app.after(1000, replace_when_idle)
                    return
                _schedule_replace(app, temporary, executable)

            app.after(0, replace_when_idle)
        except Exception as error:
            app.after(0, lambda detail=str(error): app.ecrire(f"Auto‑update indisponible : {detail}"))

    threading.Thread(target=worker, name="bot-melee-update-check", daemon=True).start()

