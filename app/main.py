"""Point d'entrée : interface graphique par défaut, mode console avec --cli."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Callable


def build_agent(model_path: Path, token: str, confirm_write: Callable[[str], bool]):
    from app.agent import Agent
    from app.github_connector import GitHubConnector
    from app.inference import LocalModel

    model = LocalModel(model_path)
    connector = GitHubConnector(token)
    return Agent(model, connector, confirm_write=confirm_write)


def run_cli(
    model_path: Path,
    token: str | None,
    input_fn: Callable = input,
    print_fn: Callable = print,
) -> int:
    if not token:
        print_fn(
            "GITHUB_TOKEN manquant : définis la variable d'environnement "
            "GITHUB_TOKEN avant de lancer l'app."
        )
        return 2

    def confirm(summary: str) -> bool:
        answer = input_fn(f"{summary} [o/N] ").strip().lower()
        return answer in {"o", "oui", "y", "yes"}

    try:
        agent = build_agent(model_path, token, confirm)
    except Exception as exc:
        print_fn(f"Erreur d'initialisation : {exc}")
        return 2
    print_fn("Chat local prêt (Mistral 5 Nano). Tape 'quit' pour quitter.")
    while True:
        try:
            text = input_fn("\nToi > ")
        except EOFError:
            break
        if text.strip().lower() in {"quit", "exit", "quitter"}:
            break
        if not text.strip():
            continue
        try:
            answer = agent.run(text)
        except Exception as exc:
            print_fn(f"Erreur : {exc}")
            continue
        print_fn(f"\nAssistant > {answer}")
    return 0


def run_gui(model_path: Path, token: str | None) -> int:
    if not token:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Mistral 5 Local",
            "GITHUB_TOKEN manquant : définis la variable d'environnement GITHUB_TOKEN.",
        )
        root.destroy()
        return 2

    from app.ui import ChatApp

    holder: dict = {}

    def make_agent(confirm_write: Callable[[str], bool]):
        if "agent" not in holder:
            holder["agent"] = build_agent(model_path, token, confirm_write)
        return holder["agent"]

    app = ChatApp(make_agent)
    app.mainloop()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="Mistral-5-Local",
        description="App locale Mistral 5 Nano avec connecteur GitHub.",
    )
    parser.add_argument(
        "--cli", action="store_true", help="mode console au lieu de l'interface graphique"
    )
    parser.add_argument(
        "--model", type=Path, default=None, help="chemin vers le fichier GGUF"
    )
    args = parser.parse_args(argv)

    from app.config import default_model_path, resolve_github_token

    model_path = args.model or default_model_path()
    token = resolve_github_token()
    if args.cli:
        return run_cli(model_path, token)
    return run_gui(model_path, token)


if __name__ == "__main__":
    raise SystemExit(main())
