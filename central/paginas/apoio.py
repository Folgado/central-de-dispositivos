"""💜 Support the project: the official way to support the original author."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..idioma import NOME, t
from ..tema import COR, EMOJI, cabecalho, cartao, dica, texto

PIX = "8fdf6d27-f792-4caf-8461-f8955889804c"   # official Pix key of the project


class PaginaApoio(tk.Frame):
    def __init__(self, pai, app):
        super().__init__(pai, bg=COR["fundo"])
        self.app = app
        cabecalho(self, t("💜 Support the project", "💜 Apoiar o projeto"),
                  t("{n} is free and open source. If it makes your day easier, consider supporting its development.",
                    "A {n} é gratuita e de código aberto. Se ela facilita o seu dia, considere apoiar o desenvolvimento.", n=NOME))
        f = cartao(self, faixa=COR["roxo"])
        tk.Label(f, text="💠", font=(EMOJI, 20), bg=COR["branco"]).pack(side="left", padx=(0, 10))
        meio = tk.Frame(f, bg=COR["branco"])
        meio.pack(side="left", fill="x", expand=True)
        texto(meio, "Pix", 12, True).pack(fill="x")
        texto(meio, t("Instant payment in Brazil: copy the key and pay in your bank's app.",
                      "Para quem está no Brasil: copie a chave e pague no app do seu banco."), 9, cor=COR["cinza"]).pack(fill="x")
        texto(meio, t("Key: {k}", "Chave: {k}", k=PIX), 10, True, cor=COR["roxo"]).pack(fill="x", pady=(2, 0))
        ttk.Button(f, text=t("📋 Copy key", "📋 Copiar chave"), command=self._copiar).pack(side="right")

        f = cartao(self)
        texto(f, t("Other ways to help (free)", "Outras formas de ajudar (de graça)"), 12, True).pack(fill="x")
        for linha in (t("⭐ Star the repository on GitHub — it helps other people find the program.",
                        "⭐ Dê uma estrela no repositório do GitHub — ajuda outras pessoas a encontrarem o programa."),
                      t("🐞 Found a problem? Open an issue describing what happened and which device you have.",
                        "🐞 Encontrou um problema? Abra uma “issue” contando o que aconteceu e qual é o seu aparelho."),
                      t("🧩 Can you code? See CONTRIBUTING.md: new devices and translations are very welcome.",
                        "🧩 Sabe programar? Veja o CONTRIBUTING.md: aparelhos novos e traduções são muito bem-vindos."),
                      t("📣 Tell friends who game, stream or leave the PC on at night.",
                        "📣 Indique para amigos que jogam, fazem live ou deixam o PC ligado à noite.")):
            texto(f, linha, 10, wraplength=900).pack(fill="x", pady=2)
        dica(self, t("The program never opens anything or sends anything by itself.",
                     "O programa nunca abre nada nem envia nada sozinho."))

    def _copiar(self):
        self.app.clipboard_clear()
        self.app.clipboard_append(PIX)
        self.app.status_msg(t("Pix key copied.", "Chave Pix copiada."))
