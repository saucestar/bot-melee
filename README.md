# Bot Melee

Dojo desktop expérimental pour des combats locaux sur Super Smash Bros. Melee avec Slippi Dolphin. Le jeu reste hors ligne. Au démarrage, l’application vérifie si une release plus récente est disponible sur GitHub.

## Mise à jour automatique

Le Dojo vérifie la dernière release au démarrage, récupère `BotMelee.exe` et son SHA-256, valide le fichier, attend la fin d’un combat local puis remplace et relance l’application. GitHub Actions reconstruit et publie l’exécutable après chaque push sur `main`.

La première version du Dojo contenant l’auto-update doit être installée une fois manuellement. Les mises à jour suivantes sont automatiques.

## Développement

- Windows 10/11
- Python 3.10+
- `python -m pip install -r requirements.txt`
- `python app_dojo.py`
- `creer_dojo.bat` reconstruit `BotMelee.exe`

Le dojo et son serveur restent attachés à `127.0.0.1`. Le jeu doit être utilisé en parties locales uniquement. Le code de combat reste expérimental et n’a pas été validé dans Dolphin.

