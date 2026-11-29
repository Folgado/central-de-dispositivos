"""⚙ Configurações: iniciar com o Windows, bandeja, atualizações e dados."""
from __future__ import annotations

import os
import tkinter as tk
from tkinter import messagebox, ttk

from .. import DADOS, EMPACOTADO, NOME, RAIZ, VERSAO, pasta_dados_visivel
from ..app import ATUALIZA_PELO_GIT
from .. import sistema as SIS
from ..tema import COR, cabecalho, cartao, dica, texto


class PaginaConfig(tk.Frame):
    def __init__(self, pai, app):
        super().__init__(pai, bg=COR["fundo"])
        self.app = app
        cabecalho(self, "⚙ Configurações", "Como o programa se comporta no seu computador.")

        c = cartao(self)
        texto(c, "Inicialização", 12, True).pack(fill="x")
        if EMPACOTADO:   # versão da Store: o Windows controla a inicialização do app
            linha = tk.Frame(c, bg=COR["branco"])
            linha.pack(fill="x", pady=(6, 0))
            tk.Label(linha, text="Iniciar com o Windows: ligue ou desligue em Configurações do Windows › Aplicativos › "
                                 "Inicialização.", bg=COR["branco"]).pack(side="left")
            ttk.Button(linha, text="Abrir", command=lambda: os.startfile("ms-settings:startupapps")).pack(side="left", padx=8)
        else:
            self.var_inicio = tk.BooleanVar(value=SIS.caminho_atalho("inicializacao").exists())
            ttk.Checkbutton(c, text="Iniciar com o Windows (abre direto na bandeja, perto do relógio)",
                            variable=self.var_inicio, command=self._mudar_inicio).pack(anchor="w", pady=(6, 0))
        self.var_bandeja = tk.BooleanVar(value=bool(app.cfg.get("fechar_para_bandeja", True)))
        ttk.Checkbutton(c, text="Ao fechar a janela, continuar rodando na bandeja (as rotinas precisam do programa aberto)",
                        variable=self.var_bandeja, command=self._mudar_bandeja).pack(anchor="w", pady=(4, 0))
        if not EMPACOTADO:
            ttk.Button(c, text="🖥 Criar atalho na área de trabalho", command=self._atalho_desktop).pack(anchor="w", pady=(8, 0))

        c = cartao(self)
        texto(c, "Atualizações", 12, True).pack(fill="x")
        if not ATUALIZA_PELO_GIT:
            dica(c, "Esta versão é atualizada automaticamente pela Microsoft Store." if EMPACOTADO
                 else "Esta cópia não veio do GitHub: baixe a versão nova na página do projeto.", 900)
        else:
            self._opcoes_git(c)

        c = cartao(self)
        texto(c, "Seus dados", 12, True).pack(fill="x")
        dica(c, f"Tudo fica só neste computador, em {DADOS}: rotinas, escolhas de som por aplicativo e o controle preferido. "
                "Nada é enviado para a internet e nenhum dado pessoal é guardado.", 900)
        linha = tk.Frame(c, bg=COR["branco"])
        linha.pack(fill="x")
        ttk.Button(linha, text="📂 Abrir a pasta de dados", command=self._abrir_dados).pack(side="left")
        if not EMPACOTADO:
            ttk.Button(linha, text="📂 Abrir a pasta do programa", command=lambda: os.startfile(RAIZ)).pack(side="left", padx=8)

        c = cartao(self)
        texto(c, "Sobre", 12, True).pack(fill="x")
        texto(c, f"{NOME} {VERSAO} — software livre (licença MIT). Contribuições são bem-vindas no GitHub.",
              cor=COR["cinza"], wraplength=900).pack(fill="x", pady=(4, 0))
        ttk.Button(c, text="📄 Ver a licença", command=self._licenca).pack(anchor="w", pady=(8, 0))

    def _opcoes_git(self, c):
        self.var_upd = tk.BooleanVar(value=bool(self.app.cfg.get("verificar_atualizacoes", True)))
        ttk.Checkbutton(c, text="Procurar versão nova ao abrir (consulta só o repositório do programa no GitHub)",
                        variable=self.var_upd, command=self._mudar_upd).pack(anchor="w", pady=(6, 0))
        ttk.Button(c, text="⟳ Procurar agora", command=lambda: self.app.verificar_atualizacao(silencioso=False)).pack(anchor="w", pady=(8, 0))


    def _mudar_inicio(self):
        if self.var_inicio.get():
            ok, erro = SIS.criar_atalho("inicializacao", self.app.icone)
            self.app.status_msg("Vai iniciar com o Windows (na bandeja)." if ok else f"Não consegui criar o atalho: {erro}")
        else:
            SIS.remover_atalho("inicializacao")
            self.app.status_msg("Não inicia mais com o Windows.")
        self.var_inicio.set(SIS.caminho_atalho("inicializacao").exists())

    def _mudar_bandeja(self):
        self.app.cfg["fechar_para_bandeja"] = self.var_bandeja.get()
        self.app.cfg.salvar()

    def _mudar_upd(self):
        self.app.cfg["verificar_atualizacoes"] = self.var_upd.get()
        self.app.cfg.salvar()

    def _atalho_desktop(self):
        ok, erro = SIS.criar_atalho("desktop", self.app.icone)
        self.app.status_msg("Atalho criado na área de trabalho." if ok else f"Não consegui criar o atalho: {erro}")

    def _abrir_dados(self):
        DADOS.mkdir(parents=True, exist_ok=True)
        os.startfile(pasta_dados_visivel())

    def _licenca(self):
        arq = RAIZ / "LICENSE"
        if arq.exists():
            os.startfile(arq)
        else:
            messagebox.showinfo("Licença", "Licença MIT.")
