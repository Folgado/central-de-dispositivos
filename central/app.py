"""Main window: navigation, tray icon, updates and running the routines."""
from __future__ import annotations

import queue
import sys
import threading
import time
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import messagebox, ttk

from . import CONGELADO, DADOS, VERSAO

ATUALIZA_PELO_GIT = not CONGELADO   # a frozen .exe can't update itself with git
from . import atualizador as U
from . import bandeja as B
from . import icone as I
from . import rotinas as R
from . import sistema as SIS
from .idioma import NOME, t
from .dados import Config, existem_antigos, ler_json, ANTIGOS, salvar_json
from .monitores import energia as M
from .som import audio_core as C
from .tema import COR, EMOJI, FONTE, JanelaAviso, aplicar_estilo

INTERVALO_OFF_S = 4        # depois de desligar, espera um pouco antes de checar se religaram
INTENCIONAL_S = 3          # alguém usando o PC de propósito (não só um esbarrão no mouse)
DURACOES = [(t("15 minutes", "15 minutos"), 15), (t("30 minutes", "30 minutos"), 30), (t("1 hour", "1 hora"), 60),
            (t("2 hours", "2 horas"), 120), (t("4 hours", "4 horas"), 240), (t("8 hours", "8 horas"), 480)]


def rotulo_audio(d) -> str:
    principal = d.adaptador or d.nome
    extra = f" ({d.descricao})" if d.descricao and d.descricao not in principal else ""
    return f"{principal}{extra}"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.cfg = Config()
        self.title(NOME)
        self.geometry("1240x820")
        self.minsize(1020, 640)
        aplicar_estilo(self)
        self.icone = I.garantir()
        try:
            self.iconbitmap(str(self.icone))
        except tk.TclError:
            pass

        C.iniciar_com()
        self.audio = C.Audio()
        self.rot = R.Rotinas(DADOS / "rotinas.json")
        self.rot.limpar_antigos(datetime.now().date())
        self._importar_antigos()

        # monitores: thread própria com a janela oculta do Windows
        self.eventos_tela: queue.Queue = queue.Queue()
        self.ctrl = M.Controle(ao_mudar=self.eventos_tela.put, nome_classe="CentralDispositivosTela")
        self.ctrl.iniciar()
        self.ultimo_off = 0.0
        self.acordou_em = None
        self.por_usuario = False
        self._religados = None
        self._aviso = None
        self.iniciado_em = time.monotonic()
        self.bandeja = None
        self._msg_import = getattr(self, "_msg_import", None)
        self.var_duracao = tk.StringVar(value=next((r for r, m in DURACOES if m == self.cfg.get("manual_min", 60)), DURACOES[2][0]))

        self._montar_ui()
        self.bandeja = B.Bandeja(NOME, t("Open {n}", "Abrir {n}", n=NOME), str(self.icone), "CentralDispositivosBandeja")
        if not self.bandeja.iniciar():
            self.bandeja = None
        self._avisou_bandeja = False
        self.protocol("WM_DELETE_WINDOW", self._fechar)
        self.ir("inicio")
        self.after(300, self._loop_rapido)
        self.after(1000, self._loop_segundo)
        if ATUALIZA_PELO_GIT and self.cfg.get("verificar_atualizacoes", True):
            self.after(2500, lambda: self.verificar_atualizacao(silencioso=True))

    # ------------------------------------------------------------ layout
    def _montar_ui(self):
        from .paginas import apoio, config, controles, inicio, monitores, rotinas, som

        lateral = tk.Frame(self, bg=COR["lateral"], width=220)
        lateral.pack(side="left", fill="y")
        lateral.pack_propagate(False)
        topo = tk.Frame(lateral, bg=COR["lateral"], padx=16, pady=18)
        topo.pack(fill="x")
        tk.Label(topo, text="🎛", font=(EMOJI, 22), bg=COR["lateral"], fg="white").pack(side="left")
        tk.Label(topo, text=t("Device\nHub", "Central de\nDispositivos"), font=(FONTE, 12, "bold"), bg=COR["lateral"], fg="white",
                 justify="left").pack(side="left", padx=(8, 0))

        self.paginas: dict[str, tk.Frame] = {}
        self.botoes_nav: dict[str, tk.Label] = {}
        conteudo = tk.Frame(self, bg=COR["fundo"])
        conteudo.pack(side="left", fill="both", expand=True)
        self.faixa_upd = tk.Frame(conteudo, bg="#fff4d6", padx=16, pady=6)
        self.lbl_upd = tk.Label(self.faixa_upd, bg="#fff4d6", fg="#6b4e00", font=(FONTE, 10, "bold"))
        self.lbl_upd.pack(side="left")
        ttk.Button(self.faixa_upd, text=t("Update now", "Atualizar agora"), command=self.atualizar_programa).pack(side="left", padx=10)
        self.area = tk.Frame(conteudo, bg=COR["fundo"], padx=22, pady=16)
        self.area.pack(fill="both", expand=True)
        base = tk.Frame(conteudo, bg=COR["fundo"], padx=22, pady=4)
        base.pack(fill="x")
        self.status = tk.Label(base, text="", bg=COR["fundo"], fg=COR["cinza"], anchor="w")
        self.status.pack(side="left", fill="x", expand=True)

        itens = [("inicio", "🏠", t("Home", "Início"), inicio.PaginaInicio),
                 ("controles", "🎮", t("Controllers", "Controles"), controles.PaginaControles),
                 ("som", "🔊", t("Sound", "Som"), som.PaginaSom),
                 ("monitores", "🖥", t("Monitors", "Monitores"), monitores.PaginaMonitores),
                 ("rotinas", "⏰", t("Routines", "Rotinas"), rotinas.PaginaRotinas),
                 ("config", "⚙", t("Settings", "Configurações"), config.PaginaConfig),
                 ("apoio", "💜", t("Support the project", "Apoiar o projeto"), apoio.PaginaApoio)]
        for chave, ic, nome, classe in itens:
            lb = tk.Label(lateral, text=f"  {ic}   {nome}", font=(FONTE, 11), bg=COR["lateral"], fg=COR["lateral_txt"],
                          anchor="w", padx=12, pady=10, cursor="hand2")
            lb.pack(fill="x", padx=8, pady=1)
            lb.bind("<Button-1>", lambda e, c=chave: self.ir(c))
            lb.bind("<Enter>", lambda e, l=lb, c=chave: l.configure(bg=COR["lateral_ativo"]) if c != self.pagina_atual else None)
            lb.bind("<Leave>", lambda e, l=lb, c=chave: l.configure(bg=COR["lateral"]) if c != self.pagina_atual else None)
            self.botoes_nav[chave] = lb
            self.paginas[chave] = classe(self.area, self)
        self.pagina_atual = None

        rod = tk.Frame(lateral, bg=COR["lateral"], padx=16, pady=14)
        rod.pack(side="bottom", fill="x")
        versao = t("version {v}", "versão {v}", v=VERSAO) + (f" • {U.versao_local()}" if ATUALIZA_PELO_GIT else "")
        self.lbl_versao = tk.Label(rod, text=versao, font=(FONTE, 8), bg=COR["lateral"], fg=COR["lateral_txt"], anchor="w")
        self.lbl_versao.pack(fill="x")
        if ATUALIZA_PELO_GIT:
            b = tk.Label(rod, text=t("⟳  Update program", "⟳  Atualizar programa"), font=(FONTE, 10, "bold"), bg=COR["lateral_ativo"], fg="white",
                         padx=10, pady=6, cursor="hand2")
            b.pack(fill="x", pady=(6, 0))
            b.bind("<Button-1>", lambda e: self.verificar_atualizacao(silencioso=False))

    def ir(self, chave: str):
        if self.pagina_atual == chave:
            return
        if self.pagina_atual:
            self.paginas[self.pagina_atual].pack_forget()
            self.botoes_nav[self.pagina_atual].configure(bg=COR["lateral"], fg=COR["lateral_txt"], font=(FONTE, 11))
        self.pagina_atual = chave
        self.status_msg("")
        self.botoes_nav[chave].configure(bg=COR["realce"], fg="white", font=(FONTE, 11, "bold"))
        pag = self.paginas[chave]
        pag.pack(fill="both", expand=True)
        if hasattr(pag, "ao_mostrar"):
            pag.ao_mostrar()

    def status_msg(self, msg: str):
        self.status.configure(text=msg)

    @property
    def duracao_min(self) -> int:
        return dict(DURACOES).get(self.var_duracao.get(), 60)

    def guardar_duracao(self):
        self.cfg["manual_min"] = self.duracao_min
        self.cfg.salvar()

    # ------------------------------------------------------------ importação única dos programas antigos
    def _importar_antigos(self):
        if self.cfg.get("importado") or self.rot.lista or not existem_antigos():
            return
        n = self.rot.importar_antigos()
        regras = ler_json(ANTIGOS["regras_audio"], None)
        if regras:
            salvar_json(DADOS / "regras_audio.json", regras)
        controles = ler_json(ANTIGOS["controles"], None)
        if controles and not (DADOS / "controles" / "estado.json").exists():
            salvar_json(DADOS / "controles" / "estado.json", controles)
        self.cfg["importado"] = True
        self.cfg.salvar()
        self._msg_import = (t("Imported from the old programs: {n} routine(s)", "Importado dos programas antigos: {n} rotina(s)", n=n)
                            + (t(" and per-app sound choices.", " e escolhas de som por aplicativo.") if regras else "."))

    # ------------------------------------------------------------ som (efeito das rotinas)
    def _aplicar_som(self, dev_id, original, modo, volume):
        if modo == "mudo":
            self.audio.definir_volume(dev_id, mudo=True)
            return
        alvo = min(original["nivel"], volume / 100)
        self.audio.definir_volume(dev_id, nivel=alvo)
        if self.audio.obter_volume(dev_id)[1] > alvo + 0.01:   # aparelho que ignora o volume do Windows: mudo
            self.audio.definir_volume(dev_id, mudo=True)

    def ativar_som(self, r, noite, fim):
        som = (r or {}).get("som") or R.efeito_som()
        originais = {}
        for d in self.audio.listar(C.SAIDA, C.ATIVO):
            try:
                mudo, nivel = self.audio.obter_volume(d.id)
                originais[d.id] = {"mudo": mudo, "nivel": nivel, "nome": rotulo_audio(d)}
                self._aplicar_som(d.id, originais[d.id], som.get("modo", "mudo"), som.get("volume", 15))
            except OSError:
                pass
        self.rot.marcar_ativa("som", r, noite, fim, originais=originais, modo=som.get("modo", "mudo"),
                              volume=som.get("volume", 15))
        self.status_msg(t("{name}: {n} sound output(s) silenced until {time}.", "{name}: {n} saída(s) de som silenciadas até {time}.",
                          name=(r or {}).get("nome") or t("Now", "Agora"), n=len(originais), time=f"{fim:%H:%M}"))
        self.atualizar_paginas()

    def encerrar_som(self, pular: bool):
        if not self.rot.ativa("som"):
            return
        ativa = self.rot.marcar_encerrada("som", pular, datetime.now())
        voltaram = 0
        for dev_id, o in (ativa.get("originais") or {}).items():
            try:
                self.audio.definir_volume(dev_id, mudo=o["mudo"], nivel=o["nivel"])
                voltaram += 1
            except OSError:
                pass
        volta = t("{n} output(s) back to their original volume.", "{n} saída(s) voltaram ao volume original.", n=voltaram)
        self.status_msg(t("Sound is back: ", "Som de volta: ") + volta)
        if self.bandeja and voltaram:
            self.bandeja.aviso(t("🔔 Sound is back", "🔔 Som de volta"), volta)
        self.atualizar_paginas()

    def _som_novos_aparelhos(self):
        ativa = self.rot.ativa("som")
        if not ativa:
            return
        novos = False
        for d in self.audio.listar(C.SAIDA, C.ATIVO):
            if d.id not in ativa["originais"]:
                try:
                    mudo, nivel = self.audio.obter_volume(d.id)
                    ativa["originais"][d.id] = {"mudo": mudo, "nivel": nivel, "nome": rotulo_audio(d)}
                    self._aplicar_som(d.id, ativa["originais"][d.id], ativa.get("modo", "mudo"), ativa.get("volume", 15))
                    novos = True
                except OSError:
                    pass
        if novos:
            self.rot.salvar()

    def silenciar_agora(self):
        self.ativar_som(None, None, datetime.now() + timedelta(minutes=self.duracao_min))

    # ------------------------------------------------------------ monitores (efeito das rotinas)
    def desligar_monitores_uma_vez(self):
        self.status_msg(t("Turning the monitors off… (move the mouse to turn them back on)",
                          "Desligando os monitores… (mexa no mouse para religar)"))
        self.after(1200, self.ctrl.desligar)   # tempo para soltar o mouse sem religar na hora

    def desligar_monitores_por(self):
        self.ativar_monitores(None, None, datetime.now() + timedelta(minutes=self.duracao_min), atraso_ms=1200)

    def ativar_monitores(self, r, noite, fim, atraso_ms: int = 0):
        regras = dict((r or {}).get("monitores") or R.efeito_monitores())
        self.rot.marcar_ativa("monitores", r, noite, fim, regras=regras)
        self.ctrl.manter_pc_acordado(bool(self.cfg.get("manter_pc_acordado", True)))
        self.status_msg(t("{name}: monitors off until {time}.", "{name}: monitores desligados até {time}.",
                          name=(r or {}).get("nome") or t("Now", "Agora"), time=f"{fim:%H:%M}"))
        self._desligar_tela(atraso_ms)
        self.atualizar_paginas()

    def _desligar_tela(self, atraso_ms: int = 0):
        self.ultimo_off = time.monotonic() + atraso_ms / 1000
        self.acordou_em = None
        if atraso_ms:
            self.after(atraso_ms, self.ctrl.desligar)
        else:
            self.ctrl.desligar()

    def encerrar_monitores(self, pular: bool, religar: bool = True):
        ativa = self.rot.ativa("monitores")
        if not ativa:
            return
        self.rot.marcar_encerrada("monitores", pular, datetime.now())
        self.ctrl.manter_pc_acordado(False)
        self._fechar_religados()
        self.acordou_em = None
        religar = religar and (ativa.get("regras") or {}).get("religar_no_fim", True)
        if religar and self.ctrl.estado != M.LIGADA:
            self.ctrl.religar()
        self.status_msg(t("{name}: monitors released", "{name}: monitores liberados", name=ativa.get("nome") or "")
                        + (t(" and turned back on.", " e religados.") if religar else "."))
        self.atualizar_paginas()

    def _vigiar_monitores(self):
        """Enquanto a rotina está ativa: se os monitores voltaram, desliga de novo conforme as regras."""
        ativa = self.rot.ativa("monitores")
        if not ativa:
            return
        agora = time.monotonic()
        if agora < self.ultimo_off:
            return
        ocioso = M.ocioso_s()
        ultima_entrada = agora - ocioso
        if self.ctrl.notificacoes and self.ctrl.estado is not None:
            ligada = self.ctrl.estado != M.DESLIGADA
        else:
            ligada = ultima_entrada > self.ultimo_off + 1
        if not ligada:
            self.acordou_em = None
            self._fechar_religados()
            return
        if agora - self.ultimo_off < INTERVALO_OFF_S:
            return
        if self.acordou_em is None:
            self.acordou_em = agora
            nossa = abs(ultima_entrada - self.ctrl.religado_por_nos_em) < 2
            self.por_usuario = ocioso < 5 and not nossa
        regras = ativa.get("regras") or R.efeito_monitores()
        intencional = self.por_usuario and ultima_entrada - self.acordou_em >= INTENCIONAL_S
        respeitar = regras.get("ao_mexer") == "respeitar" and intencional
        limite = int(regras.get("espera_min", 5)) * 60 if respeitar else int(regras.get("espera_s", 15))
        parado = min(ocioso, agora - self.acordou_em)
        if self.por_usuario:
            self._mostrar_religados(ativa, limite - parado, respeitar)
        if parado >= limite:
            self._fechar_religados()
            self._desligar_tela()

    def _mostrar_religados(self, ativa, falta_s: float, respeitar: bool):
        top = self._religados
        if not (top and top.winfo_exists()):
            cor = COR["noite"]
            top = self._religados = tk.Toplevel(self)
            top.title(t("{n} — monitors turned back on", "{n} — monitores religados", n=NOME))
            top.configure(bg=cor, padx=26, pady=20)
            top.resizable(False, False)
            top.attributes("-topmost", True)
            fim = datetime.fromisoformat(ativa["fim"])
            tk.Label(top, text=t("🌙  {name} active until {time}", "🌙  {name} ativa até {time}", name=ativa.get("nome") or "",
                                 time=f"{fim:%H:%M}"), font=(FONTE, 17, "bold"),
                     bg=cor, fg="white").pack(anchor="w")
            top.lbl = tk.Label(top, text="", font=(FONTE, 12, "bold"), bg=cor, fg=COR["amarelo"], justify="left")
            top.lbl.pack(anchor="w", pady=(6, 14))
            bts = tk.Frame(top, bg=cor)
            bts.pack(fill="x")
            ops = [(t("🌙  Turn off now", "🌙  Desligar agora"), lambda: (self._fechar_religados(), self._desligar_tela(800)))]
            r = self.rot.rotina(ativa.get("rotina"))
            if r and ativa.get("noite"):
                noite = datetime.fromisoformat(ativa["noite"]).date()

                def pausar():
                    self.encerrar_monitores(pular=False, religar=False)
                    novo = self.rot.adiar(r, noite, 30)
                    self.status_msg(t("Paused: the monitors turn off again at {time}.", "Pausado: os monitores desligam de novo às {time}.",
                                     time=f"{novo:%H:%M}"))
                    self.atualizar_paginas()
                ops.append((t("⏸  Pause 30 min", "⏸  Pausar 30 min"), pausar))
            ops.append((t("☀  Stop for today", "☀  Encerrar por hoje"), lambda: self.encerrar_monitores(pular=True)))
            for rotulo, cmd in ops:
                tk.Button(bts, text=rotulo, command=cmd, font=(FONTE, 11, "bold"), bg="white", fg=cor, relief="flat",
                          padx=14, pady=8, cursor="hand2").pack(side="left", padx=(0, 10))
            top.protocol("WM_DELETE_WINDOW", lambda: None)   # some sozinha ao desligar de novo
            top.update_idletasks()
            top.geometry(f"+{(top.winfo_screenwidth() - top.winfo_width()) // 2}+{(top.winfo_screenheight() - top.winfo_height()) // 3}")
        falta = max(0, int(falta_s + 0.99))
        quando = f"{falta // 60}:{falta % 60:02d}" if falta >= 60 else f"{falta} s"
        txt = (t("You're using the PC: the monitors turn off {w} after you stop.",
                 "Você está usando o PC: os monitores desligam {w} depois que você parar.", w=quando) if respeitar
               else t("The monitors turn off again in {w} if nobody moves.",
                      "Os monitores desligam de novo em {w} se ninguém mexer.", w=quando))
        if top.lbl.cget("text") != txt:
            top.lbl.configure(text=txt)

    def _fechar_religados(self):
        if self._religados and self._religados.winfo_exists():
            self._religados.destroy()
        self._religados = None

    # ------------------------------------------------------------ rotinas: aviso único antes de começar
    def _avisar(self, r, noite, ini, fim):
        if self._aviso and self._aviso.winfo_exists():
            self._aviso.destroy()
        minutos = max(1, round((ini - datetime.now()).total_seconds() / 60))

        def adiar(m):
            for ef in R.EFEITOS:
                if (self.rot.ativa(ef) or {}).get("rotina") == r["id"]:
                    (self.encerrar_som if ef == "som" else self.encerrar_monitores)(pular=False)
            novo = self.rot.adiar(r, noite, m)
            self.status_msg(t("Today's “{name}” cancelled (postponing would pass its end).",
                              "“{name}” de hoje cancelada (adiar passaria do fim).", name=r["nome"]) if novo >= fim
                            else t("“{name}” postponed to {time}.", "“{name}” adiada para {time}.", name=r["nome"],
                                   time=f"{novo:%H:%M}"))
            self.atualizar_paginas()

        def desativar():
            ativou = False
            for ef in R.EFEITOS:
                if (self.rot.ativa(ef) or {}).get("rotina") == r["id"]:
                    (self.encerrar_som if ef == "som" else self.encerrar_monitores)(pular=True)
                    ativou = True
            if not ativou:
                self.rot.pular(r, noite)
            self.status_msg(t("“{name}” turned off for today.", "“{name}” desativada por hoje.", name=r["nome"]))
            self.atualizar_paginas()

        self._aviso = JanelaAviso(
            self, t("⏰  {name} in {m} minute(s)", "⏰  {name} em {m} minuto(s)", name=r["nome"], m=minutos),
            t("At {start}: {effects}, until {end}. The PC stays on and everything keeps running.",
              "Às {start}: {effects}, até {end}. O PC continua ligado e tudo segue rodando.",
              start=f"{ini:%H:%M}", effects=R.texto_efeitos(r), end=f"{fim:%H:%M}"),
            ini, [(t("⏰  Postpone 15 min", "⏰  Adiar 15 min"), lambda: adiar(15)),
                  (t("⏰  Postpone 1 hour", "⏰  Adiar 1 hora"), lambda: adiar(60)),
                  (t("🚫  Skip today", "🚫  Desativar hoje"), desativar), ("OK", None)], icone_janela=str(self.icone))
        if self.bandeja:
            self.bandeja.aviso(t("⏰ {name} in {m} min", "⏰ {name} em {m} min", name=r["nome"], m=minutos),
                               t("{effects} at {start}.", "{effects} às {start}.", effects=R.texto_efeitos(r),
                                 start=f"{ini:%H:%M}"))

    def _passo_rotinas(self):
        for acao in self.rot.passo(datetime.now()):
            tipo = acao[0]
            if tipo == "avisar":
                self._avisar(*acao[1:])
            elif tipo == "encerrar":
                (self.encerrar_som if acao[1] == "som" else self.encerrar_monitores)(pular=False)
            elif tipo == "estender":
                _, ef, r, noite, fim = acao
                self.rot.estender(ef, r, noite, fim)
                self.atualizar_paginas()
            elif tipo == "ativar":
                _, ef, r, noite, fim = acao
                if ef == "monitores" and time.monotonic() - self.iniciado_em < 60:
                    # o programa acabou de abrir no meio da rotina: dá 1 minuto (com aviso) antes de desligar a tela
                    ini = datetime.now().replace(microsecond=0) + timedelta(minutes=1)
                    self.rot.adiar_para(r, noite, ini)
                    self.rot.d["avisados"].append(f"{self.rot.chave(r, noite)}@{ini.isoformat(timespec='minutes')}")
                    self._avisar(r, noite, ini, fim)
                elif ef == "som":
                    self.ativar_som(r, noite, fim)
                else:
                    self.ativar_monitores(r, noite, fim)

    # ------------------------------------------------------------ laços
    def _loop_rapido(self):
        """Medidores de som, controles ao vivo e vigia dos monitores (a cada 300 ms)."""
        try:
            pag = self.paginas.get(self.pagina_atual)
            if self.state() != "withdrawn" and hasattr(pag, "tic"):
                pag.tic()
            mudou = False
            while not self.eventos_tela.empty():
                self.eventos_tela.get_nowait()
                mudou = True
            self._vigiar_monitores()
            if mudou:
                self.atualizar_paginas()
            self._loop_bandeja()
        except Exception as ex:   # o laço nunca pode morrer
            self.status_msg(t("Error: {e}", "Erro: {e}", e=ex))
        self.after(300, self._loop_rapido)

    def _loop_segundo(self):
        try:
            self._passo_rotinas()
            self._som_novos_aparelhos()
            pag = self.paginas.get(self.pagina_atual)
            if self.state() != "withdrawn" and hasattr(pag, "a_cada_segundo"):
                pag.a_cada_segundo()
            if int(time.monotonic()) % 5 == 0:
                self._atualizar_bandeja()
            if getattr(self, "_msg_import", None):
                self.status_msg(self._msg_import)
                self._msg_import = None
        except Exception as ex:
            self.status_msg(t("Error: {e}", "Erro: {e}", e=ex))
        self.after(1000, self._loop_segundo)

    def atualizar_paginas(self):
        for p in self.paginas.values():
            if hasattr(p, "atualizar_estado"):
                try:
                    p.atualizar_estado()
                except Exception:   # uma página com problema não pode travar as outras
                    pass
        self._atualizar_bandeja()

    # ------------------------------------------------------------ bandeja
    def _atualizar_bandeja(self):
        if not self.bandeja:
            return
        itens = [(t("Default sound output", "Saída de som padrão"), None, False)]
        try:
            saidas = self.audio.listar(C.SAIDA, C.ATIVO)
        except OSError:
            saidas = []
        for d in saidas:
            itens.append((f"   {d.icone} {rotulo_audio(d)}", f"saida:{d.id}", d.padrao))
        itens.append(None)
        itens.append((t("🔔 Bring the sound back now", "🔔 Devolver o som agora"), "som_off", False) if self.rot.ativa("som")
                     else (t("🔇 Silence for {d}", "🔇 Silenciar por {d}", d=self.var_duracao.get()), "som_on", False))
        itens.append((t("☀ Turn the monitors back on", "☀ Religar os monitores"), "mon_off", False)
                     if self.rot.ativa("monitores") else (t("🌙 Turn the monitors off now", "🌙 Desligar os monitores agora"),
                                                          "mon_uma", False))
        self.bandeja.itens = itens
        padrao = next((rotulo_audio(d) for d in saidas if d.padrao), "—")
        rotulo_som = t("Sound", "Som")
        self.bandeja.atualizar_dica(f"{NOME}\n{rotulo_som}: {padrao}\n{self.rot.descricao(datetime.now())}"[:127])

    def _loop_bandeja(self):
        if self.bandeja:
            while not self.bandeja.acoes.empty():
                acao = self.bandeja.acoes.get_nowait()
                if acao == "abrir":
                    self.mostrar()
                elif acao == "sair":
                    self.sair()
                    return
                elif acao.startswith("saida:"):
                    self.audio.definir_padrao(acao.split(":", 1)[1], (C.CONSOLE, C.MULTIMIDIA))
                    self.atualizar_paginas()
                elif acao == "som_on":
                    self.silenciar_agora()
                elif acao == "som_off":
                    self.encerrar_som(pular=True)
                elif acao == "mon_uma":
                    self.desligar_monitores_uma_vez()
                elif acao == "mon_off":
                    self.encerrar_monitores(pular=True)
        if SIS.pediram_para_mostrar():
            self.mostrar()

    def _fechar(self):
        if not (self.bandeja and self.cfg.get("fechar_para_bandeja", True)):
            self.sair()
            return
        self.withdraw()
        if not self._avisou_bandeja:
            self._avisou_bandeja = True
            self.bandeja.aviso(t("{n} is still running", "{n} continua aberto", n=NOME),
                               t("Click the icon to open it. Right-click: shortcuts or Exit.",
                                 "Clique no ícone para abrir. Botão direito: atalhos ou Sair."))

    def mostrar(self):
        self.deiconify()
        self.state("normal")
        self.lift()
        self.focus_force()
        self.attributes("-topmost", True)
        self.after(400, lambda: self.attributes("-topmost", False))

    def sair(self):
        if self.rot.ativa("som"):
            self.encerrar_som(pular=False)   # nunca deixa o som mudo ao fechar o programa
        if self.rot.ativa("monitores"):
            self.encerrar_monitores(pular=False)
        if self.bandeja:
            self.bandeja.remover()
        self.ctrl.parar()
        try:
            self.audio.fechar()
        finally:
            self.destroy()

    # ------------------------------------------------------------ atualização do programa
    def verificar_atualizacao(self, silencioso: bool):
        if not silencioso:
            self.status_msg(t("Checking the repository…", "Consultando o repositório…"))

        def tarefa():
            s = U.verificar()
            self.after(0, lambda: self._situacao(s, silencioso))
        threading.Thread(target=tarefa, daemon=True).start()

    def _situacao(self, s, silencioso: bool):
        self.lbl_versao.configure(text=t("version {v}", "versão {v}", v=VERSAO) + f" • {s.versao}")
        if s.atras > 0:
            self.lbl_upd.configure(text=t("New version available: {v} ({n} change(s)).", "Nova versão disponível: {v} ({n} mudança(s)).",
                                           v=s.remota, n=s.atras))
            self.faixa_upd.pack(fill="x", before=self.area)
        else:
            self.faixa_upd.pack_forget()
        if silencioso:
            return
        self.status_msg("")
        if s.erro or not s.disponivel:
            messagebox.showwarning(t("Update", "Atualizar"), s.erro or t("Updates are unavailable for this copy.",
                                                                        "Atualização indisponível nesta cópia."))
        elif s.atras == 0:
            messagebox.showinfo(t("Update", "Atualizar"), t("You already have the latest version ({v}).",
                                                            "Você já está na versão mais recente ({v}).", v=s.versao))
        else:
            self.atualizar_programa()

    def atualizar_programa(self):
        if not messagebox.askyesno(t("Update", "Atualizar"), t("Download the new version and restart the program?",
                                                               "Baixar a versão nova e reiniciar o programa?")):
            return
        self.status_msg(t("Downloading the update…", "Baixando atualização…"))

        def tarefa():
            ok, msg = U.atualizar()
            self.after(0, lambda: self._fim_atualizacao(ok, msg))
        threading.Thread(target=tarefa, daemon=True).start()

    def _fim_atualizacao(self, ok: bool, msg: str):
        self.status_msg(msg)
        if not ok:
            messagebox.showwarning(t("Update", "Atualizar"), msg)
            return
        messagebox.showinfo(t("Update", "Atualizar"), msg + t("\n\nThe program will restart now.", "\n\nO programa vai reiniciar agora."))
        self.reiniciar()

    def reiniciar(self):
        """Restarts the program (after an update or a language change), restoring sound and monitors first."""
        if self.rot.ativa("som"):
            self.encerrar_som(pular=False)
        if self.rot.ativa("monitores"):
            self.encerrar_monitores(pular=False)
        if self.bandeja:
            self.bandeja.remover()
        U.reiniciar([a for a in sys.argv[1:] if a not in ("--minimizado", "--ignorar-instancia")] + ["--ignorar-instancia"])


def main() -> int:
    SIS.nitidez_dpi()
    if "--aplicar-controles" in sys.argv:   # tarefa agendada no logon (como administrador)
        from .controles import acoes as A
        A.log(f"apply: start (admin={A.eh_admin()}, {sys.executable})")
        if not A.eh_admin():   # never pop up a UAC prompt at sign-in
            A.log("apply: not elevated, nothing done")
            return 1
        return A.aplicar_salvo()
    if not SIS.instancia_unica():
        return 0
    app = App()
    if "--minimizado" in sys.argv:
        app.after(800, (lambda: app.withdraw()) if app.bandeja else app.iconify)
    app.mainloop()
    return 0
