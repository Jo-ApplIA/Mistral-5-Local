"""Inférence locale de Mistral 5 Nano via llama-cpp-python (weights GGUF)."""

from __future__ import annotations

from pathlib import Path


class InferenceError(Exception):
    """Le modèle local ne peut pas être chargé ou utilisé."""


class LocalModel:
    def __init__(
        self,
        model_path: str | Path,
        n_ctx: int = 8192,
        n_gpu_layers: int = -1,
        verbose: bool = False,
    ):
        self.model_path = Path(model_path)
        if not self.model_path.is_file():
            raise InferenceError(
                f"Poids introuvable : {self.model_path}. "
                "Lance scripts/setup_model.py pour télécharger le GGUF."
            )
        try:
            from llama_cpp import Llama
        except ImportError as exc:
            raise InferenceError(
                "llama-cpp-python manquant : pip install -r requirements.txt"
            ) from exc
        self._llm = Llama(
            model_path=str(self.model_path),
            n_ctx=n_ctx,
            n_gpu_layers=n_gpu_layers,
            verbose=verbose,
        )

    def generate(
        self,
        messages: list[dict],
        max_tokens: int = 1024,
        temperature: float = 0.2,
    ) -> str:
        response = self._llm.create_chat_completion(
            messages=messages, max_tokens=max_tokens, temperature=temperature
        )
        content = response["choices"][0]["message"]["content"]
        return content or ""

    def close(self) -> None:
        self._llm.close()
