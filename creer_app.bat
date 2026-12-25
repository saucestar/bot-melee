@echo off
cd /d "%~dp0"
python -m pip install --upgrade melee pyinstaller || goto erreur
python -m PyInstaller --clean --noconfirm --onefile --noconsole --name BotMelee --distpath . --collect-all melee interface_bot.py || goto erreur
echo Termine : BotMelee.exe a ete mis a jour.
pause
exit /b
:erreur
echo Echec : copie le message ci-dessus.
pause


