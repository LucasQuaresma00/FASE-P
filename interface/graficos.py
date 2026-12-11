"""Gráficos (Altair) desenhados a partir da resposta do Prolog.

- linha_do_tempo : 24 h, uma linha por aparelho; postos tarifários ao fundo, janela permitida,
                   horário habitual (cinza) e horário recomendado pelo Prolog (azul).
- grafico_potencia: potência simultânea (curva calculada pelo Prolog) contra o limite.
"""
from __future__ import annotations

import altair as alt
import pandas as pd

from estilo import AZUL, CINZA, POSTO_NOME, POSTO_TOM, faixa_de_postos
from estilo import hhmm_slot as hhmm

VERMELHO, AMBAR = "#D64545", "#D9770A"          # violação e limite (tons dos gráficos)
FONTE = "Inter, system-ui, sans-serif"


def _estilo(grafico):
    return (grafico.configure(font=FONTE, background="transparent").configure_view(stroke=None)
            .configure_axis(labelColor="#5A6785", titleColor="#5A6785", labelFontSize=11, titleFontSize=11,
                            gridColor="#EDEFF6", domainColor="#D5DAEA", tickColor="#D5DAEA"))


def _eixo_horas() -> alt.Axis:
    return alt.Axis(values=list(range(0, 25, 2)), labelExpr="datum.value + 'h'", title=None)


def _bandas(faixas: list[dict]) -> pd.DataFrame:
    """Postos tarifários do dia (faixas do cenário + fora de ponta no resto), em horas."""
    return pd.DataFrame([{"posto": POSTO_NOME[p], "cor": p, "ini": a / 60, "fim": b / 60}
                         for p, a, b in faixa_de_postos(faixas)])


def linha_do_tempo(req: dict, resp: dict | None = None) -> alt.LayerChart:
    eqs = [e for e in req["equipamentos"] if e.get("categoria") != "fixo"]
    nomes = [e["nome"] for e in eqs]
    rec = {p["id"]: p for p in resp["programacao"]} if resp and resp["status"] == "ok" else {}

    janelas = pd.DataFrame([{"Aparelho": e["nome"], "ini": e["janela_ini_min"] / 60, "fim": e["janela_fim_min"] / 60,
                             "Janela": f"{hhmm(e['janela_ini_min'] // 30)}–{hhmm(e['janela_fim_min'] // 30)}"}
                            for e in eqs])
    barras = []
    for e in eqs:
        p = rec.get(e["id"])
        if not p:
            continue
        barras.append({"Aparelho": e["nome"], "Plano": "Recomendado", "ini": p["inicio_slot"] / 2,
                       "fim": p["fim_slot"] / 2, "Horário": f"{hhmm(p['inicio_slot'])}–{hhmm(p['fim_slot'])}"})
        if p["habitual"]:
            h = p["habitual"]
            barras.append({"Aparelho": e["nome"], "Plano": "Habitual", "ini": h["inicio_slot"] / 2,
                           "fim": h["fim_slot"] / 2, "Horário": f"{hhmm(h['inicio_slot'])}–{hhmm(h['fim_slot'])}"})

    x = alt.X("ini:Q", scale=alt.Scale(domain=[0, 24], nice=False), axis=_eixo_horas())
    y = alt.Y("Aparelho:N", sort=nomes, title=None, axis=alt.Axis(labelLimit=180, labelFontSize=12, grid=False))
    bandas = _bandas(req["tarifa"].get("faixas", []))
    camadas = [
        alt.Chart(bandas).mark_rect().encode(
            x=x, x2="fim:Q", tooltip=[alt.Tooltip("posto:N", title="Posto")],
            color=alt.Color("cor:N", legend=None, scale=alt.Scale(domain=list(POSTO_TOM), range=list(POSTO_TOM.values())))),
        alt.Chart(janelas).mark_bar(height=alt.RelativeBandSize(0.92), color=AZUL, opacity=0.11, cornerRadius=6).encode(
            x=x, x2="fim:Q", y=y, tooltip=["Aparelho", alt.Tooltip("Janela:N", title="Janela permitida")]),
    ]
    if barras:
        df = pd.DataFrame(barras)
        deslocar = alt.YOffset("Plano:N", sort=["Recomendado", "Habitual"])
        camadas.append(alt.Chart(df).mark_bar(cornerRadius=4).encode(
            x=x, x2="fim:Q", y=y, yOffset=deslocar, tooltip=["Aparelho", "Plano", "Horário"],
            color=alt.Color("Plano:N", legend=None,
                            scale=alt.Scale(domain=["Recomendado", "Habitual"], range=[AZUL, CINZA]))))
    return _estilo(alt.layer(*camadas).resolve_scale(color="independent")
                   .properties(height=max(len(eqs), 1) * 62 + 40))


def _degrau(curva: list[int]) -> pd.DataFrame:
    return pd.DataFrame({"h": [s / 2 for s in range(len(curva) + 1)], "W": curva + [curva[-1]]})


def grafico_potencia(resp: dict) -> alt.LayerChart:
    pot = resp["potencia"]
    limite, rec = pot["limite_w"], pot["curva_w"]
    hab = (resp.get("habitual") or {}).get("curva_w")
    topo = max([limite or 0] + rec + (hab or [0])) * 1.18 or 1000
    x = alt.X("h:Q", scale=alt.Scale(domain=[0, 24], nice=False), axis=_eixo_horas())
    y = alt.Y("W:Q", scale=alt.Scale(domain=[0, topo]), axis=alt.Axis(title="Potência (W)", format=",.0f"))

    camadas = []
    if hab:
        if limite:  # trechos do habitual acima do limite (o Prolog também lista isso em viola/2)
            exc = pd.DataFrame([{"ini": s / 2, "fim": (s + 1) / 2, "de": limite, "ate": w}
                                for s, w in enumerate(hab) if w > limite])
            if len(exc):
                camadas.append(alt.Chart(exc).mark_rect(color=VERMELHO, opacity=0.35).encode(
                    x=alt.X("ini:Q", scale=alt.Scale(domain=[0, 24], nice=False)), x2="fim:Q", y="de:Q", y2="ate:Q"))
        camadas.append(alt.Chart(_degrau(hab)).mark_line(interpolate="step-after", color=CINZA,
                                                          strokeDash=[5, 4], strokeWidth=2).encode(x=x, y=y))
    d = _degrau(rec)
    camadas.append(alt.Chart(d).mark_area(interpolate="step-after", color=AZUL, opacity=0.16).encode(x=x, y=y))
    camadas.append(alt.Chart(d).mark_line(interpolate="step-after", color=AZUL, strokeWidth=2.4).encode(x=x, y=y))
    if limite:
        camadas.append(alt.Chart(pd.DataFrame({"W": [limite]})).mark_rule(color=AMBAR, strokeDash=[6, 4], strokeWidth=2)
                       .encode(y=alt.Y("W:Q", scale=alt.Scale(domain=[0, topo]))))
    return _estilo(alt.layer(*camadas).properties(height=250))
