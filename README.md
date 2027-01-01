# Mistral-5-Local

App **Windows (exe)** qui fait tourner **Mistral 5 Nano** 100% en local, avec un **connecteur GitHub** intégré. Aucune clé API Mistral : les poids GGUF tournent sur ta machine via llama.cpp.

## Fonctionnalités

- Inférence locale de Mistral 5 Nano (MoE 95B / 6.7B actifs par token) via `llama-cpp-python`.
- Boucle agentique : le modèle décide lui-même d'appeler les outils GitHub.
- Outils GitHub : lister les repos, lire un fichier, lister les issues, **créer une issue**, **créer une PR**.
- Actions d'écriture (issue, PR) : **confirmation obligatoire** avant exécution.
- Interface graphique tkinter + mode console (`--cli`).
- Garde-fou **250 Go maximum** pour les poids du modèle (refus de téléchargement au-delà).

## Poids et licence

- Le code fait quelques Ko ; les poids sont téléchargés séparément par `scripts/setup_model.py` et **jamais commités dans git**.
- GGUF officiels `ggml-org/NemoChonk-Nano-95B-A7B-Preview-GGUF` : MXFP4 ≈ 53 Go, Q2_K ≈ 44 Go. Tout rentre dans le budget de 250 Go.
- Licence : *Mistral 5 Ecosystem Open-Weight License* (MIT modifié). Usage libre ; les entreprises de plus de 1 Md$ de revenu et l'hébergement du modèle comme service nécessitent un accord séparé avec Mistral.

## Prérequis matériel

Mistral 5 Nano est imposant en local :

- plus petite quantization : ~55 Go de RAM minimum ;
- confortable : 96 Go+ de RAM, ou un GPU avec offload CPU/GPU.

## Installation

```bash
git clone https://github.com/Jo-ApplIA/Mistral-5-Local.git
cd Mistral-5-Local
python -m venv .venv
pip install -r requirements.txt
```

Sous Windows : `.venv\Scripts\activate`. Sous Linux/macOS : `source .venv/bin/activate`.

## Télécharger le modèle

```bash
python scripts/setup_model.py
```

Par défaut : GGUF MXFP4 (≈ 53 Go) dans `%APPDATA%\Mistral-5-Local\models` sous Windows, `~/.mistral-5-local/models` ailleurs. Le script refuse tout fichier de plus de 250 Go.

Autre quantization :

```bash
python scripts/setup_model.py --file NemoChonk-Nano-95B-A7B-Preview-Q2_K.gguf
```

## Configurer GitHub

Crée un [token GitHub](https://github.com/settings/tokens) (scope `repo` pour les actions en écriture), puis :

Windows :

```bat
set GITHUB_TOKEN=ghp_...
```

Linux/macOS :

```bash
export GITHUB_TOKEN=ghp_...
```

## Lancer l'app

Interface graphique :

```bash
python main.py
```

Mode console :

```bash
python main.py --cli
```

## Builder l'exe Windows

Sur une machine Windows :

```bat
scripts\build_exe.bat
```

L'exe est générée dans `dist\Mistral5Local.exe` (PyInstaller, mode windowed). Le build natif de `llama-cpp-python` nécessite les Build Tools C++ de Visual Studio — voir la doc du projet `llama-cpp-python`.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

Les tests couvrent le connecteur GitHub (HTTP mocké), la boucle agentique (modèle mocké), les garde-fous de taille et le CLI. L'inférence réelle et le build de l'exe se font sur ta machine (GPU + Windows), pas dans un sandbox Linux.

## Structure

```
app/                 code de l'app (config, connecteur GitHub, agent, inférence, UI)
scripts/             setup_model.py (poids + garde-fou 250 Go), build_exe.bat
tests/               tests pytest
main.py              lanceur / point d'entrée PyInstaller
```

## Sécurité

- Token GitHub lu uniquement depuis la variable d'environnement `GITHUB_TOKEN`, jamais en dur dans le code.
- Toute action d'écriture GitHub demande une confirmation explicite.
- Les poids du modèle ne sont jamais versionnés dans git.
