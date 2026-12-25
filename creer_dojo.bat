@echo off
cd /d "%~dp0"
python -m pip install --upgrade melee pywebview pyinstaller || goto erreur
python -m PyInstaller --clean --noconfirm --onefile --noconsole --name BotMelee --distpath . --add-data "dojo.html;." --collect-all melee --collect-all webview app_dojo.py || goto erreur
echo Termine : BotMelee.exe est dans ce dossier.
pause
exit /b
:erreur
echo Echec : copie le message ci-dessus.
pause

