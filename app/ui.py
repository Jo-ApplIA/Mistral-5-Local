"""Interface graphique tkinter : chat local avec l'agent GitHub."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from tkinter import messagebox, scrolledtext
from typing import Callable


class ChatApp(tk.Tk):
    def __init__(self, make_agent: Callable[[Callable[[str], bool]], object]):
        super().__init__()
        self.title("Mistral 5 Local")
        self.geometry("720x520")
        self._make_agent = make_agent
        self._agent = None
        self._events: queue.Queue = queue.Queue()
        self._build_widgets()
        self.after(100, self._poll_events)

    def _build_widgets(self) -> None:
        self.history = scrolledtext.ScrolledText(self, wrap=tk.WORD, state=tk.DISABLED)
        self.history.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        bottom = tk.Frame(self)
        bottom.pack(fill=tk.X, padx=8, pady=(0, 8))
        self.entry = tk.Entry(bottom)
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.entry.bind("<Return>", lambda _event: self.send())
        self.send_button = tk.Button(bottom, text="Envoyer", command=self.send)
        self.send_button.pack(side=tk.RIGHT, padx=(8, 0))
        self._append("Assistant", "Bonjour ! Pose ta question, tout tourne en local.")

    def _append(self, speaker: str, text: str) -> None:
        self.history.configure(state=tk.NORMAL)
        self.history.insert(tk.END, f"{speaker} > {text}\n\n")
        self.history.configure(state=tk.DISABLED)
        self.history.see(tk.END)

    def send(self) -> None:
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, tk.END)
        self._append("Toi", text)
        self.send_button.configure(state=tk.DISABLED)
        threading.Thread(target=self._run_agent, args=(text,), daemon=True).start()

    def _run_agent(self, text: str) -> None:
        try:
            if self._agent is None:
                self._agent = self._make_agent(self._confirm_write)
            answer = self._agent.run(text)
            self._events.put(("answer", answer))
        except Exception as exc:
            self._events.put(("error", str(exc)))

    def _confirm_write(self, summary: str) -> bool:
        result: dict = {}
        done = threading.Event()

        def ask() -> None:
            result["ok"] = bool(
                messagebox.askyesno("Confirmation GitHub", summary, parent=self)
            )
            done.set()

        self.after(0, ask)
        done.wait(timeout=120)
        return result.get("ok", False)

    def _poll_events(self) -> None:
        try:
            while True:
                kind, payload = self._events.get_nowait()
                if kind == "answer":
                    self._append("Assistant", payload)
                else:
                    self._append("Erreur", payload)
                    messagebox.showerror("Mistral 5 Local", payload, parent=self)
                self.send_button.configure(state=tk.NORMAL)
                self.entry.focus_set()
        except queue.Empty:
            pass
        self.after(100, self._poll_events)
