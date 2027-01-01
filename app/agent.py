"""Boucle agentique : le modèle local décide d'appeler les outils GitHub."""

from __future__ import annotations

import json
from typing import Callable

from app.github_connector import GitHubError

WRITE_TOOLS = {"create_issue", "create_pull_request"}

TOOL_SPECS = [
    {
        "name": "list_repos",
        "description": "Liste les repositories GitHub (ceux du compte connecté, ou publics d'un utilisateur).",
        "args": '{"username": "optionnel"}',
    },
    {
        "name": "get_file_content",
        "description": "Lit le contenu texte d'un fichier dans un repository.",
        "args": '{"repo": "owner/repo", "path": "chemin du fichier", "ref": "optionnel (branche)"}',
    },
    {
        "name": "list_issues",
        "description": "Liste les issues d'un repository.",
        "args": '{"repo": "owner/repo", "state": "open, closed ou all (défaut : open)"}',
    },
    {
        "name": "create_issue",
        "description": "Crée une issue (action d'écriture, confirmation requise).",
        "args": '{"repo": "owner/repo", "title": "titre", "body": "optionnel"}',
    },
    {
        "name": "create_pull_request",
        "description": "Crée une pull request (action d'écriture, confirmation requise).",
        "args": '{"repo": "owner/repo", "title": "titre", "head": "branche source", "base": "branche cible", "body": "optionnel"}',
    },
]

SYSTEM_PROMPT = """Tu es un assistant local qui utilise Mistral 5 Nano.
Tu as accès aux outils GitHub suivants :
{specs}

Règles :
- Pour appeler un outil, réponds UNIQUEMENT avec un JSON : {{"tool": "<nom>", "args": {{...}}}}.
- Quand tu as la réponse finale pour l'utilisateur, réponds avec : {{"answer": "<ta réponse>"}}.
- N'invente jamais un appel d'outil ni un résultat.
- Réponds en français sauf si l'utilisateur écrit dans une autre langue.
"""

_OBSERVATION_LIMIT = 4000


class AgentError(Exception):
    """La boucle agentique ne peut pas continuer."""


def extract_json(text: str):
    decoder = json.JSONDecoder()
    start = text.find("{")
    while start != -1:
        try:
            payload, _ = decoder.raw_decode(text[start:])
            return payload
        except json.JSONDecodeError:
            start = text.find("{", start + 1)
    return None


class Agent:
    def __init__(
        self,
        model,
        connector,
        confirm_write: Callable[[str], bool] | None = None,
        max_iterations: int = 6,
    ):
        self._model = model
        self._connector = connector
        self._confirm_write = confirm_write
        self._max_iterations = max_iterations

    def _system_message(self) -> dict:
        specs = json.dumps(TOOL_SPECS, ensure_ascii=False, indent=2)
        return {"role": "system", "content": SYSTEM_PROMPT.format(specs=specs)}

    def run(self, user_message: str, history: list[dict] | None = None) -> str:
        messages = [self._system_message()]
        messages.extend(history or [])
        messages.append({"role": "user", "content": user_message})
        tool_names = {spec["name"] for spec in TOOL_SPECS}

        for _ in range(self._max_iterations):
            reply = self._model.generate(messages)
            payload = extract_json(reply)
            if payload is None:
                return reply.strip() or "Réponse vide du modèle."
            if "answer" in payload:
                return str(payload["answer"])
            tool = payload.get("tool")
            args = payload.get("args") or {}
            if tool not in tool_names:
                observation = (
                    f"Erreur : outil inconnu {tool!r}. "
                    f"Disponibles : {', '.join(sorted(tool_names))}."
                )
            elif tool in WRITE_TOOLS and not self._ask_confirmation(tool, args):
                observation = "Action d'écriture annulée par l'utilisateur."
            else:
                observation = self._execute(tool, args)
            messages.append({"role": "assistant", "content": reply})
            messages.append(
                {"role": "user", "content": f"Observation outil : {observation}"}
            )
        return "Limite d'itérations atteinte : la boucle agentique s'est arrêtée."

    def _ask_confirmation(self, tool: str, args: dict) -> bool:
        if self._confirm_write is None:
            return False
        summary = (
            f"L'agent veut exécuter {tool} avec "
            f"{json.dumps(args, ensure_ascii=False)}. Confirmer ?"
        )
        return bool(self._confirm_write(summary))

    def _execute(self, tool: str, args: dict) -> str:
        try:
            result = getattr(self._connector, tool)(**args)
        except (GitHubError, ValueError, TypeError) as exc:
            return f"Erreur outil : {exc}"
        if isinstance(result, str):
            return result[:_OBSERVATION_LIMIT]
        return json.dumps(result, ensure_ascii=False)[:_OBSERVATION_LIMIT]
