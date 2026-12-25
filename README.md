# Bot Melee

Application hors ligne de sparring local pour Super Smash Bros. Melee avec Slippi Dolphin. Elle ne pilote jamais de partie en ligne.

## Mise à jour

L’application vérifie au démarrage la dernière release GitHub de ce dépôt. Si un exécutable différent est publié, elle télécharge `BotMelee.exe`, vérifie son SHA-256, attend la fin d’un match local puis remplace et relance l’application. Le flux GitHub Actions publie une nouvelle release après chaque push sur `main`.

La première version qui contient l’auto-update doit être installée une fois manuellement. Après cette mise à niveau, les versions suivantes sont automatiques.

## Développement

- Windows 10/11
- Python 3.10+
- `python -m pip install melee pyinstaller`
- `python interface_bot.py`
- `creer_app.bat` reconstruit `BotMelee.exe`

L’application a un comportement expérimental. Le combat dans Dolphin n’a pas été validé dans cette publication.
