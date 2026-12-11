"""Frases em português que descrevem a resposta do Prolog (funções puras, sem Streamlit)."""
from __future__ import annotations

from html import escape

import cenario
from estilo import POSTO_NOME, hhmm_slot, intervalo_slots, num, rs


def em_ordem(programacao: list[dict]) -> list[dict]:
    """Programação ordenada por início e, no empate, por nome."""
    return sorted(programacao, key=lambda p: (p["inicio_slot"], p["nome"]))


def _por_posto(p: dict) -> str:
    """'todo em fora de ponta' ou '60 min em ponta e 30 min em fora de ponta'."""
    linhas = p["por_posto"]
    if len(linhas) == 1:
        return f"todo no posto {POSTO_NOME[linhas[0]['posto']].lower()} (R$ {num(linhas[0]['preco_kwh'], 5)}/kWh)"
    partes = [f"{l['intervalos'] * 30} min em {POSTO_NOME[l['posto']].lower()}" for l in linhas]
    return " e ".join([", ".join(partes[:-1]), partes[-1]]) if len(partes) > 2 else " e ".join(partes)


def _aparelho(p: dict, comparar: bool) -> tuple[str, str]:
    nome = f"<b>{escape(p['nome'])}</b>"
    texto = f"{nome} roda das {hhmm_slot(p['inicio_slot'])} às {hhmm_slot(p['fim_slot'])}, {_por_posto(p)}."
    tipo = "info"
    if any(l["posto"] == "ponta" for l in p["por_posto"]):
        tipo = "alerta"
        min_ponta = sum(l["intervalos"] for l in p["por_posto"] if l["posto"] == "ponta") * 30
        texto += f" Ainda usa {min_ponta} min no horário de ponta."
    h = p["habitual"] if comparar else None      # habitual inválido não é base de comparação
    if h:
        if h["inicio_slot"] == p["inicio_slot"]:
            texto += " É o mesmo horário que você já usa."
        elif h["economia_rs"] > 0:
            tipo = "ok" if tipo == "info" else tipo
            texto += (f" Economiza {rs(h['economia_rs'])} em relação ao horário habitual "
                      f"({intervalo_slots(h['inicio_slot'], h['fim_slot'])}).")
        else:
            texto += f" Custa o mesmo que o horário habitual ({intervalo_slots(h['inicio_slot'], h['fim_slot'])})."
    return tipo, texto


def _regras(req: dict, resp: dict) -> list[tuple[str, str]]:
    prog = {p["id"]: p for p in resp["programacao"]}

    def nome(i):
        return f"<b>{escape(prog[i]['nome'])}</b>"

    saida = []
    for a, b in req.get("precedencias", []):
        if a in prog and b in prog:
            fim_a, ini_b = prog[a]["fim_slot"], prog[b]["inicio_slot"]
            ok = fim_a <= ini_b
            saida.append(("ok" if ok else "alerta",
                          f"Ordem: {nome(a)} termina às {hhmm_slot(fim_a)} e {nome(b)} começa às {hhmm_slot(ini_b)}"
                          + (" (regra respeitada)." if ok else " (regra violada).")))
    for a, b in req.get("incompativeis", []):
        if a in prog and b in prog:
            pa, pb = prog[a], prog[b]
            separados = pa["fim_slot"] <= pb["inicio_slot"] or pb["fim_slot"] <= pa["inicio_slot"]
            saida.append(("ok" if separados else "alerta",
                          f"{nome(a)} ({intervalo_slots(pa['inicio_slot'], pa['fim_slot'])}) e {nome(b)} "
                          f"({intervalo_slots(pb['inicio_slot'], pb['fim_slot'])}) "
                          + ("não funcionam juntos, como pedido." if separados else "funcionam juntos, contra a regra.")))
    return saida


def _potencia(resp: dict) -> tuple[str, str]:
    pot = resp["potencia"]
    curva = pot["curva_w"]
    quando = hhmm_slot(curva.index(max(curva)))
    texto = f"O pico de potência é {num(pot['pico_w'], 0)} W, às {quando}"
    if pot["limite_w"]:
        folga = pot["limite_w"] - pot["pico_w"]
        return "ok", texto + f", {num(folga, 0)} W abaixo do limite de {num(pot['limite_w'], 0)} W."
    return "info", texto + ". O cenário não tem limite de potência."


def explicar(req: dict, resp: dict) -> list[tuple[str, str]]:
    """Lista de (tipo, html): tipo = ok | info | alerta. Entrada: cenário enviado + resposta 'ok' do motor."""
    itens = [_aparelho(p, resp["economia"] is not None) for p in em_ordem(resp["programacao"])]
    itens += _regras(req, resp)
    itens.append(_potencia(resp))
    fixos = [e["nome"] for e in req["equipamentos"] if cenario.eh_fixo(e)]
    if fixos and resp["custo_fixo_rs"] > 0:
        itens.append(("info", f"Cargas fixas ({escape(', '.join(fixos))}) somam {rs(resp['custo_fixo_rs'])} no dia "
                              "e custam o mesmo em qualquer plano."))
    hab = resp["habitual"]
    if hab and not hab["valida"]:
        itens.append(("alerta", f"O horário habitual tem {len(hab['violacoes'])} violação(ões) das regras, "
                                "então a economia não é calculada."))
    elif not hab:
        itens.append(("info", "Sem horário habitual em todos os aparelhos, não há comparação de economia."))
    return itens
