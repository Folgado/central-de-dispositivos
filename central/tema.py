"""Visual padronizado: cores, fontes e componentes reutilizados por todas as páginas."""
from __future__ import annotations

import tkinter as tk
from datetime import datetime
from tkinter import ttk

from .idioma import t

FONTE, EMOJI = "Segoe UI", "Segoe UI Emoji"

COR = {
    "fundo": "#f4f5f7", "branco": "#ffffff", "texto": "#1d2330", "cinza": "#6b7280", "borda": "#d9dce1",
    "lateral": "#1f2430", "lateral_txt": "#c9cfdb", "lateral_ativo": "#323a4e", "realce": "#4f8cff",
    "verde": "#1e7e34", "verde_claro": "#eaf7ee", "verde_vivo": "#27ae60",
    "azul": "#1f5fbf", "azul_claro": "#eaf1fc",
    "laranja": "#d35400", "laranja_claro": "#fff4e8",
    "roxo": "#4b3b8f", "roxo_claro": "#f1eefc",
    "noite": "#1b2140", "noite_txt": "#dfe4ff", "amarelo": "#ffd86b",
    "cinza_claro": "#f6f6f7", "desligado": "#6b7280",
}


def aplicar_estilo(raiz: tk.Tk) -> None:
    raiz.configure(bg=COR["fundo"])
    raiz.option_add("*Font", (FONTE, 10))
    st = ttk.Style(raiz)
    if "vista" in st.theme_names():
        st.theme_use("vista")
    st.configure("Treeview", rowheight=30)
    st.configure("Treeview.Heading", font=(FONTE, 10, "bold"))
    # bug conhecido do Tk/ttk: o mapa do tema ignora as cores das tags; mantém só o estado 'selected'
    for opc in ("foreground", "background"):
        st.map("Treeview", **{opc: [e for e in st.map("Treeview", query_opt=opc) if e[:2] != ("!disabled", "!selected")]})
    st.configure("TNotebook.Tab", padding=(16, 7), font=(FONTE, 10, "bold"))
    st.configure("Grande.TButton", font=(FONTE, 10, "bold"), padding=(12, 6))


# ---------------------------------------------------------------- componentes
class ListaRolavel(ttk.Frame):
    """Área com rolagem vertical para listas de cartões."""

    def __init__(self, master, fundo: str | None = None, **kw):
        super().__init__(master, **kw)
        fundo = fundo or COR["fundo"]
        self.canvas = tk.Canvas(self, bg=fundo, highlightthickness=0)
        sb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.interno = tk.Frame(self.canvas, bg=fundo)
        self.interno.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self._janela = self.canvas.create_window((0, 0), window=self.interno, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._janela, width=e.width))
        self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.canvas.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", self._roda))
        self.canvas.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

    def _roda(self, e):
        self.canvas.yview_scroll(int(-e.delta / 120), "units")

    def limpar(self):
        for w in self.interno.winfo_children():
            w.destroy()


class Destaque(tk.Frame):
    """Painel colorido grande: ícone, rótulo pequeno, nome em destaque e informação à direita."""

    def __init__(self, pai, cor: str, rotulo: str, icone: str = "", tamanho: int = 16):
        super().__init__(pai, bg=cor, padx=16, pady=10)
        self.icone = tk.Label(self, text=icone, font=(EMOJI, 24), bg=cor, fg="white")
        self.icone.pack(side="left", padx=(0, 12))
        bloco = tk.Frame(self, bg=cor)
        bloco.pack(side="left", fill="x", expand=True)
        self.rotulo = tk.Label(bloco, text=rotulo, font=(FONTE, 9, "bold"), bg=cor, fg="#eef2ff", anchor="w")
        self.rotulo.pack(fill="x")
        self.nome = tk.Label(bloco, text="—", font=(FONTE, tamanho, "bold"), bg=cor, fg="white", anchor="w", justify="left")
        self.nome.pack(fill="x")
        self.info = tk.Label(self, text="", font=(FONTE, 10, "bold"), bg=cor, fg="white", justify="right")
        self.info.pack(side="right", padx=(10, 0))
        self._partes = (self, self.icone, bloco, self.rotulo, self.nome, self.info)

    def definir(self, nome: str | None = None, icone: str | None = None, info: str | None = None, cor: str | None = None,
                rotulo: str | None = None):
        if cor:
            for w in self._partes:
                w.configure(bg=cor)
        if nome is not None:
            self.nome.configure(text=nome)
        if icone is not None:
            self.icone.configure(text=icone)
        if info is not None:
            self.info.configure(text=info)
        if rotulo is not None:
            self.rotulo.configure(text=rotulo)


def cartao(pai, fundo: str | None = None, faixa: str | None = None, **pack) -> tk.Frame:
    """Cartão branco com borda fina e (opcional) faixa colorida à esquerda. Devolve o frame interno."""
    fundo = fundo or COR["branco"]
    externo = tk.Frame(pai, bg=fundo, highlightthickness=1, highlightbackground=COR["borda"])
    externo.pack(fill="x", pady=3, padx=2, **pack)
    if faixa:
        tk.Frame(externo, bg=faixa, width=6).pack(side="left", fill="y")
    interno = tk.Frame(externo, bg=fundo, padx=12, pady=9)
    interno.pack(side="left", fill="both", expand=True)
    interno.externo = externo
    return interno


def selo(pai, texto: str, cor: str) -> tk.Label:
    lb = tk.Label(pai, text=f" {texto} ", bg=cor, fg="white", font=(FONTE, 8, "bold"))
    lb.pack(side="left", padx=(0, 4))
    return lb


def texto(pai, conteudo: str, tamanho: int = 10, negrito: bool = False, cor: str | None = None, fundo: str | None = None,
          **kw) -> tk.Label:
    return tk.Label(pai, text=conteudo, font=(FONTE, tamanho, "bold" if negrito else "normal"),
                    fg=cor or COR["texto"], bg=fundo or pai.cget("bg"), anchor="w", justify="left", **kw)


def dica(pai, conteudo: str, largura: int = 980) -> tk.Label:
    lb = texto(pai, conteudo, 9, cor=COR["cinza"], wraplength=largura)
    lb.pack(fill="x", pady=(2, 6))
    return lb


def cabecalho(pai, titulo: str, subtitulo: str) -> tk.Frame:
    f = tk.Frame(pai, bg=COR["fundo"])
    f.pack(fill="x", pady=(2, 8))
    texto(f, titulo, 18, True).pack(fill="x")
    texto(f, subtitulo, 10, cor=COR["cinza"], wraplength=980).pack(fill="x")
    return f


# ---------------------------------------------------------------- janela de aviso com contagem regressiva
class JanelaAviso(tk.Toplevel):
    """Aviso escuro, por cima de tudo, com contagem grande e barra. Fecha sozinho no zero se ninguém clicar."""

    def __init__(self, raiz, titulo: str, detalhe: str, ate: datetime, botoes: list[tuple[str, object]],
                 icone_janela: str | None = None, rotulo_fim: str | None = None):
        super().__init__(raiz)
        cor = COR["noite"]
        self.title(titulo)
        self.configure(bg=cor, padx=26, pady=20)
        self.resizable(False, False)
        self.attributes("-topmost", True)
        if icone_janela:
            try:
                self.iconbitmap(icone_janela)
            except tk.TclError:
                pass
        tk.Label(self, text=titulo, font=(FONTE, 17, "bold"), bg=cor, fg="white").pack(anchor="w")
        tk.Label(self, text=detalhe, font=(FONTE, 11), bg=cor, fg=COR["noite_txt"], wraplength=620,
                 justify="left").pack(anchor="w", pady=(6, 2))
        linha = tk.Frame(self, bg=cor)
        linha.pack(fill="x", pady=(8, 2))
        self._contagem = tk.Label(linha, text="", font=(FONTE, 34, "bold"), bg=cor, fg=COR["amarelo"])
        self._contagem.pack(side="left")
        rotulo_fim = rotulo_fim or t("until it starts", "para começar")
        tk.Label(linha, text=rotulo_fim + "\n" + t("this notice closes by itself at zero", "este aviso fecha sozinho no zero"),
                 font=(FONTE, 10), bg=cor,
                 fg=COR["noite_txt"], justify="left").pack(side="left", padx=(12, 0))
        self._larg = 520
        self._barra = tk.Canvas(self, width=self._larg, height=8, bg="#2c3566", highlightthickness=0)
        self._barra.pack(anchor="w", pady=(4, 16))
        self._preench = self._barra.create_rectangle(0, 0, self._larg, 8, fill=COR["amarelo"], width=0)
        bts = tk.Frame(self, bg=cor)
        bts.pack(fill="x")
        for rotulo, acao in botoes:
            tk.Button(bts, text=rotulo, command=lambda a=acao: self._clicar(a), font=(FONTE, 11, "bold"), bg="white",
                      fg=cor, relief="flat", padx=14, pady=8, cursor="hand2").pack(side="left", padx=(0, 10))
        self._ate = ate
        self._total = max(1.0, (ate - datetime.now()).total_seconds())
        self._tic()
        self.update_idletasks()
        x = (self.winfo_screenwidth() - self.winfo_width()) // 2
        y = (self.winfo_screenheight() - self.winfo_height()) // 3
        self.geometry(f"+{max(0, x)}+{max(0, y)}")
        self.lift()
        self.focus_force()
        self.bell()

    def _clicar(self, acao):
        if self.winfo_exists():
            self.destroy()
        if acao:
            acao()

    def _tic(self):
        if not self.winfo_exists():
            return
        falta = (self._ate - datetime.now()).total_seconds()
        if falta <= 0:
            self.destroy()   # ninguém clicou: some e a ação acontece normalmente
            return
        seg = int(falta + 0.999)
        self._contagem.configure(text=f"{seg // 60}:{seg % 60:02d}")
        self._barra.coords(self._preench, 0, 0, int(self._larg * falta / self._total), 8)
        self.after(250, self._tic)
