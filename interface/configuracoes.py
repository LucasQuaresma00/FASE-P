"""Configurações do cenário: limite de potência, preços da Tarifa Branca e horários dos postos tarifários."""
from __future__ import annotations

import streamlit as st

import cenario
import estilo
from cenario import TEMPOS, minutos
from estilo import hhmm, num, rs
from ui import gravar, html

PADRAO_POSTOS = {"inter_ini": 1020, "ponta_ini": 1080, "ponta_fim": 1260, "inter_fim": 1320}


def formulario(nome: str, req: dict, k: str) -> None:
    t = req["tarifa"]
    faixas_atuais = t.get("faixas", [])
    hs = cenario.horarios_dos_postos(faixas_atuais) or PADRAO_POSTOS
    if faixas_atuais and not cenario.faixas_cabem_no_formulario(faixas_atuais):
        st.warning("Os postos deste cenário têm um formato personalizado que este formulário não representa. "
                   "Ao salvar, serão substituídos pelo formato abaixo.", icon=":material/warning:")

    c1, c2 = st.columns([2, 1], vertical_alignment="bottom")
    sem = c1.checkbox("Sem limite de potência", value="limite_potencia_w" not in req, key=f"{k}-sem")
    limite = c2.number_input("Limite máximo de potência (W)", min_value=100, step=500, key=f"{k}-lim", disabled=sem,
                             value=int(req.get("limite_potencia_w", 8000)),
                             help="Soma máxima dos equipamentos ligados ao mesmo tempo (capacidade do disjuntor).")
    st.markdown("**Postos tarifários**")

    def hora(rotulo, chave, col, opcoes):
        return col.selectbox(rotulo, opcoes, index=opcoes.index(hhmm(hs[chave])), key=f"{k}-{chave}")

    def preco(rotulo, chave, col):
        return col.number_input(rotulo, min_value=0.0, step=0.01, format="%.5f", value=float(t[chave]), key=f"{k}-p-{chave}")

    c = st.columns([1.3, 1, 1, 1.1], vertical_alignment="bottom")
    c[0].markdown("**Ponta**")
    p_ini, p_fim = hora("Início", "ponta_ini", c[1], TEMPOS[:-1]), hora("Fim", "ponta_fim", c[2], TEMPOS[1:])
    preco_p = preco("Preço (R$/kWh)", "ponta", c[3])
    c = st.columns([1.3, 1, 1, 1.1], vertical_alignment="bottom")
    c[0].markdown("**Intermediário**")
    i_ini, i_fim = hora("Começa às", "inter_ini", c[1], TEMPOS[:-1]), hora("Termina às", "inter_fim", c[2], TEMPOS[1:])
    preco_i = preco("Preço (R$/kWh)", "intermediario", c[3])
    st.caption("O intermediário vai do horário de início até o começo da ponta e do fim da ponta até o horário de término. "
               "Deixe igual ao da ponta para não ter intermediário nesse lado.")
    c = st.columns([1.3, 2.1, 1.1], vertical_alignment="bottom")
    c[0].markdown("**Fora de ponta**")
    c[1].caption("Todos os demais horários")
    preco_f = preco("Preço (R$/kWh)", "fora_ponta", c[2])

    erros, faixas = [], []
    try:
        faixas = cenario.faixas_dos_horarios(minutos(i_ini), minutos(p_ini), minutos(p_fim), minutos(i_fim))
    except ValueError as e:
        erros.append(f"Horários dos postos: {e}.")
    precos = {"fora_ponta": round(preco_f, 5), "intermediario": round(preco_i, 5), "ponta": round(preco_p, 5)}
    if min(precos.values()) <= 0:
        erros.append("Os três preços devem ser maiores que zero.")
    if faixas:
        erros += cenario.validar_tarifa(precos, faixas, None if sem else int(limite))
        html(estilo.barra_24h(faixas) + estilo.legenda_postos(faixas))
    if not erros and not (preco_f <= preco_i <= preco_p):
        st.warning("Normalmente fora de ponta ≤ intermediário ≤ ponta. Confira os preços.", icon=":material/warning:")
    for e in dict.fromkeys(erros):
        st.error(e, icon=":material/error:")
    if st.button("Salvar configurações", type="primary", disabled=bool(erros), key=f"{k}-ok", icon=":material/save:"):
        req["tarifa"] = {**precos, "faixas": faixas}
        req.pop("limite_potencia_w", None)
        if not sem:
            req["limite_potencia_w"] = int(limite)
        gravar(nome, req, "Configurações salvas.")


@st.dialog("Configurações do cenário", width="large")
def dialogo(nome: str, req: dict):
    formulario(nome, req, "cfgd")


def resumo(req: dict) -> None:
    """Leitura rápida do cenário (somente exibição)."""
    faixas, precos = req["tarifa"].get("faixas", []), req["tarifa"]
    linhas = ""
    for posto in ("fora_ponta", "intermediario", "ponta"):
        trechos = [f"{hhmm(a)}–{hhmm(b)}" for p, a, b in estilo.faixa_de_postos(faixas) if p == posto]
        horario = "demais horários" if posto == "fora_ponta" else "<br>".join(trechos) or "—"
        linhas += (f"<tr><td class='nw'><span style='color:{estilo.POSTO_MARCA[posto]}'>●</span> {estilo.POSTO_NOME[posto]}</td>"
                   f"<td class='nw'>{horario}</td><td class='num nw'>{rs(precos[posto], 5)}</td></tr>")
    lim = req.get("limite_potencia_w")
    html(f"<div class='celula'><span class='rotulo'>Limite máximo de potência simultânea</span><br>"
         f"<b style='font-size:1.25rem'>{num(lim, 0) + ' W' if lim else 'sem limite'}</b></div>"
         "<div class='tabela-wrap'><table class='tab'><tr><th>Posto</th><th>Horário</th><th class='num'>R$/kWh</th></tr>"
         + linhas + "</table></div>" + estilo.barra_24h(faixas))


def pagina(nome: str, req: dict) -> None:
    html(estilo.titulo_pagina("Configurações", "Limite de potência, preços da Tarifa Branca e horários dos postos tarifários."))
    with st.container(key="painel-cfg-form"):
        formulario(nome, req, "cfgp")
