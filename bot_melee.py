"""Bot Melee v0 : regles simples + apprentissage des options qui marchent contre toi.
Hors ligne uniquement (VS local). Toi : port 1. Bot : port 2."""
import argparse, json, random, sys
from pathlib import Path
import melee
from melee import Button

DOSSIER = Path(sys.executable if getattr(sys, "frozen", False) else __file__).parent
MEMOIRE = DOSSIER / "memoire_bot.json"
N = (0.5, 0.5)  # stick au neutre


def seq(*etapes):
    """(duree en frames, stick, boutons) -> liste d'une entree par frame."""
    return [(s, b) for duree, s, b in etapes for _ in range(duree)]


def options(d):
    """Actions possibles. d = 1.0 si l'adversaire est a droite, 0.0 sinon."""
    saut = (3, N, [Button.BUTTON_X])
    return {
        "dash_attaque": seq((8, (d, .5), []), (2, (d, .5), [Button.BUTTON_A]), (25, N, [])),
        "choppe": seq((6, (d, .5), []), (2, N, [Button.BUTTON_Z]), (30, N, [])),
        "nair": seq(saut, (3, (d, .5), []), (2, N, [Button.BUTTON_A]), (25, (d, .5), [])),
        "smash_haut": seq((2, (.5, 1), [Button.BUTTON_A]), (35, N, [])),
        "bouclier": seq((20, N, [Button.BUTTON_L]), (4, N, [])),
        "attente": seq((15, N, [])),
    }


class Cerveau:
    """Pour chaque situation, retient le gain moyen de chaque option."""
    def __init__(self):
        self.q = json.loads(MEMOIRE.read_text()) if MEMOIRE.exists() else {}

    def choisir(self, situation, noms):
        t = self.q.setdefault(situation, {})
        if random.random() < 0.15:  # exploration
            return random.choice(noms)
        return max(noms, key=lambda n: (t.get(n, [0, 0])[0], random.random()))

    def noter(self, situation, nom, gain):
        moy, n = self.q.setdefault(situation, {}).get(nom, [0, 0])
        self.q[situation][nom] = [moy + (gain - moy) / (n + 1), n + 1]

    def sauver(self):
        MEMOIRE.write_text(json.dumps(self.q, indent=1))


class Bot:
    def __init__(self):
        self.cerveau, self.file, self.essai = Cerveau(), [], None

    def cloturer(self, moi, lui):
        if not self.essai:
            return
        sit, nom, p_moi, p_lui, s_moi, s_lui = self.essai
        # Une stock vaut bien plus que des degats ; le % repart a 0 apres une mort
        gain = (max(0, lui.percent - p_lui) - max(0, moi.percent - p_moi)
                + 100 * (s_lui - lui.stock) - 100 * (s_moi - moi.stock))
        self.cerveau.noter(sit, nom, float(gain))
        self.essai = None
        self.cerveau.sauver()  # rien n'est perdu si on arrete en plein match

    def jouer(self, moi, lui):
        """Retourne (stick, boutons) pour cette frame."""
        vers_lui = 1.0 if lui.position.x > moi.position.x else 0.0
        if moi.off_stage:  # recuperation : double saut puis up-B vers le centre
            self.file = []
            centre = 1.0 if moi.position.x < 0 else 0.0
            if moi.jumps_left > 0 and moi.speed_y_self < 0:
                return N, [Button.BUTTON_X] if moi.action_frame % 2 else []
            if moi.speed_y_self < 0 and moi.position.y < 0:
                return (.5, 1), [Button.BUTTON_B]
            return (centre, .7), []
        if not self.file:
            self.cloturer(moi, lui)
            dist = abs(lui.position.x - moi.position.x)
            if dist > 35:
                return (vers_lui, .5), []  # on s'approche
            sit = f"{'pres' if dist < 15 else 'moyen'}_{'sol' if lui.on_ground else 'air'}"
            opts = options(vers_lui)
            nom = self.cerveau.choisir(sit, list(opts))
            self.essai = (sit, nom, moi.percent, lui.percent, moi.stock, lui.stock)
            self.file = opts[nom]
        return self.file.pop(0)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--dolphin", required=True, help="dossier de Slippi Dolphin")
    a.add_argument("--iso", required=True, help="ISO Melee NTSC 1.02")
    a.add_argument("--adaptateur", action="store_true", help="tu joues avec un adaptateur GameCube")
    a.add_argument("--perso", default="FOX", choices=[c.name for c in melee.Character])
    a.add_argument("--stage", default="BATTLEFIELD", choices=[x.name for x in melee.Stage])
    args = a.parse_args()
    global MEMOIRE  # une memoire par personnage joue
    MEMOIRE = DOSSIER / f"memoire_{args.perso.lower()}.json"

    console = melee.Console(path=args.dolphin, fullscreen=False)
    bot_pad = melee.Controller(console, port=2)
    type_toi = melee.ControllerType.GCN_ADAPTER if args.adaptateur else melee.ControllerType.STANDARD
    toi_pad = melee.Controller(console, port=1, type=type_toi)
    console.run(iso_path=args.iso)
    if not console.connect():
        raise SystemExit("Connexion a Dolphin impossible.")
    if not bot_pad.connect() or not toi_pad.connect():
        raise SystemExit("Connexion des manettes impossible.")

    bot, menu, en_match = Bot(), melee.MenuHelper(), False
    try:
        while True:
            etat = console.step()
            if etat is None:
                continue
            if etat.menu_state in (melee.Menu.IN_GAME, melee.Menu.SUDDEN_DEATH):
                en_match = True
                moi, lui = etat.players.get(2), etat.players.get(1)
                if not moi or not lui:
                    continue
                stick, boutons = bot.jouer(moi, lui)
                bot_pad.release_all()
                bot_pad.tilt_analog(Button.BUTTON_MAIN, *stick)
                for b in boutons:
                    bot_pad.press_button(b)
            else:
                if en_match:  # fin de match
                    bot.essai, bot.file, en_match = None, [], False
                    bot.cerveau.sauver()
                menu.menu_helper_simple(etat, bot_pad, melee.Character[args.perso],
                                        melee.Stage[args.stage], autostart=False)
    finally:
        bot.cerveau.sauver()
        console.stop()


if __name__ == "__main__":
    main()

