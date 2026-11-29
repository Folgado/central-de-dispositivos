"""Rotinas agendadas: num horário, silencia/abaixa o som e/ou desliga os monitores; no fim, desfaz.

Cada rotina tem: nome, ligada, inicio, fim, dias (0=seg … 6=dom) ou data (uma vez só), aviso_min e os efeitos:
  som:       {"ativo": bool, "modo": "mudo" | "volume", "volume": %}
  monitores: {"ativo": bool, "ao_mexer": "forcar" | "respeitar", "espera_s": s, "espera_min": min,
              "religar_no_fim": bool}

Cada efeito tem estado ativo próprio (o som pode acabar antes dos monitores, por exemplo). Cada "noite" é a data em
que a rotina começa: 23:00→07:00 de sexta é a noite de sexta. Adiar e desativar valem para a rotina naquela noite.
Este módulo só decide; quem aplica no som e nos monitores é a janela principal."""
from __future__ import annotations

import uuid
from datetime import date, datetime, time, timedelta
from pathlib import Path

from .dados import ANTIGOS, ler_json, salvar_json
from .idioma import t

EFEITOS = ("som", "monitores")
DIAS_CURTOS = [t("Mon", "Seg"), t("Tue", "Ter"), t("Wed", "Qua"), t("Thu", "Qui"), t("Fri", "Sex"), t("Sat", "Sáb"),
               t("Sun", "Dom")]


def hm(texto: str) -> time:
    h, m = texto.split(":")
    return time(int(h), int(m))


def efeito_som(**kw) -> dict:
    e = {"ativo": True, "modo": "mudo", "volume": 15}
    e.update(kw)
    return e


def efeito_monitores(**kw) -> dict:
    e = {"ativo": False, "ao_mexer": "forcar", "espera_s": 15, "espera_min": 5, "religar_no_fim": True}
    e.update(kw)
    return e


def nova_rotina(**kw) -> dict:
    r = {"id": uuid.uuid4().hex[:8], "nome": t("Night", "Noite"), "ligada": True, "inicio": "23:00", "fim": "07:00",
         "dias": [0, 1, 2, 3, 4, 5, 6], "data": None, "aviso_min": 1,
         "som": efeito_som(), "monitores": efeito_monitores()}
    r.update(kw)
    return r


def texto_dias(r: dict) -> str:
    if r.get("data"):
        return t("Only on {d}", "Só em {d}", d=date.fromisoformat(r["data"]).strftime(t("%m/%d/%Y", "%d/%m/%Y")))
    dias = sorted(set(r.get("dias") or []))
    if dias == list(range(7)):
        return t("Every day", "Todos os dias")
    if dias == [0, 1, 2, 3, 4]:
        return t("Weekdays", "Dias úteis")
    if dias == [5, 6]:
        return t("Weekends", "Fim de semana")
    return ", ".join(DIAS_CURTOS[d] for d in dias) if dias else t("No days", "Nenhum dia")


def texto_efeitos(r: dict) -> str:
    partes = []
    s, m = r.get("som") or {}, r.get("monitores") or {}
    if s.get("ativo"):
        partes.append(t("🔇 sound muted", "🔇 som no mudo") if s.get("modo", "mudo") == "mudo"
                      else t("🔉 sound at {v}%", "🔉 som em {v}%", v=int(s.get("volume", 15))))
    if m.get("ativo"):
        partes.append(t("🌙 monitors off", "🌙 monitores desligados"))
    return " + ".join(partes) if partes else t("no effect chosen", "nenhum efeito escolhido")


class Rotinas:
    def __init__(self, arquivo: Path):
        self.arquivo = arquivo
        self.d = {"rotinas": [], "adiamentos": {}, "pulados": [], "avisados": [], "ativa": {"som": None, "monitores": None}}
        self.d.update(ler_json(arquivo, {}))
        self.d.setdefault("ativa", {})
        for ef in EFEITOS:
            self.d["ativa"].setdefault(ef, None)

    def salvar(self) -> None:
        salvar_json(self.arquivo, self.d)

    # ------------------------------------------------------------ cadastro
    @property
    def lista(self) -> list[dict]:
        return self.d["rotinas"]

    def rotina(self, rid: str | None) -> dict | None:
        return next((r for r in self.lista if r["id"] == rid), None)

    def salvar_rotina(self, r: dict) -> None:
        atual = self.rotina(r["id"])
        if atual:
            if (atual["inicio"], atual["fim"]) != (r["inicio"], r["fim"]):
                self.d["adiamentos"] = {k: v for k, v in self.d["adiamentos"].items() if not k.startswith(r["id"] + "|")}
            atual.update(r)
            mon = self.d["ativa"].get("monitores")
            if mon and mon.get("rotina") == r["id"]:   # regras novas valem já para a rotina em curso
                mon["regras"] = dict(r["monitores"])
        else:
            self.lista.append(r)
        self.salvar()

    def excluir(self, rid: str) -> None:
        self.d["rotinas"] = [r for r in self.lista if r["id"] != rid]
        self.salvar()

    # ------------------------------------------------------------ horários
    @staticmethod
    def chave(r: dict, noite: date) -> str:
        return f"{r['id']}|{noite.isoformat()}"

    def janela(self, r: dict, noite: date) -> tuple[datetime, datetime]:
        ini = datetime.combine(noite, hm(r["inicio"]))
        fim = datetime.combine(noite, hm(r["fim"]))
        if fim <= ini:
            fim += timedelta(days=1)
        adiado = self.d["adiamentos"].get(self.chave(r, noite))
        if adiado:
            ini = datetime.fromisoformat(adiado)
        return ini, fim

    def vale(self, r: dict, noite: date, efeito: str | None = None) -> bool:
        if not r.get("ligada") or r["inicio"] == r["fim"]:
            return False
        if efeito and not (r.get(efeito) or {}).get("ativo"):
            return False
        if not efeito and not any((r.get(e) or {}).get("ativo") for e in EFEITOS):
            return False
        if r.get("data"):
            if noite.isoformat() != r["data"]:
                return False
        elif noite.weekday() not in (r.get("dias") or []):
            return False
        if self.chave(r, noite) in self.d["pulados"]:
            return False
        ini, fim = self.janela(r, noite)
        return ini < fim

    def em_curso(self, agora: datetime, efeito: str | None = None) -> list[tuple[dict, date, datetime, datetime]]:
        res = []
        for r in self.lista:
            for noite in (agora.date(), agora.date() - timedelta(days=1)):
                if self.vale(r, noite, efeito):
                    ini, fim = self.janela(r, noite)
                    if ini <= agora < fim:
                        res.append((r, noite, ini, fim))
        return sorted(res, key=lambda t: t[3], reverse=True)

    def proximas(self, agora: datetime, dias: int = 8, efeito: str | None = None) -> list[tuple[datetime, dict, date, datetime]]:
        res = []
        for r in self.lista:
            for k in range(-1, dias):
                noite = agora.date() + timedelta(days=k)
                if self.vale(r, noite, efeito):
                    ini, fim = self.janela(r, noite)
                    if ini > agora:
                        res.append((ini, r, noite, fim))
        return sorted(res, key=lambda t: t[0])

    # ------------------------------------------------------------ decisão (chamada a cada segundo)
    def passo(self, agora: datetime) -> list[tuple]:
        """Lista de ações: ('encerrar', ef) | ('estender', ef, r, noite, fim) | ('ativar', ef, r, noite, fim)
        | ('avisar', r, noite, ini, fim)."""
        acoes = []
        for ef in EFEITOS:
            ativa = self.d["ativa"].get(ef)
            if ativa:
                fim_ativa = datetime.fromisoformat(ativa["fim"])
                cursos = [c for c in self.em_curso(agora, ef) if c[3] > fim_ativa]
                if cursos:   # outra rotina já começou e vai além: emenda, sem desfazer no meio
                    r, noite, _, fim = cursos[0]
                    acoes.append(("estender", ef, r, noite, fim))
                elif agora >= fim_ativa:
                    acoes.append(("encerrar", ef))
                continue
            cursos = self.em_curso(agora, ef)
            if cursos:
                r, noite, _, fim = cursos[0]
                acoes.append(("ativar", ef, r, noite, fim))
        if not any(a[0] == "ativar" for a in acoes):
            for ini, r, noite, fim in self.proximas(agora, dias=2):
                aviso = timedelta(minutes=max(0, int(r.get("aviso_min", 1))))
                if not aviso:
                    continue
                k = f"{self.chave(r, noite)}@{ini.isoformat(timespec='minutes')}"
                if ini - aviso <= agora and k not in self.d["avisados"]:
                    self.d["avisados"].append(k)
                    self.salvar()
                    acoes.append(("avisar", r, noite, ini, fim))
                    break
        return acoes

    # ------------------------------------------------------------ ações
    def adiar(self, r: dict, noite: date, minutos: int, agora: datetime | None = None) -> datetime:
        ini, _ = self.janela(r, noite)
        agora = agora or datetime.now()
        novo = max(ini, agora).replace(second=0, microsecond=0) + timedelta(minutes=minutos)
        self.d["adiamentos"][self.chave(r, noite)] = novo.isoformat(timespec="minutes")
        self.salvar()
        return novo

    def adiar_para(self, r: dict, noite: date, quando: datetime) -> None:
        self.d["adiamentos"][self.chave(r, noite)] = quando.isoformat(timespec="seconds")
        self.salvar()

    def pular(self, r: dict, noite: date) -> None:
        k = self.chave(r, noite)
        if k not in self.d["pulados"]:
            self.d["pulados"].append(k)
        self.salvar()

    def marcar_ativa(self, ef: str, r: dict | None, noite: date | None, fim: datetime, **extra) -> None:
        self.d["ativa"][ef] = {"rotina": r["id"] if r else None, "nome": r["nome"] if r else t("Now", "Agora"),
                               "noite": noite.isoformat() if noite else None, "fim": fim.isoformat(timespec="seconds"),
                               **extra}
        self.salvar()

    def estender(self, ef: str, r: dict, noite: date, fim: datetime) -> None:
        a = self.d["ativa"][ef]
        a.update(rotina=r["id"], nome=r["nome"], noite=noite.isoformat(), fim=fim.isoformat(timespec="seconds"))
        if ef == "monitores":
            a["regras"] = dict(r["monitores"])
        self.salvar()

    def marcar_encerrada(self, ef: str, pular: bool, agora: datetime | None = None) -> dict:
        ativa = self.d["ativa"].get(ef) or {}
        if pular:   # encerrou na mão: não reativa nas rotinas em curso agora
            for r, noite, _, _ in self.em_curso(agora or datetime.now(), ef):
                self.pular(r, noite)
        self.d["ativa"][ef] = None
        self.salvar()
        return ativa

    def ativa(self, ef: str) -> dict | None:
        return self.d["ativa"].get(ef)

    def limpar_antigos(self, hoje: date) -> None:
        limite = (hoje - timedelta(days=3)).isoformat()
        noite_de = lambda k: k.split("|", 1)[1][:10] if "|" in k else ""   # noqa: E731
        self.d["adiamentos"] = {k: v for k, v in self.d["adiamentos"].items() if noite_de(k) >= limite}
        self.d["pulados"] = [k for k in self.d["pulados"] if noite_de(k) >= limite]
        self.d["avisados"] = [k for k in self.d["avisados"] if noite_de(k) >= limite]

    # ------------------------------------------------------------ textos
    @staticmethod
    def quando(dt: datetime, agora: datetime) -> str:
        dias = (dt.date() - agora.date()).days
        dia = ({0: t("today", "hoje"), 1: t("tomorrow", "amanhã"), -1: t("yesterday", "ontem")}.get(dias)
               or f"{DIAS_CURTOS[dt.weekday()].lower()} {dt.strftime(t('%m/%d', '%d/%m'))}")
        return t("{day} at {time}", "{day} às {time}", day=dia, time=f"{dt:%H:%M}")

    def descricao(self, agora: datetime) -> str:
        ativas = [(ef, a) for ef, a in self.d["ativa"].items() if a]
        if ativas:
            partes = [t("{what} until {time}", "{what} até {time}",
                        what=t("🔇 sound", "🔇 som") if ef == "som" else t("🌙 monitors", "🌙 monitores"),
                        time=f"{datetime.fromisoformat(a['fim']):%H:%M}") for ef, a in ativas]
            return t("{name} ACTIVE — ", "{name} ATIVA — ", name=ativas[0][1].get("nome") or t("Now", "Agora")) + ", ".join(partes)
        if not any(r.get("ligada") for r in self.lista):
            return t("No routine turned on", "Nenhuma rotina ligada")
        prox = self.proximas(agora)
        if not prox:
            return t("No routine in the next days", "Nenhuma rotina nos próximos dias")
        ini, r, noite, fim = prox[0]
        extra = t(" (postponed)", " (adiada)") if self.chave(r, noite) in self.d["adiamentos"] else ""
        return t("Next: {name} — {start}{extra} until {end}", "Próxima: {name} — {start}{extra} até {end}",
                 name=r["nome"], start=self.quando(ini, agora), extra=extra, end=self.quando(fim, agora))

    def proxima_da_rotina(self, r: dict, agora: datetime) -> str:
        for ini, x, noite, fim in self.proximas(agora):
            if x["id"] == r["id"]:
                extra = t(" (postponed)", " (adiada)") if self.chave(x, noite) in self.d["adiamentos"] else ""
                return t("next: {when}{extra}", "próxima: {when}{extra}", when=self.quando(ini, agora), extra=extra)
        return t("no upcoming run", "sem próxima") if r.get("ligada") else t("turned off", "desligada")

    # ------------------------------------------------------------ importação dos programas antigos
    def importar_antigos(self) -> int:
        """Soneca (som) e agendas dos monitores viram rotinas; mesmos horários e dias = uma rotina só."""
        novas: list[dict] = []
        for ag in ler_json(ANTIGOS["soneca"], {}).get("agendas", []):
            novas.append(nova_rotina(nome=ag.get("nome", "Soneca"), ligada=ag.get("ligada", True),
                                     inicio=ag["inicio"], fim=ag["fim"], dias=ag.get("dias", list(range(7))),
                                     data=ag.get("data"), aviso_min=ag.get("aviso_min", 1),
                                     som=efeito_som(modo=ag.get("modo", "mudo"), volume=ag.get("volume", 15)),
                                     monitores=efeito_monitores(ativo=False)))
        for ag in ler_json(ANTIGOS["monitores"], {}).get("agendas", []):
            mon = efeito_monitores(ativo=True, ao_mexer=ag.get("ao_mexer", "forcar"), espera_s=ag.get("espera_s", 15),
                                   espera_min=ag.get("espera_min", 5), religar_no_fim=ag.get("religar_no_fim", True))
            par = next((r for r in novas if (r["inicio"], r["fim"], sorted(r["dias"] or []), r["data"])
                        == (ag["inicio"], ag["fim"], sorted(ag.get("dias") or []), ag.get("data"))
                        and not r["monitores"]["ativo"]), None)
            if par:
                par["monitores"] = mon
                par["nome"] = ag.get("nome") or par["nome"]
                par["aviso_min"] = max(int(par["aviso_min"]), int(ag.get("aviso_min", 1)))
            else:
                novas.append(nova_rotina(nome=ag.get("nome", "Monitores"), ligada=ag.get("ligada", True),
                                         inicio=ag["inicio"], fim=ag["fim"], dias=ag.get("dias", list(range(7))),
                                         data=ag.get("data"), aviso_min=ag.get("aviso_min", 5),
                                         som=efeito_som(ativo=False), monitores=mon))
        self.lista.extend(novas)
        self.salvar()
        return len(novas)
