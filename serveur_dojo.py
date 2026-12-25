"""Sert dojo.html sur ce PC uniquement et pilote bot_melee.py."""
import collections, json, os, subprocess, sys, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

GELE = getattr(sys, "frozen", False)  # True dans le .exe
ICI = Path(sys.executable if GELE else __file__).resolve().parent
PAGE = Path(getattr(sys, "_MEIPASS", ICI)) / "dojo.html"
HOTE = "127.0.0.1:8765"
REGLAGES = ICI / "reglages_dojo.json"
journal = collections.deque(maxlen=100)
proc = None


def reglages():
    if REGLAGES.exists():
        return json.loads(REGLAGES.read_text(encoding="utf-8"))
    base = Path(os.environ.get("APPDATA", "")) / "Slippi Launcher"
    r = {"dolphin": str(base / "netplay"), "iso": ""}
    try:
        r["iso"] = json.loads((base / "Settings").read_text(encoding="utf-8"))["settings"]["isoPath"] or ""
    except (OSError, KeyError, ValueError, TypeError):
        pass
    return r


def arreter():
    if proc and proc.poll() is None:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
        else:
            proc.terminate()


class Dojo(BaseHTTPRequestHandler):
    def repondre(self, code, corps, genre="application/json"):
        data = corps if isinstance(corps, bytes) else json.dumps(corps).encode()
        self.send_response(code)
        self.send_header("Content-Type", genre + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host") != HOTE:
            return self.repondre(403, {"erreur": "refusé"})
        chemin, _, requete = self.path.partition("?")
        if chemin == "/":
            return self.repondre(200, PAGE.read_bytes(), "text/html")
        if chemin.startswith("/portraits/"):
            image = ICI / "portraits" / Path(chemin).name
            if image.suffix == ".png" and image.is_file():
                return self.repondre(200, image.read_bytes(), "image/png")
        if chemin == "/api/reglages":
            return self.repondre(200, reglages())
        if chemin == "/api/etat":
            perso = "".join(c for c in requete.removeprefix("perso=") if c.isalpha()).lower()
            f = ICI / f"memoire_{perso}.json"
            try:
                appris = json.loads(f.read_text()) if f.exists() else {}
            except ValueError:  # fichier en cours d'ecriture
                appris = {}
            return self.repondre(200, {"actif": bool(proc and proc.poll() is None),
                                       "journal": list(journal), "appris": appris})
        self.repondre(404, {"erreur": "inconnu"})

    def do_POST(self):
        global proc
        # Empeche un site web quelconque de piloter ton PC
        if self.headers.get("Host") != HOTE or self.headers.get("Content-Type") != "application/json":
            return self.repondre(403, {"erreur": "refusé"})
        r = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        if self.path == "/api/arreter":
            arreter()
            return self.repondre(200, {})
        if not Path(r["dolphin"]).exists() or not Path(r["iso"]).is_file():
            return self.repondre(400, {"erreur": "Dossier Dolphin ou fichier ISO introuvable."})
        arreter()
        REGLAGES.write_text(json.dumps(r), encoding="utf-8")
        base = [sys.executable, "--bot"] if GELE else [sys.executable, "-u", str(ICI / "bot_melee.py")]
        cmd = base + ["--dolphin", r["dolphin"],
               "--iso", r["iso"], "--perso", r["perso"], "--stage", r["stage"]]
        if r["adaptateur"]:
            cmd.append("--adaptateur")
        journal.clear()
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, errors="replace")
        threading.Thread(target=lambda p=proc: journal.extend(p.stdout), daemon=True).start()
        self.repondre(200, {})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    serveur = ThreadingHTTPServer(tuple([HOTE.split(":")[0], int(HOTE.split(":")[1])]), Dojo)
    webbrowser.open(f"http://{HOTE}")
    try:
        serveur.serve_forever()
    finally:
        arreter()

