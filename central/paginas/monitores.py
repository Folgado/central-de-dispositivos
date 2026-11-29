"""🖥 Monitors: turn the screens off now or for a while, without putting the PC to sleep."""
from __future__ import annotations

import tkinter as tk
from datetime import datetime
from tkinter import ttk

from ..idioma import t
from ..monitores import energia as M
from ..tema import COR, Destaque, cabecalho, cartao, dica, texto


class PaginaMonitores(tk.Frame):
    def __init__(self, pai, app):
        super().__init__(pai, bg=COR["fundo"])
        self.app = app
        cabecalho(self, t("🖥 Monitors", "🖥 Monitores"),
                  t("Turn the screens off without turning the computer off: downloads, music, servers and games keep running. "
                    "Moving the mouse or using the keyboard turns them back on.",
                    "Desligue as telas sem desligar o computador: downloads, músicas, servidores e jogos continuam rodando. "
                    "Mexer no mouse ou no teclado religa."))
        self.painel = Destaque(self, COR["noite"], t("MONITORS", "MONITORES"), "🖥", tamanho=17)
        self.painel.pack(fill="x", pady=(0, 10))

        acoes = cartao(self)
        texto(acoes, t("Now", "Agora"), 12, True).pack(fill="x")
        linha = tk.Frame(acoes, bg=COR["branco"])
        linha.pack(fill="x", pady=(6, 2))
        ttk.Button(linha, text=t("🌙 Turn off now (once)", "🌙 Desligar agora (uma vez)"), style="Grande.TButton",
                   command=app.desligar_monitores_uma_vez).pack(side="left")
        tk.Label(linha, text=t("   or keep them off for", "   ou manter desligados por"), bg=COR["branco"]).pack(side="left")
        from ..app import DURACOES
        cb = ttk.Combobox(linha, values=[r for r, _ in DURACOES], textvariable=app.var_duracao, state="readonly", width=12)
        cb.pack(side="left", padx=6)
        cb.bind("<<ComboboxSelected>>", lambda e: app.guardar_duracao())
        self.bt_por = ttk.Button(linha, text=t("🌙 Turn off for this long", "🌙 Desligar por esse tempo"),
                                 command=app.desligar_monitores_por)
        self.bt_por.pack(side="left")
        self.bt_fim = ttk.Button(linha, text=t("☀ Turn on and stop", "☀ Religar e encerrar"),
                                 command=lambda: app.encerrar_monitores(pular=True))
        self.bt_fim.pack(side="left", padx=(8, 0))
        dica(acoes, t("“Once”: the screens come back when someone moves. “For this long”: if someone moves, the screens turn "
                      "off again after a few idle seconds, until the time is up.",
                      "“Uma vez”: a tela volta quando alguém mexer. “Por esse tempo”: se alguém mexer, a tela desliga de novo "
                      "depois de alguns segundos parada, até o tempo acabar."), 900)

        rot = cartao(self)
        texto(rot, t("Automatic schedules", "Horários automáticos"), 12, True).pack(fill="x")
        self.lbl_rotinas = texto(rot, "", 10, cor=COR["cinza"], wraplength=900)
        self.lbl_rotinas.pack(fill="x", pady=(4, 6))
        ttk.Button(rot, text=t("⏰ Set up in Routines", "⏰ Configurar em Rotinas"), command=lambda: app.ir("rotinas")).pack(anchor="w")

        opc = cartao(self)
        texto(opc, t("Options", "Opções"), 12, True).pack(fill="x")
        self.var_acordado = tk.BooleanVar(value=bool(app.cfg.get("manter_pc_acordado", True)))
        ttk.Checkbutton(opc, variable=self.var_acordado, command=self._mudar_acordado,
                        text=t("Keep the PC from sleeping while a routine has the monitors off "
                               "(recommended: downloads and programs keep running)",
                               "Impedir que o PC entre em suspensão enquanto os monitores estiverem desligados por uma "
                               "rotina (recomendado: downloads e programas seguem rodando)")).pack(anchor="w", pady=(4, 0))
        if not app.ctrl.notificacoes:
            dica(opc, t("This Windows doesn't report when the screen turns on/off; the program uses mouse/keyboard "
                        "activity to notice the monitors came back.",
                        "Este Windows não avisa quando a tela liga/desliga; o programa usa o movimento do mouse/teclado "
                        "para perceber que os monitores voltaram."), 900)

    def _mudar_acordado(self):
        self.app.cfg["manter_pc_acordado"] = self.var_acordado.get()
        self.app.cfg.salvar()
        if self.app.rot.ativa("monitores"):
            self.app.ctrl.manter_pc_acordado(self.var_acordado.get())

    def ao_mostrar(self):
        self.atualizar_estado()

    def a_cada_segundo(self):
        if self.winfo_ismapped():
            self.atualizar_estado()

    def atualizar_estado(self):
        app = self.app
        ativa = app.rot.ativa("monitores")
        agora = datetime.now()
        estado = M.NOME_ESTADO.get(app.ctrl.estado, "?") if app.ctrl.notificacoes else "?"
        if ativa:
            fim = datetime.fromisoformat(ativa["fim"])
            self.painel.definir(nome=t("{name} active until {time}", "{name} ativa até {time}", name=ativa.get("nome") or "",
                                       time=f"{fim:%H:%M}"), icone="🌙",
                                info=t("screens: {s}", "telas: {s}", s=estado) if estado != "?" else "", cor=COR["noite"])
            self.bt_fim.state(["!disabled"])
            self.bt_por.state(["disabled"])
        else:
            prox = app.rot.proximas(agora, efeito="monitores")
            nome = t("Monitors {s}", "Monitores {s}", s=estado) if estado != "?" else t("Monitors under control", "Monitores sob controle")
            info = (t("next turn-off:\n{when}", "próximo desligamento:\n{when}", when=app.rot.quando(prox[0][0], agora)) if prox
                    else t("no automatic schedule", "sem horário automático"))
            self.painel.definir(nome=nome, icone="🖥", info=info, cor="#2f3a5f")
            self.bt_fim.state(["disabled"])
            self.bt_por.state(["!disabled"])
        rots = [r for r in app.rot.lista if (r.get("monitores") or {}).get("ativo")]
        if rots:
            from ..rotinas import texto_dias
            self.lbl_rotinas.configure(text="\n".join(
                f"{'●' if r.get('ligada') else '○'} {r['nome']}: {r['inicio']} → {r['fim']}, {texto_dias(r).lower()}"
                f" — {app.rot.proxima_da_rotina(r, agora)}" for r in rots))
        else:
            self.lbl_rotinas.configure(text=t("No routine turns the monitors off yet. Create one in ⏰ Routines "
                                              "(e.g. off at 23:00 and back on at 07:00).",
                                              "Nenhuma rotina desliga os monitores ainda. Crie uma em ⏰ Rotinas "
                                              "(ex.: desligar às 23:00 e religar às 07:00)."))
