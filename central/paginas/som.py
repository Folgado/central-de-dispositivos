"""🔊 Som: aparelho padrão e de comunicação (saída e entrada) e aparelho específico por aplicativo."""
from __future__ import annotations

import json
import os
import tkinter as tk
from tkinter import messagebox, ttk

from .. import DADOS
from ..dados import ler_json, salvar_json
from ..som import audio_core as C
from ..tema import COR, EMOJI, FONTE, Destaque, ListaRolavel, cabecalho, dica, selo

REGRAS = DADOS / "regras_audio.json"
SEGUIR = "Seguir o padrão do Windows"
FLUXO_NOME = {C.SAIDA: "saída", C.ENTRADA: "entrada"}


def rotulo(d: C.Dispositivo) -> str:
    principal = d.adaptador or d.nome
    extra = f" ({d.descricao})" if d.descricao and d.descricao not in principal else ""
    return f"{principal}{extra}"


def chave_exe(exe: str) -> str:
    return os.path.normcase(exe)


class Cartao(tk.Frame):
    """Um aparelho de som: nome, selos, medidor de nível e botões de papel."""

    def __init__(self, pai, pagina: "PaginaSom", d: C.Dispositivo):
        fundo = COR["verde_claro"] if d.padrao else (COR["azul_claro"] if d.comunicacao else COR["branco"])
        super().__init__(pai, bg=fundo, highlightthickness=1, highlightbackground=COR["borda"])
        self.d = d
        tk.Frame(self, bg=COR["verde"] if d.padrao else (COR["azul"] if d.comunicacao else fundo), width=6).pack(side="left", fill="y")
        cor_txt = COR["texto"] if d.ativo else COR["cinza"]
        tk.Label(self, text=d.icone, font=(EMOJI, 22), bg=fundo, fg=cor_txt, width=2).pack(side="left", padx=(10, 6))
        meio = tk.Frame(self, bg=fundo)
        meio.pack(side="left", fill="x", expand=True, pady=8)
        tk.Label(meio, text=rotulo(d), font=(FONTE, 12, "bold"), bg=fundo, fg=cor_txt, anchor="w").pack(fill="x")
        sub = d.tipo_nome
        if not d.ativo:
            sub += " • " + ("desconectado" if d.estado == C.DESCONECTADO else "desativado no Windows")
        tk.Label(meio, text=sub, font=(FONTE, 9), bg=fundo, fg=COR["cinza"], anchor="w").pack(fill="x")
        linha = tk.Frame(meio, bg=fundo)
        linha.pack(fill="x", pady=(4, 0))
        if d.padrao:
            selo(linha, "★ PADRÃO", COR["verde"])
        if d.comunicacao:
            selo(linha, "📞 COMUNICAÇÃO", COR["azul"])
        self.medidor = None
        if d.ativo:
            self.medidor = tk.Canvas(linha, width=160, height=8, bg="#e3e6ea", highlightthickness=0)
            self.medidor.pack(side="left", padx=(6, 0))
            self._barra = self.medidor.create_rectangle(0, 0, 0, 8, fill="#2ecc71", width=0)
            self._nivel = 0.0
        bts = tk.Frame(self, bg=fundo)
        bts.pack(side="right", padx=12)
        todos = (C.CONSOLE, C.MULTIMIDIA, C.COMUNICACAO)
        for texto, papeis, ja in (("★ Tornar padrão", (C.CONSOLE, C.MULTIMIDIA), d.padrao),
                                  ("📞 Para chamadas", (C.COMUNICACAO,), d.comunicacao),
                                  ("Os dois", todos, d.padrao and d.comunicacao)):
            b = ttk.Button(bts, text=texto, command=lambda p=papeis: pagina.definir(d, p))
            b.pack(side="left", padx=3)
            if not d.ativo or ja:
                b.state(["disabled"])

    def mostrar_nivel(self, v: float):
        if self.medidor:
            self._nivel = max(v, self._nivel * 0.8)   # sobe na hora, desce suave
            self.medidor.coords(self._barra, 0, 0, int(160 * min(self._nivel * 1.6, 1.0)), 8)


class PaginaSom(tk.Frame):
    def __init__(self, pai, app):
        super().__init__(pai, bg=COR["fundo"])
        self.app = app
        self.audio: C.Audio = app.audio
        self.regras: dict = ler_json(REGRAS, {})
        self.aplicados: dict[tuple[int, int], str | None] = {}
        self.dispositivos: dict[int, list[C.Dispositivo]] = {C.SAIDA: [], C.ENTRADA: []}
        self.cartoes: dict[int, list[Cartao]] = {C.SAIDA: [], C.ENTRADA: []}
        self._assinatura: dict[int, tuple] = {}
        self._assinatura_apps: tuple = ()
        self.var_inativos = tk.BooleanVar(value=False)

        topo = cabecalho(self, "🔊 Som", "Escolha onde o som toca e qual microfone é usado — no geral, nas chamadas ou "
                                        "num aplicativo específico.")
        ttk.Checkbutton(topo, text="Mostrar desconectados e desativados", variable=self.var_inativos,
                        command=lambda: self.recarregar_dispositivos(forcar=True)).pack(anchor="e")
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True)
        self.abas: dict[int, dict] = {}
        for fluxo, titulo, texto_dica in (
                (C.SAIDA, "🔊  Saída", "Padrão: onde tocam músicas, vídeos e jogos.  Chamadas: usado por apps de chamada "
                                      "(Discord, Teams, WhatsApp…) durante a ligação.  A barrinha verde mostra o som saindo."),
                (C.ENTRADA, "🎤  Entrada", "Padrão: microfone usado pelos apps em geral.  Chamadas: microfone das ligações.  "
                                          "A barrinha só se mexe quando algum app está usando aquele microfone.")):
            aba = tk.Frame(self.nb, bg=COR["fundo"])
            self.nb.add(aba, text=titulo)
            linha = tk.Frame(aba, bg=COR["fundo"])
            linha.pack(fill="x", pady=(10, 4))
            h1 = Destaque(linha, COR["verde"], "★ PADRÃO", tamanho=14)
            h2 = Destaque(linha, COR["azul"], "📞 CHAMADAS", tamanho=14)
            h1.pack(side="left", fill="x", expand=True, padx=(0, 6))
            h2.pack(side="left", fill="x", expand=True, padx=(6, 0))
            dica(aba, texto_dica)
            lista = ListaRolavel(aba)
            lista.pack(fill="both", expand=True, pady=(2, 4))
            self.abas[fluxo] = {"padrao": h1, "com": h2, "lista": lista}

        aba_apps = tk.Frame(self.nb, bg=COR["fundo"])
        self.nb.add(aba_apps, text="🧩  Aplicativos")
        cab = tk.Frame(aba_apps, bg=COR["fundo"])
        cab.pack(fill="x", pady=(10, 4))
        tk.Label(cab, text="Mande um aplicativo para um aparelho diferente (ex.: Discord no headset, jogo nas caixas). "
                           "A escolha fica salva e é aplicada sempre que o app abrir. Alguns apps só trocam depois de reabertos.",
                 bg=COR["fundo"], fg=COR["cinza"], anchor="w", justify="left", wraplength=700).pack(side="left", fill="x", expand=True)
        ttk.Button(cab, text="＋ Adicionar aplicativo aberto…", command=self._dialogo_adicionar).pack(side="right")
        self.lista_apps = ListaRolavel(aba_apps)
        self.lista_apps.pack(fill="both", expand=True, pady=(4, 4))
        self.nb.bind("<<NotebookTabChanged>>", lambda e: self._ao_trocar_aba())

        self.recarregar_dispositivos(forcar=True)
        self.after(100, self._loop_medidores)
        self.after(3000, self._loop_dispositivos)
        self.after(2000, self._loop_apps)

    # ------------------------------------------------------------ utilidades
    def _aba(self):
        return (C.SAIDA, C.ENTRADA, "apps")[self.nb.index(self.nb.select())]

    def _visivel(self) -> bool:
        return self.winfo_ismapped() and self.app.state() != "withdrawn"

    def _ao_trocar_aba(self):
        if self._aba() == "apps":
            self.recarregar_apps(forcar=True)

    def ao_mostrar(self):
        self.recarregar_dispositivos(forcar=True)
        if self._aba() == "apps":
            self.recarregar_apps(forcar=True)

    def resumo(self) -> tuple[str, str, str, str]:
        """(ícone, saída padrão, ícone, microfone padrão) para a página Início."""
        s = next((d for d in self.dispositivos[C.SAIDA] if d.padrao), None)
        e = next((d for d in self.dispositivos[C.ENTRADA] if d.padrao), None)
        return (s.icone if s else "∅", rotulo(s) if s else "nenhuma saída ativa",
                e.icone if e else "∅", rotulo(e) if e else "nenhum microfone ativo")

    # ------------------------------------------------------------ aparelhos
    def recarregar_dispositivos(self, forcar=False):
        for fluxo in (C.SAIDA, C.ENTRADA):
            try:
                todos = self.audio.listar(fluxo)
            except OSError as ex:
                self.app.status_msg(f"Erro ao ler os aparelhos de som: {ex}")
                continue
            assin = tuple((d.id, d.estado, d.padrao, d.comunicacao) for d in todos) + (self.var_inativos.get(),)
            self.dispositivos[fluxo] = todos
            if not forcar and assin == self._assinatura.get(fluxo):
                continue
            self._assinatura[fluxo] = assin
            aba = self.abas[fluxo]
            pad = next((d for d in todos if d.padrao), None)
            com = next((d for d in todos if d.comunicacao), None)
            for heroi, d in ((aba["padrao"], pad), (aba["com"], com)):
                heroi.definir(nome=rotulo(d) if d else "nenhum aparelho ativo", icone=d.icone if d else "∅")
            aba["lista"].limpar()
            self.audio.limpar_medidores()
            self.cartoes[fluxo] = []
            visiveis = [d for d in todos if d.ativo or self.var_inativos.get()]
            for d in visiveis:
                c = Cartao(aba["lista"].interno, self, d)
                c.pack(fill="x", pady=3, padx=2)
                self.cartoes[fluxo].append(c)
            ocultos = len(todos) - len(visiveis)
            if ocultos:
                tk.Label(aba["lista"].interno, bg=COR["fundo"], fg=COR["cinza"],
                         text=f"+ {ocultos} desconectado(s)/desativado(s) — marque “Mostrar desconectados e desativados”."
                         ).pack(anchor="w", pady=6)
            self.app.atualizar_paginas()

    def definir(self, d: C.Dispositivo, papeis):
        try:
            self.audio.definir_padrao(d.id, papeis)
        except OSError as ex:
            messagebox.showerror("Som", f"O Windows recusou a troca:\n{ex}")
            return
        oque = "padrão e de chamadas" if len(papeis) == 3 else ("de chamadas" if papeis == (C.COMUNICACAO,) else "padrão")
        self.app.status_msg(f"{rotulo(d)} agora é o aparelho {oque} de {FLUXO_NOME[d.fluxo]}.")
        self.recarregar_dispositivos(forcar=True)

    def _loop_dispositivos(self):
        try:
            self.recarregar_dispositivos()
        finally:
            self.after(3000, self._loop_dispositivos)

    def _loop_medidores(self):
        try:
            fluxo = self._aba()
            if self._visivel() and fluxo in (C.SAIDA, C.ENTRADA):
                for c in self.cartoes[fluxo]:
                    if c.medidor:
                        c.mostrar_nivel(self.audio.nivel(c.d.id))
        finally:
            self.after(90, self._loop_medidores)

    # ------------------------------------------------------------ aplicativos
    def _salvar_regras(self):
        salvar_json(REGRAS, self.regras)

    def _opcoes(self, fluxo):
        rot = {d.id: ("" if d.ativo else "(desconectado) ") + f"{d.icone} {rotulo(d)}" for d in self.dispositivos[fluxo]}
        return [SEGUIR] + [rot[d.id] for d in self.dispositivos[fluxo] if d.ativo], rot

    def recarregar_apps(self, forcar=False):
        try:
            sessoes = self.audio.apps_com_audio()
        except OSError:
            sessoes = {}
        procs = C.mapa_processos()
        self._aplicar_regras(procs)   # sempre, mesmo com a janela fechada
        if not (forcar or (self._visivel() and self._aba() == "apps")):
            return
        grupos: dict[str, dict] = {}
        for ap in sessoes.values():
            g = grupos.setdefault(chave_exe(ap.exe), {"exe": ap.exe, "nome": ap.nome, "tocando": False})
            g["tocando"] = g["tocando"] or ap.tocando
        for k, r in self.regras.items():
            grupos.setdefault(k, {"exe": r["exe"], "nome": r.get("nome") or C.nome_amigavel(r["exe"]), "tocando": False})
        for k, g in grupos.items():
            g["pids"] = procs.get(k, [])
        assin = tuple(sorted((k, g["tocando"], bool(g["pids"]), json.dumps(self.regras.get(k), sort_keys=True))
                             for k, g in grupos.items()))
        if not forcar and (assin == self._assinatura_apps or isinstance(self.focus_get(), ttk.Combobox)):
            return   # nada mudou, ou a pessoa está escolhendo numa lista
        self._assinatura_apps = assin
        self.lista_apps.limpar()
        if not grupos:
            tk.Label(self.lista_apps.interno, bg=COR["fundo"], fg=COR["cinza"], font=(FONTE, 11),
                     text="Nenhum aplicativo usando som agora. Abra o app (ou toque algo nele) "
                          "ou use “＋ Adicionar aplicativo aberto…”.").pack(pady=30)
            return
        for k, g in sorted(grupos.items(), key=lambda kv: (kv[0] not in self.regras, not kv[1]["pids"], kv[1]["nome"].lower())):
            self._linha_app(k, g)

    def _linha_app(self, k, g):
        regra = self.regras.get(k)
        tem_regra = bool(regra and (regra.get("saida") or regra.get("entrada")))
        fundo = COR["verde_claro"] if tem_regra else COR["branco"]
        f = tk.Frame(self.lista_apps.interno, bg=fundo, highlightthickness=1, highlightbackground=COR["borda"], padx=10, pady=8)
        f.pack(fill="x", pady=3, padx=2)
        estado = "🔊" if g["tocando"] else ("●" if g["pids"] else "⏸")
        tk.Label(f, text=estado, font=(EMOJI, 16), bg=fundo, fg=COR["verde"] if g["pids"] else COR["cinza"], width=2).pack(side="left")
        txt = tk.Frame(f, bg=fundo)
        txt.pack(side="left", fill="x", expand=True)
        tk.Label(txt, text=g["nome"], font=(FONTE, 12, "bold"), bg=fundo, anchor="w").pack(fill="x")
        sit = "tocando agora" if g["tocando"] else ("aberto" if g["pids"] else "fechado — a escolha vale quando ele abrir")
        tk.Label(txt, text=f"{os.path.basename(g['exe'])} • {sit}", font=(FONTE, 9), bg=fundo, fg=COR["cinza"], anchor="w").pack(fill="x")
        for fluxo, titulo in ((C.SAIDA, "🔊 Saída"), (C.ENTRADA, "🎤 Entrada")):
            valores, rot = self._opcoes(fluxo)
            atual = (regra or {}).get("saida" if fluxo == C.SAIDA else "entrada")
            if atual is None and not regra and g["pids"]:
                atual = self.audio.dispositivo_do_app(g["pids"][0], fluxo)
            texto = rot.get(atual, SEGUIR) if atual else SEGUIR
            if texto not in valores:
                valores = valores + [texto]
            caixa = tk.Frame(f, bg=fundo)
            caixa.pack(side="left", padx=8)
            tk.Label(caixa, text=titulo, bg=fundo, fg=COR["cinza"], font=(FONTE, 9, "bold"), anchor="w").pack(fill="x")
            cb = ttk.Combobox(caixa, values=valores, state="readonly", width=34)
            cb.set(texto)
            cb.pack()
            cb.bind("<<ComboboxSelected>>", lambda e, cb=cb, fl=fluxo, rt=rot: self._escolher_app(k, g, fl, cb.get(), rt))
        if regra:
            ttk.Button(f, text="✕ Esquecer", command=lambda: self._esquecer(k, g)).pack(side="left", padx=(8, 0))

    def _escolher_app(self, k, g, fluxo, texto, rot):
        dev_id = None if texto == SEGUIR else next((i for i, t in rot.items() if t == texto), None)
        r = self.regras.setdefault(k, {"exe": g["exe"], "nome": g["nome"], "saida": None, "entrada": None})
        r["saida" if fluxo == C.SAIDA else "entrada"] = dev_id
        self._salvar_regras()
        pids = C.mapa_processos().get(k, [])
        aceitos, erros = 0, []
        for pid in pids:
            # apps com vários processos (navegadores) têm processos isolados que o Windows recusa;
            # basta um aceitar, porque o Windows guarda a escolha pelo programa
            try:
                self.audio.definir_para_app(pid, fluxo, dev_id)
                aceitos += 1
            except (OSError, RuntimeError) as ex:
                erros.append(str(ex))
            self.aplicados[(pid, fluxo)] = dev_id
        if pids and not aceitos:
            messagebox.showwarning("Som", "O Windows não aceitou a troca para este aplicativo:\n" + erros[0])
        alvo = "o padrão do Windows" if dev_id is None else texto
        self.app.status_msg(f"{g['nome']}: {FLUXO_NOME[fluxo]} → {alvo}{'' if pids else ' (vale quando o app abrir)'}. "
                            "Se o som não mudar, reabra o app.")
        self.recarregar_apps(forcar=True)

    def _esquecer(self, k, g):
        r = self.regras.pop(k, None)
        self._salvar_regras()
        for pid in C.mapa_processos().get(k, []):
            for fluxo, chave in ((C.SAIDA, "saida"), (C.ENTRADA, "entrada")):
                if r and r.get(chave):
                    try:
                        self.audio.definir_para_app(pid, fluxo, None)
                    except (OSError, RuntimeError):
                        pass
                self.aplicados.pop((pid, fluxo), None)
        self.app.status_msg(f"{g['nome']} voltou a seguir o padrão do Windows.")
        self.recarregar_apps(forcar=True)

    def _aplicar_regras(self, procs):
        """Reaplica as escolhas salvas em processos novos (ex.: o app foi aberto depois)."""
        for k, r in self.regras.items():
            for pid in procs.get(k, []):
                for fluxo, chave in ((C.SAIDA, "saida"), (C.ENTRADA, "entrada")):
                    dev_id = r.get(chave)
                    if dev_id and self.aplicados.get((pid, fluxo)) != dev_id:
                        try:
                            self.audio.definir_para_app(pid, fluxo, dev_id)
                        except (OSError, RuntimeError):
                            pass   # processo isolado que o Windows recusa: não tenta de novo
                        self.aplicados[(pid, fluxo)] = dev_id

    def _loop_apps(self):
        try:
            if self.regras or (self._visivel() and self._aba() == "apps"):
                self.recarregar_apps()
        finally:
            self.after(4000, self._loop_apps)

    def _dialogo_adicionar(self):
        grupos = {}
        for exe in C.processos_com_janela().values():
            grupos.setdefault(chave_exe(exe), exe)
        itens = sorted(((C.nome_amigavel(exe), exe) for exe in grupos.values()), key=lambda t: t[0].lower())
        dlg = tk.Toplevel(self)
        dlg.title("Adicionar aplicativo")
        dlg.geometry("520x480")
        dlg.transient(self.app)
        tk.Label(dlg, text="Escolha o aplicativo (aparecem os que estão abertos):", anchor="w").pack(fill="x", padx=12, pady=(12, 4))
        lb = tk.Listbox(dlg, font=(FONTE, 11), activestyle="none")
        lb.pack(fill="both", expand=True, padx=12)
        for nome, exe in itens:
            lb.insert("end", f"{nome}    —    {os.path.basename(exe)}")

        def adicionar():
            sel = lb.curselection()
            if not sel:
                return
            nome, exe = itens[sel[0]]
            self.regras.setdefault(chave_exe(exe), {"exe": exe, "nome": nome, "saida": None, "entrada": None})
            self._salvar_regras()
            dlg.destroy()
            self.recarregar_apps(forcar=True)
            self.app.status_msg(f"{nome} adicionado. Escolha a saída e a entrada dele.")

        lb.bind("<Double-Button-1>", lambda e: adicionar())
        ttk.Button(dlg, text="Adicionar", command=adicionar).pack(pady=10)
