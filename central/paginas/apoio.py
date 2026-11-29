"""💜 Apoiar o projeto: canais de apoio lidos de apoio.json (forks podem trocar pelos próprios)."""
from __future__ import annotations

import tkinter as tk
import webbrowser
from tkinter import ttk

from .. import RAIZ
from ..dados import ler_json
from ..tema import COR, EMOJI, FONTE, cabecalho, cartao, dica, texto

ARQUIVO = RAIZ / "apoio.json"
ICONES = {"GitHub Sponsors": "💖", "Ko-fi": "☕", "Pix": "💠", "Buy Me a Coffee": "☕", "Patreon": "🎨"}


class PaginaApoio(tk.Frame):
    def __init__(self, pai, app):
        super().__init__(pai, bg=COR["fundo"])
        self.app = app
        dados = ler_json(ARQUIVO, {})
        cabecalho(self, "💜 Apoiar o projeto", dados.get("mensagem") or "Este programa é gratuito e de código aberto.")
        canais = [c for c in dados.get("canais", []) if c.get("url")]
        if canais:
            for c in canais:
                f = cartao(self, faixa=COR["roxo"])
                tk.Label(f, text=c.get("icone") or ICONES.get(c["nome"], "💜"), font=(EMOJI, 20),
                         bg=COR["branco"]).pack(side="left", padx=(0, 10))
                meio = tk.Frame(f, bg=COR["branco"])
                meio.pack(side="left", fill="x", expand=True)
                texto(meio, c["nome"], 12, True).pack(fill="x")
                texto(meio, c.get("descricao", ""), 9, cor=COR["cinza"]).pack(fill="x")
                link = c["url"].startswith(("https://", "http://"))
                if not link:
                    texto(meio, f"Chave: {c['url']}", 10, True, cor=COR["roxo"]).pack(fill="x", pady=(2, 0))
                ttk.Button(f, text="Abrir ›" if link else "📋 Copiar chave",
                           command=lambda u=c["url"]: self._abrir(u)).pack(side="right")
        else:
            f = cartao(self)
            texto(f, "Ainda não há canais de apoio configurados nesta cópia.", 11, True).pack(fill="x")
        f = cartao(self)
        texto(f, "Outras formas de ajudar (de graça)", 12, True).pack(fill="x")
        for linha in ("⭐ Dê uma estrela no repositório do GitHub — ajuda outras pessoas a encontrarem o programa.",
                      "🐞 Encontrou um problema? Abra uma “issue” contando o que aconteceu e qual é o seu aparelho.",
                      "🧩 Sabe programar? Veja o CONTRIBUTING.md: aparelhos novos e traduções são muito bem-vindos.",
                      "📣 Indique para amigos que jogam, fazem live ou deixam o PC ligado à noite."):
            texto(f, linha, 10, wraplength=900).pack(fill="x", pady=2)
        dica(self, "Os links desta página vêm do arquivo apoio.json na pasta do programa. O programa nunca abre nada "
                   "sozinho: só quando você clica.")

    def _abrir(self, url: str):
        if url.startswith(("https://", "http://")):
            webbrowser.open(url)
        else:   # ex.: chave Pix — mostra para copiar
            self.app.clipboard_clear()
            self.app.clipboard_append(url)
            self.app.status_msg(f"Copiado: {url}")
