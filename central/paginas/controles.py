"""🎮 Controles: quem é o Jogador 1-4, escolher o controle principal e desabilitar o que atrapalha."""
from __future__ import annotations

import threading
import tkinter as tk
from tkinter import messagebox, ttk

from ..controles import acoes as A
from ..controles import dispositivos as D
from ..tema import COR, FONTE, Destaque, cabecalho, dica

TIPOS = {"controle": "Controle", "teclado-controle": "Teclado (modo controle)",
         "mouse-controle": "Mouse (modo controle)", "virtual": "Controle virtual", "barramento": "Software / driver"}
VAGA_VIVA, VAGA_INTRUSO, VAGA_VAZIA, VAGA_OCUPADA = "#2ecc71", "#f1c40f", "#e3e6ea", "#e8f4ff"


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

        cabecalho(self, "🎮 Controles", "Veja qual controle é o Jogador 1 e escolha o principal. Aperte qualquer botão num "
                                        "controle: a posição dele acende em verde.")
        if not A.eh_admin():
            faixa = tk.Frame(self, bg=COR["laranja_claro"], padx=12, pady=8)
            faixa.pack(fill="x", pady=(0, 8))
            tk.Label(faixa, text="🔒 Só leitura: para mudar a ordem ou desabilitar dispositivos, o Windows exige "
                                 "permissão de administrador.", bg=COR["laranja_claro"], fg=COR["laranja"],
                     font=(FONTE, 10, "bold")).pack(side="left")
            ttk.Button(faixa, text="Reabrir como administrador", command=self._elevar).pack(side="right")

        self.destaque = Destaque(self, COR["verde"], "JOGADOR 1", "★", tamanho=18)
        self.destaque.pack(fill="x", pady=(0, 6))
        vagas = tk.Frame(self, bg=COR["fundo"])
        vagas.pack(fill="x", pady=(0, 8))
        self.lbl_vagas = []
        for i in range(4):
            vagas.columnconfigure(i, weight=1)
            lb = tk.Label(vagas, text=f"Jogador {i + 1}\nvazio", bg=VAGA_VAZIA, fg=COR["texto"], justify="left",
                          anchor="w", padx=10, pady=6, font=(FONTE, 10, "bold"), wraplength=220)
            lb.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 6, 0))
            self.lbl_vagas.append(lb)

        quadro = tk.Frame(self, bg=COR["fundo"])
        quadro.pack(fill="both", expand=True)
        cols = ("jog", "nome", "tipo", "con", "estado")
        self.tree = ttk.Treeview(quadro, columns=cols, show="headings", selectmode="browse", height=7)
        for c, t, larg, estica in (("jog", "Jogador", 115, False), ("nome", "Dispositivo", 420, True),
                                   ("tipo", "Tipo", 170, False), ("con", "Conexão", 90, False),
                                   ("estado", "Estado", 120, False)):
            self.tree.heading(c, text=t)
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
        self.bt_prio = ttk.Button(bts, text="★ Tornar Jogador 1", style="Grande.TButton", command=self._prioridade)
        self.bt_desab = ttk.Button(bts, text="⏸ Desabilitar", command=self._desabilitar)
        self.bt_hab = ttk.Button(bts, text="▶ Reabilitar", command=self._habilitar)
        for b in (self.bt_prio, self.bt_desab, self.bt_hab):
            b.pack(side="left", padx=(0, 8))

        base = tk.Frame(self, bg=COR["fundo"])
        base.pack(fill="x", pady=(8, 0))
        ttk.Button(base, text="⟳ Procurar de novo", command=self.atualizar).pack(side="left")
        ttk.Button(base, text="↩ Desfazer tudo que foi desabilitado aqui", command=self._desfazer).pack(side="left", padx=8)
        self.var_logon = tk.BooleanVar(value=False)
        ttk.Checkbutton(base, text="Manter este Jogador 1 ao iniciar o Windows", variable=self.var_logon,
                        command=self._logon).pack(side="left", padx=8)
        dica(self, "★ Jogador 1 (o que a maioria dos jogos usa)   ⚠ não é um controle de verdade (ex.: teclado em modo "
                   "controle)   ⏸ desabilitado. Desabilitar é sempre reversível por esta tela.")
        self._mostrar_detalhe()
        self.after(100, self._loop_atividade)
        self.after(2500, self._loop_mudancas)
        self.after(1500, self.ao_mostrar)   # carrega em segundo plano para o resumo do Início

    # ------------------------------------------------------------ ciclo de vida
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
        self.app.status_msg("Procurando controles…")

        def tarefa():
            try:
                lista, erro = D.detectar(), None
            except Exception as ex:  # noqa: BLE001 — mostrado ao usuário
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
                icone + (f"Jogador {d.jogador}" if d.jogador else ("—" if not d.xinput else "sem posição")),
                d.nome, TIPOS.get(d.tipo, d.tipo), d.conexao, d.estado))
        if sel and sel[0] in self.por_iid:
            self.tree.selection_set(sel[0])
        self._vagas_ant = tuple((v.jogador, v.vid, v.pid) for v in D.vagas_xinput())
        self._pintar_vagas(set())
        self._mostrar_detalhe()
        if erro:
            self.app.status_msg(f"Erro ao procurar controles: {erro}")
        else:
            intrusos = [d for d in lista if d.jogador == 1 and d.tipo != "controle"]
            aviso = f"  ⚠ O Jogador 1 é '{intrusos[0].nome}', não um controle de verdade." if intrusos else ""
            self.app.status_msg(f"{len(lista)} dispositivo(s) de jogo encontrados.{aviso}")

    def _pintar_vagas(self, vivos: set[int]):
        quem = {d.jogador: d for d in self.lista if d.jogador}
        ocupadas = {v[0] for v in self._vagas_ant}
        for i, lb in enumerate(self.lbl_vagas, start=1):
            d = quem.get(i)
            nome = d.nome.split(" — ")[0] if d else ("(não identificado)" if i in ocupadas else "vazio")
            cor = (VAGA_VIVA if i in vivos else VAGA_INTRUSO if d and d.tipo != "controle"
                   else VAGA_OCUPADA if i in ocupadas else VAGA_VAZIA)
            lb.configure(text=f"{'★ ' if i == 1 else ''}Jogador {i}\n{nome}" + ("  ● apertando" if i in vivos else ""), bg=cor)
        d1 = quem.get(1)
        if d1:
            nome = d1.nome.split(" — ")[0]
            if d1.tipo == "controle":
                cor = COR["verde_vivo"] if 1 in vivos else COR["verde"]
                info = "● apertando agora" if 1 in vivos else "✓ controle de verdade"
            else:
                cor, info = COR["laranja"], "⚠ não é um controle de verdade\nselecione o seu e use “★ Tornar Jogador 1”"
        elif 1 in ocupadas:
            nome, cor, info = "dispositivo não identificado", COR["laranja"], "aperte um botão no controle para ver se é ele"
        else:
            nome, cor, info = "nenhum controle conectado", COR["desligado"], ""
        self.destaque.definir(nome=nome, info=info, cor=cor)
        for d in self.lista:
            if self.tree.exists(d.instance_id):
                tags = [t for t in self.tree.item(d.instance_id, "tags") if t != "vivo"]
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
        """Controle conectado/desconectado: atualiza a lista sozinho."""
        if self._carregou and not self.ocupado:
            atual = tuple((v.jogador, v.vid, v.pid) for v in D.vagas_xinput())
            if atual != self._vagas_ant:
                self.atualizar()
        self.after(2500, self._loop_mudancas)

    def resumo(self) -> tuple[str, str]:
        """(nome do Jogador 1, situação) para a página Início."""
        vagas = D.vagas_xinput()
        if not self.lista:
            return ("controle conectado" if vagas else "nenhum controle conectado"), f"{len(vagas)} posição(ões) ocupada(s)"
        d1 = next((d for d in self.lista if d.jogador == 1), None)
        if not d1:
            return "nenhum controle conectado", ""
        return d1.nome.split(" — ")[0], ("✓ controle" if d1.tipo == "controle" else "⚠ não é um controle de verdade")

    # ------------------------------------------------------------ detalhe e ações
    def _selecionado(self) -> D.Dispositivo | None:
        s = self.tree.selection()
        return self.por_iid.get(s[0]) if s else None

    def _mostrar_detalhe(self):
        d = self._selecionado()
        pode = A.eh_admin() and not self.ocupado
        if not d:
            self.det_nome.configure(text="Selecione um dispositivo na lista para ver o que dá para fazer.")
            self.det_sug.configure(text="")
            self.det_tec.configure(text="")
            for b in (self.bt_prio, self.bt_desab, self.bt_hab):
                b.state(["disabled"])
            return
        self.det_nome.configure(text=d.nome)
        self.det_sug.configure(text=d.sugestao)
        self.det_tec.configure(text=f"Nome no Windows: {d.nome_windows}  ·  Classe: {d.classe}  ·  ID: {d.instance_id}")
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
        est = A.carregar()
        est["prioridade"] = A.assinatura(d)
        if d.jogador == 1:   # já é: só guarda como preferido
            A.salvar(est)
            messagebox.showinfo("Tornar Jogador 1", f"'{d.nome}' já é o Jogador 1 e ficou salvo como o seu preferido.")
            return
        if not messagebox.askyesno("Tornar Jogador 1",
                                   f"Fazer '{d.nome}' virar o Jogador 1?\n\nOs controles vão desligar e religar por alguns "
                                   "segundos (o escolhido primeiro). Não use os controles enquanto isso."):
            return
        A.salvar(est)
        prog = lambda m: self.after(0, lambda: self.app.status_msg(m))  # noqa: E731
        self._rodar("Tornar Jogador 1", lambda: A.dar_prioridade(d, self.lista, progresso=prog))

    def _desabilitar(self):
        d = self._selecionado()
        if not d:
            return
        extra = "\n\nAtenção: isto é um componente de software. " + d.sugestao if d.tipo == "barramento" else ""
        if d.tipo == "controle" and len([x for x in self.lista if x.tipo == "controle" and not x.desabilitado]) <= 1:
            extra += "\n\nAtenção: este parece ser o seu único controle ativo."
        if messagebox.askyesno("Desabilitar", f"Desabilitar '{d.nome}'?\n\nFica desabilitado até você reabilitar aqui "
                                              f"(mesmo depois de reiniciar o PC).{extra}"):
            self._rodar("Desabilitar", lambda: (lambda r: (r[0], f"'{d.nome}' desabilitado." if r[0] else r[1]))(A.desabilitar(d)))

    def _habilitar(self):
        d = self._selecionado()
        if d:
            self._rodar("Reabilitar", lambda: (lambda r: (r[0], f"'{d.nome}' reabilitado." if r[0] else r[1]))(
                A.habilitar(d.instance_id)))

    def _desfazer(self):
        itens = A.carregar()["desabilitados_pelo_programa"]
        if not itens:
            messagebox.showinfo("Desfazer", "Nada a desfazer: nenhum dispositivo foi desabilitado por este programa.")
            return
        nomes = "\n".join(f"• {v.get('nome', k)}" for k, v in itens.items())
        if not A.eh_admin():
            messagebox.showwarning("Desfazer", "Reabra como administrador para reabilitar:\n\n" + nomes)
        elif messagebox.askyesno("Desfazer", "Reabilitar estes dispositivos?\n\n" + nomes):
            self._rodar("Desfazer", lambda: (lambda e: (not e, "Tudo reabilitado." if not e else "\n".join(e)))(A.desfazer_tudo()))

    def _logon(self):
        if not A.eh_admin():
            messagebox.showwarning("Iniciar com o Windows", "Reabra como administrador para mudar esta opção.")
            self.var_logon.set(A.tarefa_existe())
            return
        if self.var_logon.get():
            est = A.carregar()
            if not est.get("prioridade"):
                sel = self._selecionado()
                alvo = sel if sel and sel.xinput and sel.tipo == "controle" and not sel.desabilitado else \
                    next((d for d in self.lista if d.jogador == 1 and d.tipo == "controle"), None)
                if not alvo:
                    messagebox.showinfo("Iniciar com o Windows", "Selecione na lista o controle que deve ser o Jogador 1 "
                                                                 "e marque de novo.")
                    self.var_logon.set(False)
                    return
                est["prioridade"] = A.assinatura(alvo)
                A.salvar(est)
            ok, msg = A.criar_tarefa_logon()
            if ok:
                self.app.status_msg(f"'{est['prioridade']['nome']}' será mantido como Jogador 1 a cada logon.")
            else:
                messagebox.showerror("Iniciar com o Windows", f"O Windows recusou criar a tarefa:\n\n{msg}")
        else:
            ok, msg = A.remover_tarefa_logon()
            self.app.status_msg("Reaplicação no logon removida." if ok else f"Falha: {msg}")
        self.var_logon.set(A.tarefa_existe())

    def _elevar(self):
        if messagebox.askyesno("Administrador", "Reabrir o programa como administrador? O Windows vai pedir confirmação."):
            if A.reabrir_como_admin(["--ignorar-instancia"]):
                self.app.after(300, self.app.sair)
