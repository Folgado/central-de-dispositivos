"""🎮 Controllers: who is Player 1-4, choosing the main controller and disabling what gets in the way."""
from __future__ import annotations

import threading
import tkinter as tk
from tkinter import messagebox, ttk

from ..controles import acoes as A
from ..controles import dispositivos as D
from ..idioma import t
from ..tema import COR, FONTE, Destaque, cabecalho, dica

TIPOS = {"controle": t("Controller", "Controle"), "teclado-controle": t("Keyboard (controller mode)", "Teclado (modo controle)"),
         "mouse-controle": t("Mouse (controller mode)", "Mouse (modo controle)"),
         "virtual": t("Virtual controller", "Controle virtual"), "barramento": t("Software / driver", "Software / driver")}
VAGA_VIVA, VAGA_INTRUSO, VAGA_VAZIA, VAGA_OCUPADA = "#2ecc71", "#f1c40f", "#e3e6ea", "#e8f4ff"


def jogador(n) -> str:
    return t("Player {n}", "Jogador {n}", n=n)


class PaginaControles(tk.Frame):
    def __init__(self, pai, app):
        super().__init__(pai, bg=COR["fundo"])
        self.app = app
        self.lista: list[D.Dispositivo] = []
        self.por_iid: dict[str, D.Dispositivo] = {}
        self.ocupado = False
        self._vagas_ant: tuple = ()
        self._vivos_ant = None
        self._carregou = False

        cabecalho(self, t("🎮 Controllers", "🎮 Controles"),
                  t("See which controller is Player 1 and choose the main one. Press any button on a controller: "
                    "its slot lights up green.",
                    "Veja qual controle é o Jogador 1 e escolha o principal. Aperte qualquer botão num controle: "
                    "a posição dele acende em verde."))
        if not A.eh_admin():
            faixa = tk.Frame(self, bg=COR["laranja_claro"], padx=12, pady=8)
            faixa.pack(fill="x", pady=(0, 8))
            tk.Label(faixa, text=t("🔒 Read-only: Windows requires administrator rights to change the order or disable devices.",
                                   "🔒 Só leitura: para mudar a ordem ou desabilitar dispositivos, o Windows exige "
                                   "permissão de administrador."), bg=COR["laranja_claro"], fg=COR["laranja"],
                     font=(FONTE, 10, "bold")).pack(side="left")
            ttk.Button(faixa, text=t("Reopen as administrator", "Reabrir como administrador"), command=self._elevar).pack(side="right")

        self.destaque = Destaque(self, COR["verde"], t("PLAYER 1", "JOGADOR 1"), "★", tamanho=18)
        self.destaque.pack(fill="x", pady=(0, 6))
        vagas = tk.Frame(self, bg=COR["fundo"])
        vagas.pack(fill="x", pady=(0, 8))
        self.lbl_vagas = []
        for i in range(4):
            vagas.columnconfigure(i, weight=1)
            lb = tk.Label(vagas, text=f"{jogador(i + 1)}\n{t('empty', 'vazio')}", bg=VAGA_VAZIA, fg=COR["texto"],
                          justify="left", anchor="w", padx=10, pady=6, font=(FONTE, 10, "bold"), wraplength=220)
            lb.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 6, 0))
            self.lbl_vagas.append(lb)

        quadro = tk.Frame(self, bg=COR["fundo"])
        quadro.pack(fill="both", expand=True)
        cols = ("jog", "nome", "tipo", "con", "estado")
        self.tree = ttk.Treeview(quadro, columns=cols, show="headings", selectmode="browse", height=7)
        for c, titulo, larg, estica in (("jog", t("Player", "Jogador"), 115, False), ("nome", t("Device", "Dispositivo"), 420, True),
                                        ("tipo", t("Type", "Tipo"), 170, False), ("con", t("Connection", "Conexão"), 90, False),
                                        ("estado", t("Status", "Estado"), 120, False)):
            self.tree.heading(c, text=titulo)
            self.tree.column(c, width=larg, stretch=estica, anchor="w")
        sb = ttk.Scrollbar(quadro, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.tag_configure("desab", foreground="#6b7280", background="#f1f2f4")
        self.tree.tag_configure("intruso", background="#fff4d6")
        self.tree.tag_configure("vivo", background="#c9f7d8")
        self.tree.tag_configure("j1", font=(FONTE, 11, "bold"), foreground=COR["verde"])
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._mostrar_detalhe())

        det = tk.Frame(self, bg=COR["branco"], highlightthickness=1, highlightbackground=COR["borda"], padx=12, pady=10)
        det.pack(fill="x", pady=(8, 0))
        self.det_nome = tk.Label(det, font=(FONTE, 11, "bold"), bg=COR["branco"], anchor="w", wraplength=900)
        self.det_nome.pack(fill="x")
        self.det_sug = tk.Label(det, bg=COR["branco"], fg="#444", anchor="w", justify="left", wraplength=900)
        self.det_sug.pack(fill="x", pady=(2, 0))
        self.det_tec = tk.Label(det, bg=COR["branco"], fg="#888", anchor="w", font=("Consolas", 8), wraplength=900)
        self.det_tec.pack(fill="x")
        bts = tk.Frame(det, bg=COR["branco"])
        bts.pack(fill="x", pady=(8, 0))
        self.bt_prio = ttk.Button(bts, text=t("★ Make Player 1", "★ Tornar Jogador 1"), style="Grande.TButton", command=self._prioridade)
        self.bt_desab = ttk.Button(bts, text=t("⏸ Disable", "⏸ Desabilitar"), command=self._desabilitar)
        self.bt_hab = ttk.Button(bts, text=t("▶ Re-enable", "▶ Reabilitar"), command=self._habilitar)
        for b in (self.bt_prio, self.bt_desab, self.bt_hab):
            b.pack(side="left", padx=(0, 8))

        base = tk.Frame(self, bg=COR["fundo"])
        base.pack(fill="x", pady=(8, 0))
        ttk.Button(base, text=t("⟳ Search again", "⟳ Procurar de novo"), command=self.atualizar).pack(side="left")
        ttk.Button(base, text=t("↩ Undo everything disabled here", "↩ Desfazer tudo que foi desabilitado aqui"),
                   command=self._desfazer).pack(side="left", padx=8)
        self.var_logon = tk.BooleanVar(value=False)
        ttk.Checkbutton(base, text=t("Keep this Player 1 when Windows starts", "Manter este Jogador 1 ao iniciar o Windows"),
                        variable=self.var_logon, command=self._logon).pack(side="left", padx=8)
        dica(self, t("★ Player 1 (what most games use)   ⚠ not a real controller (e.g. a keyboard in controller mode)   "
                     "⏸ disabled. Disabling can always be undone from this page.",
                     "★ Jogador 1 (o que a maioria dos jogos usa)   ⚠ não é um controle de verdade (ex.: teclado em modo "
                     "controle)   ⏸ desabilitado. Desabilitar é sempre reversível por esta tela."))
        self._mostrar_detalhe()
        self.after(100, self._loop_atividade)
        self.after(2500, self._loop_mudancas)
        self.after(1500, self.ao_mostrar)   # loads in the background for the Home summary

    # ------------------------------------------------------------ lifecycle
    def ao_mostrar(self):
        if not self._carregou:
            self._carregou = True
            self.var_logon.set(A.tarefa_existe())
            self.atualizar()

    def _visivel(self) -> bool:
        return self.winfo_ismapped() and self.app.state() != "withdrawn"

    def atualizar(self):
        if self.ocupado:
            return
        self.app.status_msg(t("Looking for controllers…", "Procurando controles…"))

        def tarefa():
            try:
                lista, erro = D.detectar(), None
            except Exception as ex:  # noqa: BLE001 — shown to the user
                lista, erro = [], str(ex)
            self.after(0, lambda: self._aplicar_lista(lista, erro))
        threading.Thread(target=tarefa, daemon=True).start()

    def _aplicar_lista(self, lista, erro):
        sel = self.tree.selection()
        self.lista = lista
        self.por_iid = {d.instance_id: d for d in lista}
        self.tree.delete(*self.tree.get_children())
        tem_real = any(d.tipo == "controle" and d.xinput and not d.desabilitado for d in lista)
        for d in lista:
            tags, icone = [], "   "
            if d.desabilitado:
                tags.append("desab")
                icone = "⏸ "
            elif tem_real and d.tipo in ("teclado-controle", "mouse-controle") and d.xinput:
                tags.append("intruso")
                icone = "⚠ "
            elif d.jogador == 1:
                icone = "★ "
            if d.jogador == 1 and not d.desabilitado:
                tags.append("j1")
            self.tree.insert("", "end", iid=d.instance_id, tags=tags, values=(
                icone + (jogador(d.jogador) if d.jogador else ("—" if not d.xinput else t("no slot", "sem posição"))),
                d.nome, TIPOS.get(d.tipo, d.tipo), d.conexao, d.estado))
        if sel and sel[0] in self.por_iid:
            self.tree.selection_set(sel[0])
        self._vagas_ant = tuple((v.jogador, v.vid, v.pid) for v in D.vagas_xinput())
        self._pintar_vagas(set())
        self._mostrar_detalhe()
        if erro:
            self.app.status_msg(t("Error while looking for controllers: {e}", "Erro ao procurar controles: {e}", e=erro))
        else:
            intrusos = [d for d in lista if d.jogador == 1 and d.tipo != "controle"]
            aviso = t("  ⚠ Player 1 is '{n}', not a real controller.", "  ⚠ O Jogador 1 é '{n}', não um controle de verdade.",
                      n=intrusos[0].nome) if intrusos else ""
            self.app.status_msg(t("{n} gaming device(s) found.", "{n} dispositivo(s) de jogo encontrados.", n=len(lista)) + aviso)

    def _pintar_vagas(self, vivos: set[int]):
        quem = {d.jogador: d for d in self.lista if d.jogador}
        ocupadas = {v[0] for v in self._vagas_ant}
        for i, lb in enumerate(self.lbl_vagas, start=1):
            d = quem.get(i)
            nome = d.nome.split(" — ")[0] if d else (t("(unidentified)", "(não identificado)") if i in ocupadas
                                                      else t("empty", "vazio"))
            cor = (VAGA_VIVA if i in vivos else VAGA_INTRUSO if d and d.tipo != "controle"
                   else VAGA_OCUPADA if i in ocupadas else VAGA_VAZIA)
            lb.configure(text=f"{'★ ' if i == 1 else ''}{jogador(i)}\n{nome}"
                         + (t("  ● pressing", "  ● apertando") if i in vivos else ""), bg=cor)
        d1 = quem.get(1)
        if d1:
            nome = d1.nome.split(" — ")[0]
            if d1.tipo == "controle":
                cor = COR["verde_vivo"] if 1 in vivos else COR["verde"]
                info = t("● pressing now", "● apertando agora") if 1 in vivos else t("✓ real controller", "✓ controle de verdade")
            else:
                cor = COR["laranja"]
                info = t("⚠ not a real controller\nselect yours and use “★ Make Player 1”",
                         "⚠ não é um controle de verdade\nselecione o seu e use “★ Tornar Jogador 1”")
        elif 1 in ocupadas:
            nome, cor = t("unidentified device", "dispositivo não identificado"), COR["laranja"]
            info = t("press a button on the controller to see if it's this one", "aperte um botão no controle para ver se é ele")
        else:
            nome, cor, info = t("no controller connected", "nenhum controle conectado"), COR["desligado"], ""
        self.destaque.definir(nome=nome, info=info, cor=cor)
        for d in self.lista:
            if self.tree.exists(d.instance_id):
                tags = [g for g in self.tree.item(d.instance_id, "tags") if g != "vivo"]
                if d.jogador in vivos:
                    tags.append("vivo")
                self.tree.item(d.instance_id, tags=tags)

    def _loop_atividade(self):
        if self._visivel() and self._carregou:
            vivos = {j for j in range(1, 5) if D.atividade(j)}
            if vivos != self._vivos_ant:
                self._vivos_ant = vivos
                self._pintar_vagas(vivos)
        self.after(90, self._loop_atividade)

    def _loop_mudancas(self):
        """A controller was plugged in/out: refresh the list by itself."""
        if self._carregou and not self.ocupado:
            atual = tuple((v.jogador, v.vid, v.pid) for v in D.vagas_xinput())
            if atual != self._vagas_ant:
                self.atualizar()
        self.after(2500, self._loop_mudancas)

    def resumo(self) -> tuple[str, str, str]:
        """(Player 1 name, situation, kind: ok | alerta | vazio) for the Home page."""
        vagas = D.vagas_xinput()
        if not self.lista:
            return ((t("controller connected", "controle conectado") if vagas else t("no controller connected", "nenhum controle conectado")),
                    t("{n} slot(s) in use", "{n} posição(ões) ocupada(s)", n=len(vagas)), "ok" if vagas else "vazio")
        d1 = next((d for d in self.lista if d.jogador == 1), None)
        if not d1:
            return t("no controller connected", "nenhum controle conectado"), "", "vazio"
        if d1.tipo == "controle":
            return d1.nome.split(" — ")[0], t("✓ controller", "✓ controle"), "ok"
        return d1.nome.split(" — ")[0], t("⚠ not a real controller", "⚠ não é um controle de verdade"), "alerta"

    # ------------------------------------------------------------ details and actions
    def _selecionado(self) -> D.Dispositivo | None:
        s = self.tree.selection()
        return self.por_iid.get(s[0]) if s else None

    def _mostrar_detalhe(self):
        d = self._selecionado()
        pode = A.eh_admin() and not self.ocupado
        if not d:
            self.det_nome.configure(text=t("Select a device in the list to see what you can do.",
                                           "Selecione um dispositivo na lista para ver o que dá para fazer."))
            self.det_sug.configure(text="")
            self.det_tec.configure(text="")
            for b in (self.bt_prio, self.bt_desab, self.bt_hab):
                b.state(["disabled"])
            return
        self.det_nome.configure(text=d.nome)
        self.det_sug.configure(text=d.sugestao)
        self.det_tec.configure(text=t("Windows name: {n}  ·  Class: {c}  ·  ID: {i}", "Nome no Windows: {n}  ·  Classe: {c}  ·  ID: {i}",
                                      n=d.nome_windows, c=d.classe, i=d.instance_id))
        self.bt_prio.state(["!disabled"] if pode and d.xinput and not d.desabilitado else ["disabled"])
        self.bt_desab.state(["!disabled"] if pode and not d.desabilitado else ["disabled"])
        self.bt_hab.state(["!disabled"] if pode and d.desabilitado else ["disabled"])

    def _rodar(self, titulo: str, func):
        self.ocupado = True
        self._mostrar_detalhe()
        self.app.config(cursor="watch")

        def alvo():
            try:
                res = func()
            except Exception as ex:  # noqa: BLE001
                res = (False, str(ex))
            self.after(0, lambda: self._fim(titulo, res))
        threading.Thread(target=alvo, daemon=True).start()

    def _fim(self, titulo, res):
        self.ocupado = False
        self.app.config(cursor="")
        ok, msg = res
        self.app.status_msg(msg)
        (messagebox.showinfo if ok else messagebox.showwarning)(titulo, msg)
        self.atualizar()

    def _prioridade(self):
        d = self._selecionado()
        if not d:
            return
        titulo = t("Make Player 1", "Tornar Jogador 1")
        est = A.carregar()
        est["prioridade"] = A.assinatura(d)
        if d.jogador == 1:   # already is: just remember it as the favorite
            A.salvar(est)
            messagebox.showinfo(titulo, t("'{n}' is already Player 1 and was saved as your favorite.",
                                          "'{n}' já é o Jogador 1 e ficou salvo como o seu preferido.", n=d.nome))
            return
        if not messagebox.askyesno(titulo, t("Make '{n}' Player 1?\n\nThe other controllers turn off for a few seconds and "
                                             "the chosen one reconnects, like unplugging and plugging the USB cable back in "
                                             "(a keyboard that emulates a controller reconnects too). It works even with "
                                             "games open. Don't use the controllers meanwhile.",
                                             "Fazer '{n}' virar o Jogador 1?\n\nOs outros controles desligam por alguns "
                                             "segundos e o escolhido reconecta, como tirar e pôr o cabo USB (um teclado que "
                                             "imita controle também reconecta). Funciona mesmo com jogos abertos. Não use os "
                                             "controles enquanto isso.", n=d.nome)):
            return
        A.salvar(est)
        prog = lambda m: self.after(0, lambda: self.app.status_msg(m))  # noqa: E731
        self._rodar(titulo, lambda: A.dar_prioridade(d, self.lista, progresso=prog))

    def _desabilitar(self):
        d = self._selecionado()
        if not d:
            return
        extra = ""
        if d.tipo == "barramento":
            extra = t("\n\nWarning: this is a software component. ", "\n\nAtenção: isto é um componente de software. ") + d.sugestao
        if d.tipo == "controle" and len([x for x in self.lista if x.tipo == "controle" and not x.desabilitado]) <= 1:
            extra += t("\n\nWarning: this seems to be your only active controller.",
                       "\n\nAtenção: este parece ser o seu único controle ativo.")
        titulo = t("Disable", "Desabilitar")
        if messagebox.askyesno(titulo, t("Disable '{n}'?\n\nIt stays disabled until you re-enable it here (even after "
                                         "restarting the PC).", "Desabilitar '{n}'?\n\nFica desabilitado até você reabilitar "
                                         "aqui (mesmo depois de reiniciar o PC).", n=d.nome) + extra):
            self._rodar(titulo, lambda: (lambda r: (r[0], t("'{n}' disabled.", "'{n}' desabilitado.", n=d.nome) if r[0] else r[1]))(
                A.desabilitar(d)))

    def _habilitar(self):
        d = self._selecionado()
        if d:
            self._rodar(t("Re-enable", "Reabilitar"), lambda: (lambda r: (
                r[0], t("'{n}' re-enabled.", "'{n}' reabilitado.", n=d.nome) if r[0] else r[1]))(A.habilitar(d.instance_id)))

    def _desfazer(self):
        titulo = t("Undo", "Desfazer")
        itens = A.carregar()["desabilitados_pelo_programa"]
        if not itens:
            messagebox.showinfo(titulo, t("Nothing to undo: this program hasn't disabled any device.",
                                          "Nada a desfazer: nenhum dispositivo foi desabilitado por este programa."))
            return
        nomes = "\n".join(f"• {v.get('nome', k)}" for k, v in itens.items())
        if not A.eh_admin():
            messagebox.showwarning(titulo, t("Reopen as administrator to re-enable:\n\n", "Reabra como administrador para reabilitar:\n\n") + nomes)
        elif messagebox.askyesno(titulo, t("Re-enable these devices?\n\n", "Reabilitar estes dispositivos?\n\n") + nomes):
            self._rodar(titulo, lambda: (lambda e: (not e, t("Everything re-enabled.", "Tudo reabilitado.") if not e else "\n".join(e)))(
                A.desfazer_tudo()))

    def _logon(self):
        titulo = t("Start with Windows", "Iniciar com o Windows")
        if not A.eh_admin():
            messagebox.showwarning(titulo, t("Reopen as administrator to change this option.",
                                             "Reabra como administrador para mudar esta opção."))
            self.var_logon.set(A.tarefa_existe())
            return
        if self.var_logon.get():
            est = A.carregar()
            if not est.get("prioridade"):
                sel = self._selecionado()
                alvo = sel if sel and sel.xinput and sel.tipo == "controle" and not sel.desabilitado else \
                    next((d for d in self.lista if d.jogador == 1 and d.tipo == "controle"), None)
                if not alvo:
                    messagebox.showinfo(titulo, t("Select in the list the controller that should be Player 1 and tick again.",
                                                  "Selecione na lista o controle que deve ser o Jogador 1 e marque de novo."))
                    self.var_logon.set(False)
                    return
                est["prioridade"] = A.assinatura(alvo)
                A.salvar(est)
            ok, msg = A.criar_tarefa_logon()
            if ok:
                self.app.status_msg(t("'{n}' will be kept as Player 1 at every sign-in.",
                                      "'{n}' será mantido como Jogador 1 a cada logon.", n=est["prioridade"]["nome"]))
            else:
                messagebox.showerror(titulo, t("Windows refused to create the task:\n\n", "O Windows recusou criar a tarefa:\n\n") + msg)
        else:
            ok, msg = A.remover_tarefa_logon()
            self.app.status_msg(t("Sign-in reapply removed.", "Reaplicação no logon removida.") if ok
                                else t("Failed: {e}", "Falha: {e}", e=msg))
        self.var_logon.set(A.tarefa_existe())

    def _elevar(self):
        if messagebox.askyesno(t("Administrator", "Administrador"),
                               t("Reopen the program as administrator? Windows will ask for confirmation.",
                                 "Reabrir o programa como administrador? O Windows vai pedir confirmação.")):
            if A.reabrir_como_admin(["--ignorar-instancia"]):
                self.app.after(300, self.app.sair)
