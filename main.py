"""Lanceur à la racine du repo, aussi utilisé comme point d'entrée PyInstaller."""

from app.main import main

if __name__ == "__main__":
    raise SystemExit(main())
