"""Télécharge les poids GGUF de Mistral 5 Nano avec garde-fou 250 Go."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import (
    DEFAULT_MODEL_FILE,
    DEFAULT_MODEL_REPO,
    MAX_MODEL_BYTES,
    models_dir,
)
from app.sizing import SizeLimitError, ensure_within_budget, format_bytes


def check_remote_size(repo_id: str, filename: str, api) -> int:
    info = api.model_info(repo_id, files_metadata=True)
    for sibling in info.siblings:
        if sibling.rfilename == filename and sibling.size is not None:
            return int(sibling.size)
    raise FileNotFoundError(
        f"{filename} introuvable dans {repo_id} (ou taille inconnue)."
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo", default=DEFAULT_MODEL_REPO, help="repo Hugging Face des poids GGUF"
    )
    parser.add_argument(
        "--file", default=DEFAULT_MODEL_FILE, help="fichier GGUF à télécharger"
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=models_dir(),
        help="dossier de destination",
    )
    parser.add_argument(
        "--max-bytes",
        type=int,
        default=MAX_MODEL_BYTES,
        help="budget maximal en octets (défaut : 250 Go)",
    )
    args = parser.parse_args(argv)

    try:
        from huggingface_hub import HfApi, hf_hub_download
    except ImportError:
        print("huggingface_hub manquant : pip install huggingface_hub")
        return 2

    api = HfApi()
    try:
        size = check_remote_size(args.repo, args.file, api)
    except Exception as exc:
        print(f"Impossible de lire les métadonnées du modèle : {exc}")
        return 2
    print(f"Taille distante : {format_bytes(size)} (budget : {format_bytes(args.max_bytes)})")
    try:
        ensure_within_budget(size, args.max_bytes)
    except SizeLimitError as exc:
        print(f"Téléchargement refusé : {exc}")
        return 2

    args.output_dir.mkdir(parents=True, exist_ok=True)
    print("Téléchargement en cours... cela peut prendre du temps")
    path = hf_hub_download(
        repo_id=args.repo, filename=args.file, local_dir=str(args.output_dir)
    )
    final_size = Path(path).stat().st_size
    try:
        ensure_within_budget(final_size, args.max_bytes)
    except SizeLimitError as exc:
        print(f"Fichier téléchargé hors budget, suppression : {exc}")
        Path(path).unlink(missing_ok=True)
        return 2
    print(f"Modèle installé : {path} ({format_bytes(final_size)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
