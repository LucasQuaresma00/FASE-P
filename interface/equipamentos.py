"""Equipamentos: lista com adicionar / editar / remover (diálogos) e regras entre aparelhos."""
from __future__ import annotations

from html import escape

import streamlit as st

import cenario
import estilo
from cenario import DURACOES, TEMPOS, duracao_txt, minutos
from estilo import hhmm, num
from ui import gravar, html

SEM_HABITUAL = "Sem horário habitual"


# ------------------------------------------------------------ formulário (dentro de um diálogo)
def _form(nome: str, req: dict, e: dict | None) -> None:
    novo = e is None
    k = f"eq-{e['id'] if e else 'novo'}"
    faixas = req["tarifa"].get("faixas", [])
    nome_ap = st.text_input("Nome do equipamento", value=e["nome"] if e else "", key=f"{k}-nome", placeholder="Ex.: Ferro de passar")
    fixo = cenario.eh_fixo(e) if e else st.checkbox(
        "Carga fixa (fica ligada o dia todo, como a geladeira)", key=f"{k}-fixo",
        help="Não é programável: o motor só desconta sua potência do limite e soma seu custo no dia.")
    pot = st.number_input("Potência (W, inteiro)", min_value=1, step=50, format="%d", key=f"{k}-pot",
                          value=int(e["potencia_w"]) if e else 1000)
    campos = {"nome": nome_ap, "potencia_w": int(pot), "categoria": "fixo" if fixo else "flexivel",
              "duracao_min": 0, "janela_ini_min": 0, "janela_fim_min": 1440, "habitual_inicio_min": None}
    regras = None
    if not fixo:
        d0 = e.get("duracao_min", 60) if e else 60
        dur = st.selectbox("Duração necessária", DURACOES, index=DURACOES.index(d0) if d0 in DURACOES else 1,
                           format_func=duracao_txt, key=f"{k}-dur",
                           help="Funciona de forma contínua, uma vez por dia, em múltiplos de 30 min.")
        ini0 = hhmm(e["janela_ini_min"]) if e and "janela_ini_min" in e else "08:00"
        fim0 = hhmm(e["janela_fim_min"]) if e and "janela_fim_min" in e else "22:00"
        c1, c2 = st.columns(2)
        ini = c1.selectbox("Início permitido", TEMPOS[:-1], index=TEMPOS.index(ini0), key=f"{k}-ini")
        fim = c2.selectbox("Fim permitido", TEMPOS[1:], index=TEMPOS[1:].index(fim0), key=f"{k}-fim")
        hab0 = hhmm(e["habitual_inicio_min"]) if e and "habitual_inicio_min" in e else SEM_HABITUAL
        hab = st.selectbox("Horário habitual de início (opcional)", [SEM_HABITUAL] + TEMPOS[:-1],
                           index=([SEM_HABITUAL] + TEMPOS[:-1]).index(hab0), key=f"{k}-hab",
                           help="Serve para comparar o plano recomendado com o que você faz hoje e calcular a economia.")
        a, b = minutos(ini), minutos(fim)
        html(estilo.barra_24h(faixas, (a, b) if a < b else None))
        if a < b and dur > b - a:
            st.warning(f"A duração ({duracao_txt(dur)}) é maior que a janela ({duracao_txt(b - a)}). "
                       "Você pode salvar, mas o Prolog vai informar que não há solução.", icon=":material/warning:")
        campos.update(duracao_min=int(dur), janela_ini_min=a, janela_fim_min=b,
                      habitual_inicio_min=None if hab == SEM_HABITUAL else minutos(hab))
        outros = {x["id"]: x["nome"] for x in cenario.programaveis(req) if novo or x["id"] != e["id"]}
        if outros:
            atual = cenario.regras_do(req, e["id"]) if e else {"depois_de": [], "antes_de": [], "incompativeis": []}
            html("<div style='height:.5rem'></div><b>Ordem e convivência com outros equipamentos</b> (opcional)")
            st.caption("Deixe em branco quando tanto faz. O Prolog só respeita o que estiver marcado aqui.")
            depois = st.multiselect("Só pode começar depois que terminar:", list(outros), format_func=outros.get,
                                    default=[x for x in atual["depois_de"] if x in outros], key=f"{k}-r1",
                                    placeholder="Nenhum (tanto faz)",
                                    help="Ex.: a secadora só começa depois que a máquina de lavar terminar.")
            antes = st.multiselect("Precisa terminar antes de começar:", list(outros), format_func=outros.get,
                                   default=[x for x in atual["antes_de"] if x in outros], key=f"{k}-r2",
                                   placeholder="Nenhum (tanto faz)")
            inc = st.multiselect("Não pode funcionar ao mesmo tempo que:", list(outros), format_func=outros.get,
                                 default=[x for x in atual["incompativeis"] if x in outros], key=f"{k}-r3",
                                 placeholder="Nenhum (tanto faz)")
            regras = {"depois_de": depois, "antes_de": antes, "incompativeis": inc}
    erros = cenario.validar_aparelho(req, campos, regras)
    for msg in erros:
        st.error(msg, icon=":material/error:")
    if st.button("Adicionar equipamento" if novo else "Salvar alterações", type="primary", disabled=bool(erros), key=f"{k}-ok"):
        cenario.salvar_aparelho(req, campos, regras, e["id"] if e else None)
        gravar(nome, req, "Equipamento salvo.")


@st.dialog("Adicionar equipamento", width="large")
def dialogo_adicionar(nome: str, req: dict):
    _form(nome, req, None)


@st.dialog("Editar equipamento", width="large")
def dialogo_editar(nome: str, req: dict, id_: str):
    e = cenario.achar(req, id_)
    if e is None:
        st.error("Equipamento não encontrado.")
        return
    _form(nome, req, e)


@st.dialog("Remover equipamento")
def dialogo_remover(nome: str, req: dict, id_: str):
    e = cenario.achar(req, id_)
    if e is None:
        st.error("Equipamento não encontrado.")
        return
    st.write(f"Remover **{e['nome']}** do cenário? As regras que citam esse equipamento também saem.")
    c1, c2 = st.columns(2)
    if c1.button("Remover", type="primary", width="stretch", key=f"rm-ok-{id_}"):
        cenario.remover_aparelho(req, id_)
        gravar(nome, req, "Equipamento removido.")
    if c2.button("Cancelar", width="stretch", key=f"rm-no-{id_}"):
        st.rerun()


# ------------------------------------------------------------ lista
def tabela(nome: str, req: dict, prefixo: str, detalhada: bool = False) -> None:
    """Uma linha por equipamento, com editar/remover. `detalhada` acrescenta a barra de 24 h da janela."""
    eqs = req["equipamentos"]
    if not eqs:
        st.info("**Nenhum equipamento cadastrado.** Adicione os aparelhos que você quer programar; "
                "cada um é uma tarefa independente no planejamento.")
        return
    faixas = req["tarifa"].get("faixas", [])
    larg = [2.6, 1.2, 1.2, 1.8, 1.2] + ([2.6] if detalhada else []) + [1.1]
    rotulos = ["Equipamento", "Potência", "Duração", "Janela permitida", "Habitual"] + (["Janela no dia"] if detalhada else []) + ["Ações"]
    with st.container(key=f"cab-eq-{prefixo}"):
        for col, r in zip(st.columns(larg), rotulos):
            col.markdown(f"<span class='rotulo'><b>{r}</b></span>", unsafe_allow_html=True)

    def lm(r):  # rótulo visível só no celular
        return f"<span class='lbl-m'>{r}</span>"

    for e in eqs:
        fixo = cenario.eh_fixo(e)
        with st.container(key=f"linha-{prefixo}-{e['id']}"):
            cols = st.columns(larg, vertical_alignment="center")
            cols[0].markdown(f"<div class='celula'><b>{escape(e['nome'])}</b>"
                             + (" <span class='tag cnz'>carga fixa</span>" if fixo else "") + "</div>", unsafe_allow_html=True)
            cols[1].markdown(f"<div class='celula'>{lm('Potência')}{num(e['potencia_w'], 0)} W</div>", unsafe_allow_html=True)
            cols[2].markdown(f"<div class='celula'>{lm('Duração')}{'24 h' if fixo else duracao_txt(e['duracao_min'])}</div>",
                             unsafe_allow_html=True)
            janela = "dia todo" if fixo else f"{hhmm(e['janela_ini_min'])}–{hhmm(e['janela_fim_min'])}"
            cols[3].markdown(f"<div class='celula'>{lm('Janela permitida')}{janela}</div>", unsafe_allow_html=True)
            hab = hhmm(e["habitual_inicio_min"]) if "habitual_inicio_min" in e else "—"
            cols[4].markdown(f"<div class='celula'>{lm('Habitual')}{hab}</div>", unsafe_allow_html=True)
            if detalhada:
                cols[5].markdown(estilo.barra_24h(faixas, (0, 1440) if fixo else (e["janela_ini_min"], e["janela_fim_min"])),
                                 unsafe_allow_html=True)
            ac = cols[-1].columns(2)
            if ac[0].button("", key=f"ed-{prefixo}-{e['id']}", icon=":material/edit:", type="tertiary", help="Editar"):
                dialogo_editar(nome, req, e["id"])
            if ac[1].button("", key=f"rm-{prefixo}-{e['id']}", icon=":material/delete:", type="tertiary", help="Remover"):
                dialogo_remover(nome, req, e["id"])


# ------------------------------------------------------------ regras entre equipamentos
def painel_regras(nome: str, req: dict) -> None:
    nomes = {e["id"]: e["nome"] for e in req["equipamentos"]}
    prog = {e["id"]: e["nome"] for e in cenario.programaveis(req)}
    explica = {"incompativeis": ("↔", "não podem funcionar ao mesmo tempo"),
               "precedencias": ("→", "o primeiro termina antes de o segundo começar")}
    with st.container(key="painel-regras"):
        html(estilo.titulo_painel("Regras entre equipamentos", "Restrições que o Prolog respeita ao escolher os horários"))
        regras = cenario.listar_regras(req)
        if not regras:
            st.caption("Nenhuma regra cadastrada.")
        for tipo, a, b in regras:
            c = st.columns([6, 1], vertical_alignment="center")
            seta, texto = explica[tipo]
            c[0].markdown(f"**{nomes.get(a, a)}** {seta} **{nomes.get(b, b)}** · {texto}")
            if c[1].button("", key=f"rg-del-{tipo}-{a}-{b}", icon=":material/delete:", type="tertiary", help="Remover regra"):
                cenario.remover_regra(req, tipo, a, b)
                gravar(nome, req, "Regra removida.")
        if len(prog) < 2:
            st.caption("Cadastre ao menos dois equipamentos programáveis para criar regras.")
            return
        c = st.columns([2, 2, 2, 1.2], vertical_alignment="bottom")
        tipo = c[0].selectbox("Regra", list(cenario.TIPOS_REGRA), format_func=cenario.TIPOS_REGRA.get, key="rg-tipo")
        a = c[1].selectbox("Equipamento A", list(prog), format_func=prog.get, key="rg-a")
        b = c[2].selectbox("Equipamento B", list(prog), index=1, format_func=prog.get, key="rg-b")
        if c[3].button("Adicionar", icon=":material/add:", key="rg-add", width="stretch"):
            try:
                cenario.adicionar_regra(req, tipo, a, b)
            except ValueError as err:
                st.error(str(err))
            else:
                gravar(nome, req, "Regra adicionada.")


# ------------------------------------------------------------ página
def pagina(nome: str, req: dict) -> None:
    html(estilo.titulo_pagina("Equipamentos", "Cadastre os aparelhos, a janela em que cada um pode funcionar e o horário em que você costuma usá-lo."))
    with st.container(key="painel-equip-lista"):
        a, b = st.columns([3, 1.2], vertical_alignment="center")
        n = len(req["equipamentos"])
        a.markdown(estilo.titulo_painel("Equipamentos cadastrados", f"{n} equipamento{'s' if n != 1 else ''} no cenário"),
                   unsafe_allow_html=True)
        if b.button("Adicionar equipamento", icon=":material/add:", type="primary", width="stretch", key="add-eq"):
            dialogo_adicionar(nome, req)
        tabela(nome, req, "eq", detalhada=True)
        html(estilo.legenda_postos(req["tarifa"].get("faixas", [])))
        st.caption("A barra azul mostra a janela permitida; as cores de fundo são os postos tarifários. "
                   "Se o horário habitual estiver preenchido, o planejamento calcula a economia.")
    painel_regras(nome, req)
