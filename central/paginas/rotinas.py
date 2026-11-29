"""⏰ Routines: at set times, silence the sound and/or turn the monitors off; at the end, everything goes back."""
from __future__ import annotations

import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from .. import rotinas as R
from ..idioma import t
from ..tema import COR, EMOJI, FONTE, Destaque, ListaRolavel, cabecalho, dica, selo

INTENCIONAL_S = 3
FORMATO_DATA = t("%m/%d/%Y", "%d/%m/%Y")
DICA_DATA = t("mm/dd/yyyy", "dd/mm/aaaa")


class PaginaRotinas(tk.Frame):
    def __init__(self, pai, app):
        super().__init__(pai, bg=COR["fundo"])
        self.app = app
        self._assinatura = None
        topo = cabecalho(self, t("⏰ Routines", "⏰ Rotinas"),
                         t("Schedule times to silence the sound and/or turn the monitors off — at night, for example. "
                           "A notice shows up first, with options to postpone or skip that day.",
                           "Programe horários para silenciar o som e/ou desligar os monitores — por exemplo à noite. "
                           "Um aviso aparece antes, com opção de adiar ou pular aquele dia."))
        barra = tk.Frame(topo, bg=COR["fundo"])
        barra.pack(fill="x", pady=(8, 0))
        ttk.Button(barra, text=t("＋ New routine", "＋ Nova rotina"), style="Grande.TButton",
                   command=lambda: self.editor(None)).pack(side="left")
        self.painel = Destaque(self, COR["roxo"], t("STATUS", "SITUAÇÃO"), "⏰", tamanho=14)
        self.painel.pack(fill="x", pady=(0, 6))
        self.bts_ativa = tk.Frame(self, bg=COR["fundo"])
        self.bt_som = ttk.Button(self.bts_ativa, text=t("🔔 Bring the sound back now", "🔔 Devolver o som agora"),
                                 command=lambda: app.encerrar_som(pular=True))
        self.bt_mon = ttk.Button(self.bts_ativa, text=t("☀ Turn the monitors back on now", "☀ Religar os monitores agora"),
                                 command=lambda: app.encerrar_monitores(pular=True))
        self.lista = ListaRolavel(self)
        self.lista.pack(fill="both", expand=True, pady=(4, 0))
        dica(self, t("To skip a routine just for today, use the notice that shows up before it, or the stop buttons while it "
                     "is active. Closing the program brings the sound back and turns the screens on.",
                     "Desativar uma rotina só por hoje: use o aviso que aparece antes dela, ou o botão “Encerrar” enquanto ela "
                     "estiver ativa. Fechar o programa devolve o som e religa as telas."))

    def ao_mostrar(self):
        self._assinatura = None
        self.atualizar_estado()

    def a_cada_segundo(self):
        if self.winfo_ismapped() and int(datetime.now().timestamp()) % 15 == 0:
            self._assinatura = None   # “next: …” texts change over time
            self.atualizar_estado()

    def atualizar_estado(self):
        app, agora = self.app, datetime.now()
        som, mon = app.rot.ativa("som"), app.rot.ativa("monitores")
        self.painel.definir(nome=app.rot.descricao(agora), icone="🌙" if (som or mon) else "⏰",
                            cor=COR["noite"] if (som or mon) else COR["roxo"])
        for b, ativo in ((self.bt_som, som), (self.bt_mon, mon)):
            if ativo and not b.winfo_ismapped():
                b.pack(side="left", padx=(0, 8))
            elif not ativo:
                b.pack_forget()
        if som or mon:
            self.bts_ativa.pack(fill="x", pady=(0, 6), before=self.lista)
        else:
            self.bts_ativa.pack_forget()
        assin = (repr(app.rot.lista), bool(som), bool(mon), agora.strftime("%Y%m%d%H%M"))
        if assin != self._assinatura:
            self._assinatura = assin
            self._desenhar()

    def _desenhar(self):
        app, agora = self.app, datetime.now()
        self.lista.limpar()
        if not app.rot.lista:
            tk.Label(self.lista.interno, bg=COR["fundo"], fg=COR["cinza"], font=(FONTE, 11), justify="center",
                     text=t("No routines yet.\nClick “＋ New routine” — for example “Night”: from 23:00 to 07:00, "
                            "sound muted and monitors off.",
                            "Nenhuma rotina ainda.\nClique em “＋ Nova rotina” — por exemplo, “Noite”: das 23:00 às 07:00, "
                            "som no mudo e monitores desligados.")).pack(pady=30)
            return
        em_uso = {(a or {}).get("rotina") for a in app.rot.d["ativa"].values()}
        for r in app.rot.lista:
            ativa = r["id"] in em_uso
            fundo = COR["roxo_claro"] if ativa else (COR["branco"] if r.get("ligada") else COR["cinza_claro"])
            f = tk.Frame(self.lista.interno, bg=fundo, highlightthickness=1, highlightbackground=COR["borda"])
            f.pack(fill="x", pady=3, padx=2)
            tk.Frame(f, bg=COR["roxo"] if r.get("ligada") else COR["borda"], width=6).pack(side="left", fill="y")
            tk.Label(f, text="🌙" if ativa else "⏰", font=(EMOJI, 20), bg=fundo).pack(side="left", padx=(10, 6))
            meio = tk.Frame(f, bg=fundo)
            meio.pack(side="left", fill="x", expand=True, pady=8)
            cor_txt = COR["texto"] if r.get("ligada") else COR["cinza"]
            tk.Label(meio, text=f"{r['nome']}   {r['inicio']} → {r['fim']}", font=(FONTE, 12, "bold"), bg=fundo,
                     fg=cor_txt, anchor="w").pack(fill="x")
            tk.Label(meio, text=f"{R.texto_dias(r)} • {R.texto_efeitos(r)}", font=(FONTE, 9), bg=fundo, fg=COR["cinza"],
                     anchor="w").pack(fill="x")
            linha = tk.Frame(meio, bg=fundo)
            linha.pack(fill="x", pady=(4, 0))
            if ativa:
                selo(linha, t("ACTIVE NOW", "ATIVA AGORA"), COR["roxo"])
            tk.Label(linha, text=app.rot.proxima_da_rotina(r, agora), font=(FONTE, 9), bg=fundo, fg=COR["cinza"]).pack(side="left")
            bts = tk.Frame(f, bg=fundo)
            bts.pack(side="right", padx=12)
            var = tk.BooleanVar(value=bool(r.get("ligada")))
            ttk.Checkbutton(bts, text=t("On", "Ligada"), variable=var,
                            command=lambda r=r, v=var: self._alternar(r, v.get())).pack(side="left", padx=4)
            ttk.Button(bts, text=t("✏ Edit", "✏ Editar"), command=lambda r=r: self.editor(r)).pack(side="left", padx=3)
            ttk.Button(bts, text="🗑", width=3, command=lambda r=r: self._excluir(r)).pack(side="left", padx=3)

    def _encerrar_da_rotina(self, rid: str):
        for ef in R.EFEITOS:
            if (self.app.rot.ativa(ef) or {}).get("rotina") == rid:
                (self.app.encerrar_som if ef == "som" else self.app.encerrar_monitores)(pular=False)

    def _alternar(self, r, ligada):
        r["ligada"] = ligada
        self.app.rot.salvar_rotina(r)
        if not ligada:
            self._encerrar_da_rotina(r["id"])
        self.app.status_msg(t("“{name}” turned on.", "“{name}” ligada.", name=r["nome"]) if ligada
                            else t("“{name}” turned off.", "“{name}” desligada.", name=r["nome"]))
        self.app.atualizar_paginas()

    def _excluir(self, r):
        if not messagebox.askyesno(t("Delete routine", "Excluir rotina"),
                                   t("Delete the routine “{name}”?", "Excluir a rotina “{name}”?", name=r["nome"])):
            return
        self._encerrar_da_rotina(r["id"])
        self.app.rot.excluir(r["id"])
        self.app.status_msg(t("Routine “{name}” deleted.", "Rotina “{name}” excluída.", name=r["nome"]))
        self.app.atualizar_paginas()

    # ------------------------------------------------------------ editor
    def editor(self, r):
        app = self.app
        novo = r is None
        r = dict(r) if r else R.nova_rotina(nome=t("Night", "Noite") if not app.rot.lista
                                            else t("Routine {n}", "Rotina {n}", n=len(app.rot.lista) + 1))
        som, mon = dict(R.efeito_som(**(r.get("som") or {}))), dict(R.efeito_monitores(**(r.get("monitores") or {})))
        titulo_msg = t("Routine", "Rotina")
        dlg = tk.Toplevel(app)
        dlg.title(t("New routine", "Nova rotina") if novo else t("Edit “{name}”", "Editar “{name}”", name=r["nome"]))
        dlg.configure(bg="white", padx=20, pady=16)
        dlg.resizable(False, False)
        dlg.transient(app)
        dlg.grab_set()
        try:
            dlg.iconbitmap(str(app.icone))
        except tk.TclError:
            pass
        B = "white"
        neg = (FONTE, 10, "bold")
        L = lambda pai, x, **k: tk.Label(pai, text=x, bg=B, anchor="w", **k)   # noqa: E731

        L(dlg, t("Name", "Nome"), font=neg).grid(row=0, column=0, sticky="w")
        v_nome = tk.StringVar(value=r["nome"])
        ttk.Entry(dlg, textvariable=v_nome, width=30, font=(FONTE, 11)).grid(row=0, column=1, sticky="w", pady=4)

        def campo_hora(linha, rotulo_txt, valor):
            L(dlg, rotulo_txt, font=neg).grid(row=linha, column=0, sticky="w")
            h, m = valor.split(":")
            vh, vm = tk.StringVar(value=h), tk.StringVar(value=m)
            caixa = tk.Frame(dlg, bg=B)
            caixa.grid(row=linha, column=1, sticky="w", pady=4)
            ttk.Spinbox(caixa, from_=0, to=23, wrap=True, width=3, textvariable=vh, format="%02.0f", font=(FONTE, 12)).pack(side="left")
            tk.Label(caixa, text=":", bg=B, font=(FONTE, 12, "bold")).pack(side="left")
            ttk.Spinbox(caixa, from_=0, to=59, increment=5, wrap=True, width=3, textvariable=vm, format="%02.0f",
                        font=(FONTE, 12)).pack(side="left")
            return vh, vm

        v_ini = campo_hora(1, t("🌙 Starts at", "🌙 Começa às"), r["inicio"])
        v_fim = campo_hora(2, t("☀ Ends at", "☀ Termina às"), r["fim"])

        L(dlg, t("📅 Repeat", "📅 Repetir"), font=neg).grid(row=3, column=0, sticky="nw", pady=(10, 0))
        v_rep = tk.StringVar(value="data" if r.get("data") else "semana")
        rep = tk.Frame(dlg, bg=B)
        rep.grid(row=3, column=1, sticky="w", pady=(10, 0))
        ttk.Radiobutton(rep, text=t("On these weekdays:", "Nos dias da semana:"), value="semana", variable=v_rep).grid(row=0, column=0, sticky="w")
        dias_f = tk.Frame(rep, bg=B)
        dias_f.grid(row=1, column=0, sticky="w", padx=(20, 0))
        v_dias = [tk.BooleanVar(value=i in (r.get("dias") or [])) for i in range(7)]
        for i, nome_dia in enumerate(R.DIAS_CURTOS):
            ttk.Checkbutton(dias_f, text=nome_dia, variable=v_dias[i]).pack(side="left", padx=(0, 4))
        atalhos = tk.Frame(rep, bg=B)
        atalhos.grid(row=2, column=0, sticky="w", padx=(20, 0), pady=(2, 6))

        def marcar(lista):
            v_rep.set("semana")
            for i in range(7):
                v_dias[i].set(i in lista)
        for txt, lista in ((t("Every day", "Todos os dias"), range(7)), (t("Weekdays", "Dias úteis"), range(5)),
                           (t("Weekends", "Fim de semana"), (5, 6))):
            ttk.Button(atalhos, text=txt, command=lambda l=list(lista): marcar(l)).pack(side="left", padx=(0, 6))
        linha_data = tk.Frame(rep, bg=B)
        linha_data.grid(row=3, column=0, sticky="w")
        ttk.Radiobutton(linha_data, text=t("Only on a date:", "Só numa data:"), value="data", variable=v_rep).pack(side="left")
        v_data = tk.StringVar(value=(datetime.fromisoformat(r["data"]).strftime(FORMATO_DATA) if r.get("data")
                                     else datetime.now().strftime(FORMATO_DATA)))
        ttk.Entry(linha_data, textvariable=v_data, width=12).pack(side="left", padx=6)
        L(linha_data, t("({f} — the day it starts)", "({f} — o dia em que começa)", f=DICA_DATA), fg=COR["cinza"]).pack(side="left")

        # --- effect: sound
        L(dlg, t("🔇 Sound", "🔇 Som"), font=neg).grid(row=4, column=0, sticky="nw", pady=(12, 0))
        fs = tk.Frame(dlg, bg=B)
        fs.grid(row=4, column=1, sticky="w", pady=(12, 0))
        v_som = tk.BooleanVar(value=som["ativo"])
        ttk.Checkbutton(fs, text=t("Change the sound of every output", "Mexer no som de todas as saídas"),
                        variable=v_som).grid(row=0, column=0, sticky="w")
        v_modo = tk.StringVar(value=som["modo"])
        v_vol = tk.StringVar(value=str(int(som["volume"])))
        l1 = tk.Frame(fs, bg=B)
        l1.grid(row=1, column=0, sticky="w", padx=(20, 0))
        ttk.Radiobutton(l1, text=t("Mute", "Deixar no mudo"), value="mudo", variable=v_modo).pack(side="left")
        ttk.Radiobutton(l1, text=t("Lower to", "Abaixar para"), value="volume", variable=v_modo).pack(side="left", padx=(12, 0))
        ttk.Spinbox(l1, from_=1, to=100, width=4, textvariable=v_vol).pack(side="left", padx=4)
        L(l1, "%").pack(side="left")
        L(fs, t("At the end, each device goes back to its previous volume. Devices that ignore the Windows volume get muted.",
                "No fim, cada aparelho volta ao volume que tinha. Aparelhos que ignoram o volume do Windows vão para o mudo."),
          fg=COR["cinza"], wraplength=520, justify="left").grid(row=2, column=0, sticky="w", padx=(20, 0))

        # --- effect: monitors
        L(dlg, t("🖥 Monitors", "🖥 Monitores"), font=neg).grid(row=5, column=0, sticky="nw", pady=(12, 0))
        fm = tk.Frame(dlg, bg=B)
        fm.grid(row=5, column=1, sticky="w", pady=(12, 0))
        v_mon = tk.BooleanVar(value=mon["ativo"])
        ttk.Checkbutton(fm, text=t("Turn the monitors off (the PC stays on)", "Desligar os monitores (o PC continua ligado)"),
                        variable=v_mon).grid(row=0, column=0, sticky="w")
        v_religar = tk.BooleanVar(value=mon.get("religar_no_fim", True))
        ttk.Checkbutton(fm, variable=v_religar, text=t("Turn them back on at the end (unticked: they come back when someone moves)",
                                                       "Religar sozinho no fim (desmarcado: voltam quando alguém mexer)")
                        ).grid(row=1, column=0, sticky="w", padx=(20, 0))
        v_mexer = tk.StringVar(value=mon.get("ao_mexer", "forcar"))
        v_seg = tk.StringVar(value=str(int(mon.get("espera_s", 15))))
        v_min = tk.StringVar(value=str(int(mon.get("espera_min", 5))))
        L(fm, t("If someone uses the mouse/keyboard:", "Se mexerem no mouse/teclado:"), fg=COR["cinza"]).grid(
            row=2, column=0, sticky="w", padx=(20, 0), pady=(4, 0))
        m1 = tk.Frame(fm, bg=B)
        m1.grid(row=3, column=0, sticky="w", padx=(20, 0))
        ttk.Radiobutton(m1, text=t("Turn off again after", "Desligar de novo após"), value="forcar", variable=v_mexer).pack(side="left")
        ttk.Spinbox(m1, from_=5, to=300, increment=5, width=4, textvariable=v_seg).pack(side="left", padx=4)
        L(m1, t("idle seconds", "segundos parado")).pack(side="left")
        m2 = tk.Frame(fm, bg=B)
        m2.grid(row=4, column=0, sticky="w", padx=(20, 0), pady=(2, 0))
        ttk.Radiobutton(m2, text=t("Respect whoever is using it: turn off after", "Respeitar quem está usando: desligar após"),
                        value="respeitar", variable=v_mexer).pack(side="left")
        ttk.Spinbox(m2, from_=1, to=120, width=4, textvariable=v_min).pack(side="left", padx=4)
        L(m2, t("idle minutes", "min sem uso")).pack(side="left")
        L(fm, t("A bump (less than {s} s of movement) counts as “turn off again”.",
                "Um esbarrão (menos de {s} s de movimento) conta como “desligar de novo”.", s=INTENCIONAL_S),
          fg=COR["cinza"]).grid(row=5, column=0, sticky="w", padx=(20, 0))

        # --- notice and on/off
        L(dlg, t("🔔 Notice", "🔔 Aviso"), font=neg).grid(row=6, column=0, sticky="w", pady=(12, 0))
        av = tk.Frame(dlg, bg=B)
        av.grid(row=6, column=1, sticky="w", pady=(12, 0))
        L(av, t("Warn", "Avisar")).pack(side="left")
        v_aviso = tk.StringVar(value=str(int(r.get("aviso_min", 1))))
        ttk.Spinbox(av, from_=0, to=60, width=4, textvariable=v_aviso).pack(side="left", padx=4)
        L(av, t("minute(s) before, with a countdown and options to postpone   (0 = no notice)",
                "minuto(s) antes, com contagem e opções de adiar   (0 = sem aviso)"), fg=COR["cinza"]).pack(side="left")
        v_lig = tk.BooleanVar(value=r.get("ligada", True))
        ttk.Checkbutton(dlg, text=t("Routine turned on", "Rotina ligada"), variable=v_lig).grid(row=7, column=1, sticky="w", pady=(12, 0))

        def salvar():
            try:
                ini = f"{int(v_ini[0].get()):02d}:{int(v_ini[1].get()):02d}"
                fim = f"{int(v_fim[0].get()):02d}:{int(v_fim[1].get()):02d}"
                R.hm(ini), R.hm(fim)
                vol = max(1, min(100, int(v_vol.get())))
                seg = max(5, min(3600, int(v_seg.get())))
                minutos = max(1, min(600, int(v_min.get())))
                aviso = max(0, min(60, int(v_aviso.get())))
            except ValueError:
                messagebox.showwarning(titulo_msg, t("Check the numbers: hours 00–23, minutes 00–59, volume 1–100, "
                                                     "seconds 5–3600, idle minutes 1–600, notice 0–60.",
                                                     "Confira os números: horas 00–23, minutos 00–59, volume 1–100, "
                                                     "segundos 5–3600, minutos sem uso 1–600, aviso 0–60."), parent=dlg)
                return
            if ini == fim:
                messagebox.showwarning(titulo_msg, t("The start and end times can't be the same.",
                                                     "O horário de começo e o de fim não podem ser iguais."), parent=dlg)
                return
            if not (v_som.get() or v_mon.get()):
                messagebox.showwarning(titulo_msg, t("Choose at least one effect: sound and/or monitors.",
                                                     "Escolha pelo menos um efeito: som e/ou monitores."), parent=dlg)
                return
            data, dias = None, [i for i in range(7) if v_dias[i].get()]
            if v_rep.get() == "data":
                try:
                    data = datetime.strptime(v_data.get().strip(), FORMATO_DATA).date().isoformat()
                except ValueError:
                    messagebox.showwarning(titulo_msg, t("Invalid date. Use {f}, for example {e}.", "Data inválida. Use {f}, por exemplo {e}.",
                                                         f=DICA_DATA, e=datetime(2026, 12, 25).strftime(FORMATO_DATA)), parent=dlg)
                    return
            elif not dias:
                messagebox.showwarning(titulo_msg, t("Choose at least one weekday (or a date).",
                                                     "Escolha pelo menos um dia da semana (ou uma data)."), parent=dlg)
                return
            r.update(nome=v_nome.get().strip() or titulo_msg, inicio=ini, fim=fim, dias=dias, data=data, aviso_min=aviso,
                     ligada=v_lig.get(),
                     som=R.efeito_som(ativo=v_som.get(), modo=v_modo.get(), volume=vol),
                     monitores=R.efeito_monitores(ativo=v_mon.get(), ao_mexer=v_mexer.get(), espera_s=seg,
                                                  espera_min=minutos, religar_no_fim=v_religar.get()))
            app.rot.salvar_rotina(r)
            # effects turned off (or the whole routine) stop right away if they were active
            for ef in R.EFEITOS:
                if (app.rot.ativa(ef) or {}).get("rotina") == r["id"] and not (r["ligada"] and r[ef]["ativo"]):
                    (app.encerrar_som if ef == "som" else app.encerrar_monitores)(pular=False)
            dlg.destroy()
            app.status_msg(t("Routine “{name}” saved — {next}.", "Rotina “{name}” salva — {next}.", name=r["nome"],
                             next=app.rot.proxima_da_rotina(r, datetime.now())))
            app.atualizar_paginas()

        bts = tk.Frame(dlg, bg=B)
        bts.grid(row=8, column=0, columnspan=2, sticky="e", pady=(16, 0))
        ttk.Button(bts, text=t("Cancel", "Cancelar"), command=dlg.destroy).pack(side="right")
        ttk.Button(bts, text=t("Save", "Salvar"), style="Grande.TButton", command=salvar).pack(side="right", padx=8)
        dlg.update_idletasks()
        dlg.geometry(f"+{app.winfo_rootx() + 120}+{app.winfo_rooty() + 20}")   # negative values are fine (other monitor)
