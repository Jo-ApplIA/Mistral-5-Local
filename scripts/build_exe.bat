@echo off
setlocal
where python >nul 2>nul
if errorlevel 1 (
    echo Python introuvable. Installe Python 3.11+ depuis python.org/downloads/
    exit /b 1
)

python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements-dev.txt

pyinstaller --noconfirm --clean --onefile --windowed --name Mistral5Local ^
  --collect-binaries llama_cpp --collect-submodules llama_cpp ^
  --hidden-import llama_cpp ^
  main.py

if exist dist\Mistral5Local.exe (
    echo.
    echo Exe generee : dist\Mistral5Local.exe
) else (
    echo.
    echo Echec du build, voir les logs PyInstaller ci-dessus.
    exit /b 1
)
endlocal
