"""Interface du bot Melee. Garde ce fichier a cote de bot_melee.py."""
import json, os, queue, subprocess, sys, threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
from auto_update import check_for_update

GELE = getattr(sys, "frozen", False)  # True dans le .exe
ICI = Path(sys.executable if GELE else __file__).parent
L, H = 122, 74  # taille d'une case
REGLAGES = ICI / "reglages.json"
FOND, CASE, CHOIX, TEXTE, DOUX = "#1d1845", "#322b70", "#ffc933", "#f4f2ff", "#b4aee0"

PERSOS = {"Mario": "MARIO", "Dr. Mario": "DOC", "Luigi": "LUIGI", "Bowser": "BOWSER",
          "Peach": "PEACH", "Yoshi": "YOSHI", "DK": "DK", "Falcon": "CPTFALCON",
          "Ganondorf": "GANONDORF", "Fox": "FOX", "Falco": "FALCO", "Ness": "NESS",
          "Kirby": "KIRBY", "Samus": "SAMUS", "Link": "LINK", "Young Link": "YLINK",
          "Pikachu": "PIKACHU", "Pichu": "PICHU", "Jigglypuff": "JIGGLYPUFF",
          "Mewtwo": "MEWTWO", "Game & Watch": "GAMEANDWATCH", "Marth": "MARTH", "Roy": "ROY"}
STAGES = {"Battlefield": "BATTLEFIELD", "Final Destination": "FINAL_DESTINATION",
          "Dream Land": "DREAMLAND", "Fountain of Dreams": "FOUNTAIN_OF_DREAMS",
          "Pokémon Stadium": "POKEMON_STADIUM", "Yoshi's Story": "YOSHIS_STORY"}


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Bot Melee")
        self.configure(bg=FOND, padx=18, pady=14)
        r = json.loads(REGLAGES.read_text()) if REGLAGES.exists() else {}
        defaut = Path(os.environ.get("APPDATA", "")) / "Slippi Launcher" / "netplay"
        self.dolphin = tk.StringVar(value=r.get("dolphin", str(defaut)))
        self.iso = tk.StringVar(value=r.get("iso", ""))
        self.perso = tk.StringVar(value=r.get("perso", "Fox"))
        self.stage = tk.StringVar(value=r.get("stage", "Battlefield"))
        self.adaptateur = tk.BooleanVar(value=r.get("adaptateur", False))
        self.proc, self.lignes = None, queue.Queue()

        onglets = ttk.Notebook(self)
        onglets.pack(fill="both")
        choix = tk.Frame(onglets, bg=FOND)
        page = tk.Frame(onglets, bg=FOND, padx=12, pady=12)
        onglets.add(choix, text="  Personnage  ")
        onglets.add(page, text="  Match  ")
        self.ecran = tk.Canvas(choix, width=L * 6 + 12, height=H * 4 + 60, bg=FOND,
                               highlightthickness=0, cursor="none")
        self.ecran.pack()
        self.ecran.bind("<Motion>", lambda e: self.bouger(e.x, e.y))
        self.ecran.bind("<Leave>", lambda e: self.ecran.delete("main"))
        self.ecran.bind("<Button-1>", self.cliquer)
        self.dessiner()
        self.page = page
        self.label("Stage", row=2)
        menu = tk.OptionMenu(page, self.stage, *STAGES)
        menu.grid(row=2, column=1, sticky="w")
        self.fichier("Dossier Slippi Dolphin", self.dolphin, 3, filedialog.askdirectory)
        self.fichier("ISO Melee 1.02", self.iso, 4, filedialog.askopenfilename)
        tk.Checkbutton(page, text="Je joue avec un adaptateur GameCube", variable=self.adaptateur,
                       bg=FOND, fg=TEXTE, selectcolor=CASE, activebackground=FOND
                       ).grid(row=5, column=0, columnspan=3, sticky="w", pady=4)

        barre = tk.Frame(page, bg=FOND)
        barre.grid(row=6, column=0, columnspan=3, sticky="w", pady=6)
        self.go = tk.Button(barre, text="Lancer le match", command=self.basculer, bg=CHOIX,
                            font=("Segoe UI", 12, "bold"), padx=16, pady=6)
        self.go.pack(side="left")
        tk.Button(barre, text="Voir ce que le bot a appris", command=self.bilan,
                  padx=10, pady=6).pack(side="left", padx=10)
        self.journal = tk.Text(page, height=9, width=92, bg="#120f2e", fg=DOUX, bd=0)
        self.journal.grid(row=7, column=0, columnspan=3)
        self.ecrire("Toi : port 1. Bot : port 2. Choisis ton perso dans le jeu, hors ligne.")
        self.protocol("WM_DELETE_WINDOW", self.fermer)
        self.after(200, self.suivre)
        self.after(1500, lambda: check_for_update(self))

    def label(self, texte, row, taille=10):
        tk.Label(self.page, text=texte, bg=FOND, fg=TEXTE, font=("Segoe UI", taille, "bold")
                 ).grid(row=row, column=0, sticky="w", pady=3)

    def fichier(self, titre, var, row, dialogue):
        self.label(titre, row)
        tk.Entry(self.page, textvariable=var, width=60).grid(row=row, column=1, sticky="we")
        tk.Button(self.page, text="Choisir", command=lambda: var.set(dialogue() or var.get())
                  ).grid(row=row, column=2, padx=4)

    def dessiner(self):
        c = self.ecran
        c.delete("all")
        for i, nom in enumerate(PERSOS):
            x, y = 6 + (i % 6) * L, 6 + (i // 6) * H
            pris = nom == self.perso.get()
            c.create_rectangle(x + 3, y + 3, x + L - 3, y + H - 3, width=3,
                               fill=CHOIX if pris else CASE, outline=TEXTE if pris else CASE)
            c.create_text(x + L / 2, y + H / 2, text=nom, fill=FOND if pris else TEXTE,
                          font=("Segoe UI", 11, "bold"))
            if pris:  # jeton pose sur le personnage du bot
                c.create_oval(x + L - 36, y - 2, x + L, y + 30, fill="#e5484d", outline=TEXTE, width=2)
                c.create_text(x + L - 18, y + 14, text="BOT", fill="white", font=("Segoe UI", 8, "bold"))
        c.create_text(12, H * 4 + 34, anchor="w", fill=TEXTE, font=("Segoe UI", 14, "bold"),
                      text=f"Le bot joue {self.perso.get()}")

    def bouger(self, x, y):
        """Main gantee qui suit la souris, le bout de l'index sur le pointeur."""
        self.ecran.delete("main")
        points = [0,0, 6,0, 9,4, 9,20, 14,18, 18,21, 23,20, 26,24, 31,24, 34,29,
                  32,42, 27,50, 8,50, -2,38, -10,28, -6,24, -3,25, -3,4]
        places = [v + (x - 3 if i % 2 == 0 else y) for i, v in enumerate(points)]
        self.ecran.create_polygon(places, fill="white", outline="#120f2e", width=2, tags="main")
        self.ecran.create_rectangle(x + 4, y + 50, x + 25, y + 58, fill="#e5484d",
                                    outline="#120f2e", width=2, tags="main")

    def cliquer(self, e):
        col, ligne = (e.x - 6) // L, (e.y - 6) // H
        i = ligne * 6 + col
        if 0 <= col < 6 and 0 <= ligne and i < len(PERSOS):
            self.perso.set(list(PERSOS)[i])
            self.dessiner()
            self.bouger(e.x, e.y)

    def ecrire(self, texte):
        self.journal.insert("end", texte.rstrip() + "\n")
        self.journal.see("end")

    def basculer(self):
        if self.proc:
            return self.arreter()
        if not Path(self.dolphin.get()).exists() or not Path(self.iso.get()).is_file():
            return messagebox.showerror("Bot Melee", "Indique le dossier Slippi Dolphin et le fichier ISO.")
        REGLAGES.write_text(json.dumps({k: getattr(self, k).get() for k in
                            ("dolphin", "iso", "perso", "stage", "adaptateur")}))
        base = [sys.executable, "--bot"] if GELE else [sys.executable, "-u", str(ICI / "bot_melee.py")]
        cmd = base + [
               "--dolphin", self.dolphin.get(), "--iso", self.iso.get(),
               "--perso", PERSOS[self.perso.get()], "--stage", STAGES[self.stage.get()]]
        if self.adaptateur.get():
            cmd.append("--adaptateur")
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     text=True, errors="replace")
        threading.Thread(target=lambda p=self.proc: [self.lignes.put(l) for l in p.stdout],
                         daemon=True).start()
        self.go.config(text="Arrêter")
        self.ecrire(f"Lancement : le bot joue {self.perso.get()}.")

    def arreter(self):
        if self.proc and self.proc.poll() is None:
            if os.name == "nt":  # ferme aussi Dolphin
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.proc.pid)], capture_output=True)
            else:
                self.proc.terminate()

    def suivre(self):
        while not self.lignes.empty():
            self.ecrire(self.lignes.get())
        if self.proc and self.proc.poll() is not None:
            self.ecrire(f"Bot arrêté (code {self.proc.returncode}).")
            self.proc = None
            self.go.config(text="Lancer le match")
        self.after(200, self.suivre)

    def bilan(self):
        f = ICI / f"memoire_{PERSOS[self.perso.get()].lower()}.json"
        if not f.exists():
            return self.ecrire("Rien d'appris avec ce personnage : joue d'abord un match.")
        for situation, options in json.loads(f.read_text()).items():
            self.ecrire(f"[{situation}]")
            for nom, (gain, n) in sorted(options.items(), key=lambda x: -x[1][0]):
                self.ecrire(f"   {nom} : {gain:+.1f} % net en moyenne, {n} essais")

    def fermer(self):
        self.arreter()
        self.destroy()


if __name__ == "__main__":
    if "--bot" in sys.argv:  # le .exe se relance lui-meme pour faire tourner le bot
        sys.argv.remove("--bot")
        import bot_melee
        bot_melee.main()
    else:
        App().mainloop()




