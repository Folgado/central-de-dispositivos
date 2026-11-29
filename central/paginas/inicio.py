"""🏠 Home: a summary of everything and shortcuts for the most common actions."""
from __future__ import annotations

import tkinter as tk
from datetime import datetime
from tkinter import ttk

from ..idioma import t
from ..tema import COR, EMOJI, FONTE, cabecalho


class Bloco(tk.Frame):
    """Big clickable summary card."""

    def __init__(self, pai, app, cor: str, icone: str, titulo: str, destino: str):
        super().__init__(pai, bg=cor, padx=16, pady=12, cursor="hand2")
        self.cor = cor
        topo = tk.Frame(self, bg=cor)
        topo.pack(fill="x")
        tk.Label(topo, text=icone, font=(EMOJI, 20), bg=cor, fg="white").pack(side="left")
        tk.Label(topo, text=titulo.upper(), font=(FONTE, 9, "bold"), bg=cor, fg="#eef2ff").pack(side="left", padx=8)
        tk.Label(topo, text=t("open ›", "abrir ›"), font=(FONTE, 9, "bold"), bg=cor, fg="#eef2ff").pack(side="right")
        self.linha1 = tk.Label(self, text="—", font=(FONTE, 14, "bold"), bg=cor, fg="white", anchor="w", justify="left",
                               wraplength=420)
        self.linha1.pack(fill="x", pady=(6, 0))
        self.linha2 = tk.Label(self, text="", font=(FONTE, 10), bg=cor, fg="#eef2ff", anchor="w", justify="left",
                               wraplength=420)
        self.linha2.pack(fill="x")
        for w in (self, topo, *topo.winfo_children(), self.linha1, self.linha2):
            w.bind("<Button-1>", lambda e: app.ir(destino))

    def definir(self, l1: str, l2: str = "", cor: str | None = None):
        if cor and cor != self.cor:
            self.cor = cor
            for w in (self, *self.winfo_children(), *self.winfo_children()[0].winfo_children()):
                w.configure(bg=cor)
        self.linha1.configure(text=l1)
        self.linha2.configure(text=l2)


class PaginaInicio(tk.Frame):
    def __init__(self, pai, app):
        super().__init__(pai, bg=COR["fundo"])
        self.app = app
        self.lbl_ola = cabecalho(self, t("Hello!", "Olá!"),
                                 t("Everything that matters about your controllers, sound and monitors — in one place. "
                                   "Click a card to see the details.",
                                   "Tudo o que importa sobre seus controles, som e monitores — num lugar só. "
                                   "Clique num quadro para ver os detalhes.")).winfo_children()[0]
        grade = tk.Frame(self, bg=COR["fundo"])
        grade.pack(fill="x")
        for c in (0, 1):
            grade.columnconfigure(c, weight=1, uniform="col")
        self.b_som = Bloco(grade, app, COR["verde"], "🔊", t("Sound", "Som"), "som")
        self.b_mic = Bloco(grade, app, COR["azul"], "🎤", t("Microphone", "Microfone"), "som")
        self.b_ctrl = Bloco(grade, app, COR["verde"], "🎮", t("Player 1", "Jogador 1"), "controles")
        self.b_mon = Bloco(grade, app, "#2f3a5f", "🖥", t("Monitors", "Monitores"), "monitores")
        self.b_rot = Bloco(grade, app, COR["roxo"], "⏰", t("Routines", "Rotinas"), "rotinas")
        for i, b in enumerate((self.b_som, self.b_mic, self.b_ctrl, self.b_mon)):
            b.grid(row=i // 2, column=i % 2, sticky="nsew", padx=(0 if i % 2 == 0 else 6, 0 if i % 2 else 6), pady=6)
        self.b_rot.grid(row=2, column=0, columnspan=2, sticky="nsew", pady=6)

        rap = tk.Frame(self, bg=COR["branco"], highlightthickness=1, highlightbackground=COR["borda"], padx=14, pady=12)
        rap.pack(fill="x", pady=(10, 0))
        tk.Label(rap, text=t("Quick actions", "Ações rápidas"), font=(FONTE, 12, "bold"), bg=COR["branco"],
                 anchor="w").pack(fill="x")
        linha = tk.Frame(rap, bg=COR["branco"])
        linha.pack(fill="x", pady=(8, 0))
        from ..app import DURACOES
        tk.Label(linha, text=t("For how long:", "Por quanto tempo:"), bg=COR["branco"]).pack(side="left")
        cb = ttk.Combobox(linha, values=[r for r, _ in DURACOES], textvariable=app.var_duracao, state="readonly", width=12)
        cb.pack(side="left", padx=(6, 14))
        cb.bind("<<ComboboxSelected>>", lambda e: app.guardar_duracao())
        self.bt_som = ttk.Button(linha, text="", style="Grande.TButton", command=self._alternar_som)
        self.bt_som.pack(side="left", padx=(0, 8))
        self.bt_mon = ttk.Button(linha, text="", style="Grande.TButton", command=self._alternar_mon)
        self.bt_mon.pack(side="left", padx=(0, 8))
        ttk.Button(linha, text=t("🌙 Just blank the screens now", "🌙 Só apagar a tela agora"),
                   command=app.desligar_monitores_uma_vez).pack(side="left")

    def _alternar_som(self):
        if self.app.rot.ativa("som"):
            self.app.encerrar_som(pular=True)
        else:
            self.app.silenciar_agora()

    def _alternar_mon(self):
        if self.app.rot.ativa("monitores"):
            self.app.encerrar_monitores(pular=True)
        else:
            self.app.desligar_monitores_por()

    def ao_mostrar(self):
        self.atualizar_estado()

    def a_cada_segundo(self):
        if int(datetime.now().timestamp()) % 3 == 0:
            self.atualizar_estado()

    def atualizar_estado(self):
        app, agora = self.app, datetime.now()
        h = agora.hour
        self.lbl_ola.configure(text=t("Good morning!", "Bom dia!") if 5 <= h < 12
                               else (t("Good afternoon!", "Boa tarde!") if 12 <= h < 18 else t("Good evening!", "Boa noite!")))
        som = app.paginas.get("som")
        if som:
            ic_s, saida, ic_e, mic = som.resumo()
            ativa = app.rot.ativa("som")
            if ativa:
                self.b_som.definir(f"{ic_s} {saida}", t("🔇 silenced by “{name}” until {time}", "🔇 silenciado por “{name}” até {time}",
                                                       name=ativa.get("nome"), time=f"{datetime.fromisoformat(ativa['fim']):%H:%M}"),
                                   COR["noite"])
            else:
                self.b_som.definir(f"{ic_s} {saida}", t("default output — where music, videos and games play",
                                                       "saída padrão — onde tocam músicas, vídeos e jogos"), COR["verde"])
            self.b_mic.definir(f"{ic_e} {mic}", t("default microphone", "microfone padrão"))
        ctrl = app.paginas.get("controles")
        if ctrl:
            nome, sit, tipo = ctrl.resumo()
            cor = COR["verde"] if tipo == "ok" else (COR["laranja"] if tipo == "alerta" else COR["desligado"])
            self.b_ctrl.definir(nome, sit or t("connect a controller", "conecte um controle"), cor)
        mon = app.rot.ativa("monitores")
        if mon:
            self.b_mon.definir(t("Off", "Desligados"), t("🌙 by “{name}” until {time}", "🌙 por “{name}” até {time}",
                                                        name=mon.get("nome"), time=f"{datetime.fromisoformat(mon['fim']):%H:%M}"),
                               COR["noite"])
        else:
            prox = app.rot.proximas(agora, efeito="monitores")
            self.b_mon.definir(t("On", "Ligados"),
                               t("next turn-off: {when}", "próximo desligamento: {when}", when=app.rot.quando(prox[0][0], agora))
                               if prox else t("no automatic schedule", "nenhum horário automático"), "#2f3a5f")
        ligadas = sum(1 for r in app.rot.lista if r.get("ligada"))
        self.b_rot.definir(app.rot.descricao(agora), t("{a} of {b} routine(s) turned on", "{a} de {b} rotina(s) ligada(s)",
                                                       a=ligadas, b=len(app.rot.lista)),
                           COR["noite"] if (app.rot.ativa("som") or mon) else COR["roxo"])
        self.bt_som.configure(text=t("🔔 Bring the sound back", "🔔 Devolver o som") if app.rot.ativa("som")
                              else t("🔇 Silence everything", "🔇 Silenciar tudo"))
        self.bt_mon.configure(text=t("☀ Turn monitors back on", "☀ Religar monitores") if mon
                              else t("🌙 Turn monitors off", "🌙 Desligar monitores"))
