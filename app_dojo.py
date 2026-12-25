"""Dojo Melee local avec vérification des mises à jour."""
import sys, threading

if "--bot" in sys.argv:  # le .exe se relance pour faire tourner le bot
    sys.argv.remove("--bot")
    import bot_melee
    bot_melee.main()
else:
    import webview
    import serveur_dojo as s
    from auto_update import check_for_update

    class HoteMiseAJour:
        window = None

        @property
        def proc(self):
            return s.proc

        def after(self, milliseconds, callback):
            timer = threading.Timer(milliseconds / 1000, callback)
            timer.daemon = True
            timer.start()

        def ecrire(self, text):
            s.journal.append(text.rstrip() + "\n")

        def destroy(self):
            if self.window is not None:
                self.window.destroy()

    hote, port = s.HOTE.split(":")
    serveur = s.ThreadingHTTPServer((hote, int(port)), s.Dojo)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    (s.ICI / "portraits").mkdir(exist_ok=True)
    fenetre = webview.create_window("Dojo du bot", f"http://{s.HOTE}", width=1280, height=900)
    hote_update = HoteMiseAJour()
    hote_update.window = fenetre
    hote_update.after(1500, lambda: check_for_update(hote_update))
    try:
        webview.start()
    finally:
        s.arreter()

