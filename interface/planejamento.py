"""Página Planejamento: resumo do cenário, botão Otimizar e o que o Prolog devolveu."""
from __future__ import annotations

import copy
from html import escape

import streamlit as st

import cenario
import configuracoes
import equipamentos
import estilo
import explicacao
import graficos
import motor
from estilo import intervalo_slots, num, rs
from ui import html


# ------------------------------------------------------------ textos do diagnóstico
def frase(item: dict, nomes: dict) -> str:
    """Termo devolvido pelo Prolog ({tipo, args}) -> frase."""
    t, a = item["tipo"], item["args"]

    def n(i):
        return nomes.get(i, i)

    return {
        "falta_horario": lambda: f"{n(a[0])} não tem horário na programação.",
        "fora_da_janela": lambda: f"{n(a[0])} às {estilo.hhmm_slot(a[1])} sai da janela permitida.",
        "potencia_excedida": lambda: f"Às {estilo.hhmm_slot(a[0])} a potência chega a {a[1]} W e passa do limite de {a[2]} W.",
        "incompativeis": lambda: f"{n(a[0])} e {n(a[1])} são incompatíveis, mas funcionariam ao mesmo tempo.",
        "precedencia": lambda: f"{n(a[0])} deveria terminar antes de {n(a[1])} começar.",
        "carga_fixa_excede_limite": lambda: "As cargas fixas (ex.: geladeira) já passam do limite de potência.",
        "janela_menor_que_duracao": lambda: f"A janela permitida de {n(a[0])} é menor que a duração dele.",
        "potencia_acima_do_limite": lambda: (f"{n(a[0])} consome {a[1]} W, acima dos {a[2]} W "
                                             "disponíveis (limite menos cargas fixas)."),
    }[t]()


RELAXAMENTOS = {
    "limite_de_potencia": "Aumentar o limite de potência.",
    "incompatibilidades": "Retirar as incompatibilidades entre aparelhos.",
    "precedencias": "Retirar as regras de ordem (um aparelho só depois de outro).",
}


def lista(itens: list[tuple[str, str]]) -> str:
    """Lista com marcador colorido: [(ok | info | alerta, html)]."""
    return "<ul class='expl'>" + "".join(f"<li><span class='m mk-{marca}'></span><span>{t}</span></li>" for marca, t in itens) + "</ul>"


# ------------------------------------------------------------ indicadores
def indicadores(ultimo: dict | None, nome: str, req: dict) -> None:
    resp = ultimo["resp"] if ultimo and ultimo["nome"] == nome and ultimo["resp"]["status"] == "ok" else None
    hab, eco = (resp["habitual"], resp["economia"]) if resp else (None, None)
    pot = resp["potencia"] if resp else None
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Custo recomendado", rs(resp["custo_programavel_rs"]) if resp else "—", help="Só os aparelhos programáveis.")
    c2.metric("Custo no horário habitual", rs(hab["custo_programavel_rs"]) if hab else "—")
    c3.metric("Economia no dia", rs(eco["rs"]) if eco else "—",
              f"-{eco['percentual']:.0f}% no custo" if eco else None, delta_color="inverse")
    if pot:
        lim = f"limite {num(pot['limite_w'], 0)} W" if pot["limite_w"] else "sem limite"
        c4.metric(f"Pico de potência ({lim})", f"{num(pot['pico_w'], 0)} W")
    else:
        lim = req.get("limite_potencia_w")
        c4.metric("Limite de potência", f"{num(lim, 0)} W" if lim else "sem limite")
    if resp:
        st.caption(f"Custo total do dia, com as cargas fixas: {rs(resp['custo_total_rs'])} "
                   f"(cargas fixas: {rs(resp['custo_fixo_rs'])}). Estimativa de TE+TUSD, sem tributos nem bandeira.")


# ------------------------------------------------------------ ação: otimizar
def otimizar(req: dict, nome: str) -> str | None:
    """Chama o Prolog e guarda o resultado na sessão. Devolve a mensagem de erro de infraestrutura, se houver."""
    try:
        with st.spinner("O Prolog está procurando a programação de menor custo…"):
            st.session_state["ultimo"] = {"nome": nome, "req": copy.deepcopy(req), "resp": motor.executar(req)}
    except motor.ErroMotor as e:
        return str(e)
    return None


def painel_otimizacao(nome: str, req: dict) -> str | None:
    """Painel com o botão. Devolve o erro de infraestrutura (swipl ausente, timeout), se houver."""
    n = len(cenario.programaveis(req))
    lim = req.get("limite_potencia_w")
    erro = None
    with st.container(key="painel-acao"):
        c1, c2 = st.columns([3, 1.2], vertical_alignment="center")
        c1.markdown(f"<p class='acao-titulo'>Encontrar a programação de menor custo</p>"
                    f"<p class='p-sub'>O Prolog define o horário de início de cada um dos {n} equipamentos, respeitando a janela, "
                    f"a duração e o limite de {num(lim, 0) + ' W' if lim else 'potência (sem limite)'}, e escolhe a combinação "
                    "mais barata na Tarifa Branca.</p>", unsafe_allow_html=True)
        clicou = c2.button("Otimizar horários", type="primary", icon=":material/bolt:", width="stretch", key="btn-otimizar")
        if n == 0:
            st.info("Cadastre ao menos um aparelho programável (página Equipamentos) para poder otimizar.")
            return None
        if clicou:
            erro = otimizar(req, nome)
        ultimo = st.session_state.get("ultimo")
        if erro:
            st.error(erro)
        elif ultimo and ultimo["nome"] == nome and ultimo["req"] != req:
            st.warning("O cenário foi editado depois da última otimização. Clique em **Otimizar horários** para atualizar.")
        elif ultimo and ultimo["nome"] == nome:
            e = ultimo["resp"].get("estatisticas")
            tempo = f" · CLP(FD) {e['tempo_ms']} ms" if e else ""
            html(f"<p class='p-sub'>Última execução{tempo}.</p>")
        else:
            html("<p class='p-sub'>Nenhuma otimização executada ainda. Os resultados aparecem abaixo depois do primeiro clique.</p>")
    return erro


# ------------------------------------------------------------ resultado: caso factível
def aviso_habitual(resp: dict, nomes: dict) -> None:
    hab = resp["habitual"]
    if hab and not hab["valida"]:
        st.warning("**O horário habitual não é uma programação válida**, então a economia não é calculada. "
                   "Violações encontradas pelo Prolog (`viola/2`):\n\n"
                   + "\n".join(f"- {frase(v, nomes)}" for v in hab["violacoes"]))
    elif not hab:
        st.info("Informe o horário habitual em todos os aparelhos para comparar com a programação recomendada.")


def painel_programacao(req: dict, resp: dict) -> None:
    faixas = req["tarifa"].get("faixas", [])
    linhas = ""
    for p in explicacao.em_ordem(resp["programacao"]):
        h = p["habitual"]
        linhas += (f"<tr><td><b>{escape(p['nome'])}</b><span class='mudo'>{num(p['potencia_w'], 0)} W</span></td>"
                   f"<td class='nw'>{intervalo_slots(h['inicio_slot'], h['fim_slot']) if h else '—'}</td>"
                   f"<td class='nw'><span class='pill'>{intervalo_slots(p['inicio_slot'], p['fim_slot'])}</span></td>"
                   f"<td style='min-width:140px'>{estilo.barra_24h(faixas, (p['inicio_slot'] * 30, p['fim_slot'] * 30))}</td>"
                   f"<td class='num'>{num(p['energia_kwh'], 3)} kWh</td>"
                   f"<td class='num'>{rs(h['custo_rs']) if h else '—'}</td>"
                   f"<td class='num'><b>{rs(p['custo_rs'])}</b></td>"
                   f"<td class='num economia'>{rs(h['economia_rs']) if h else '—'}</td></tr>")
    total_kwh = sum(p["energia_kwh"] for p in resp["programacao"])
    linhas += (f"<tr class='total'><td colspan='4'><b>Total dos aparelhos programáveis</b></td>"
               f"<td class='num'><b>{num(total_kwh, 3)} kWh</b></td><td></td>"
               f"<td class='num'><b>{rs(resp['custo_programavel_rs'])}</b></td><td></td></tr>")
    with st.container(key="painel-programacao"):
        html(estilo.titulo_painel("Programação recomendada", "Horário de cada aparelho escolhido pelo Prolog, sobre os postos do dia")
             + "<div class='tabela-wrap'><table class='tab'><tr><th>Aparelho</th><th>Habitual</th><th>Recomendado</th><th>No dia</th>"
               "<th class='num'>Energia</th><th class='num'>Custo habitual</th><th class='num'>Custo recomendado</th>"
               "<th class='num'>Economia</th></tr>" + linhas + "</table></div>"
             + estilo.legenda_postos(faixas)
             + "<p class='p-sub'>A faixa azul marca o período recomendado; as cores de fundo são os postos tarifários. "
               "Valores em R$ arredondados a 2 casas; a memória de cálculo mostra a conta completa.</p>")
        with st.expander("Memória de cálculo (por aparelho e por posto tarifário)"):
            for p in resp["programacao"]:
                st.markdown(f"**{p['nome']}**, {intervalo_slots(p['inicio_slot'], p['fim_slot'])} · {p['potencia_w']} W")
                for ln in p["por_posto"]:
                    st.markdown(f"- {ln['intervalos'] * 30} min no posto *{estilo.POSTO_NOME[ln['posto']].lower()}*: "
                                f"{num(ln['kwh'], 4)} kWh × R$ {num(ln['preco_kwh'], 5)}/kWh = **{rs(ln['custo_rs'], 4)}**")


def painel_linha_do_tempo(req: dict, resp: dict | None) -> None:
    itens = [(estilo.CINZA, "Horário habitual"), (f"{estilo.AZUL}33", "Janela permitida")]
    if resp:
        itens.insert(0, (estilo.AZUL, "Recomendado pelo Prolog"))
    with st.container(key="painel-tempo"):
        html(estilo.titulo_painel("Linha do tempo de 24 horas",
                                  "Cada aparelho em sua linha, sobre os postos tarifários do dia" if resp else
                                  "Janelas permitidas; a recomendação do Prolog aparece aqui depois de otimizar")
             + estilo.legenda_postos(req["tarifa"].get("faixas", [])) + estilo.legenda(itens))
        st.altair_chart(graficos.linha_do_tempo(req, resp), theme=None, width="stretch")


def painel_potencia(resp: dict) -> None:
    pot, hab = resp["potencia"], resp["habitual"]
    lim = pot["limite_w"]
    tags = f"<span class='tag vrd'>Pico recomendado: {num(pot['pico_w'], 0)} W</span>"
    if hab and lim and max(hab["curva_w"]) > lim:
        tags += f" <span class='tag amb'>Habitual excede o limite: {num(max(hab['curva_w']), 0)} W</span>"
    elif hab:
        tags += f" <span class='tag cnz'>Pico habitual: {num(max(hab['curva_w']), 0)} W</span>"
    itens = [(estilo.AZUL, "Recomendado"), (estilo.CINZA, "Habitual")] + ([(graficos.AMBAR, "Limite")] if lim else [])
    with st.container(key="painel-potencia"):
        html(estilo.titulo_painel("Potência simultânea", "Soma dos aparelhos ligados em cada intervalo de 30 min, contra o limite")
             + f"<div>{tags}</div>" + estilo.legenda(itens))
        st.altair_chart(graficos.grafico_potencia(resp), theme=None, width="stretch")


def painel_resumo_financeiro(resp: dict) -> None:
    hab, eco = resp["habitual"], resp["economia"]
    co = resp["custo_programavel_rs"]
    with st.container(key="painel-financeiro"):
        c1, c2 = st.columns([1, 1.5], vertical_alignment="center")
        titulo = estilo.titulo_painel("Resumo financeiro", "Estimativa para um dia")
        if eco:
            ch = hab["custo_programavel_rs"]
            topo = max(ch, co) or 1
            with c1:
                html(titulo + f"<div class='eco-grande'>{rs(eco['rs'])}</div>"
                              f"<div class='p-sub'>de economia · {num(eco['percentual'], 1)}% do custo habitual</div>")
            with c2:
                html(f"<div class='cmp-linha'><span>Habitual</span><div class='trilho'><div class='barra' "
                     f"style='width:{ch / topo * 100:.1f}%;background:{estilo.CINZA}'></div></div><span class='val'>{rs(ch)}</span></div>"
                     f"<div class='cmp-linha'><span>Recomendado</span><div class='trilho'><div class='barra' "
                     f"style='width:{co / topo * 100:.1f}%;background:{estilo.AZUL}'></div></div><span class='val'>{rs(co)}</span></div>")
        else:
            motivo = ("O horário habitual não respeita as regras do cenário, então não serve de base de comparação."
                      if hab else "Informe o horário habitual de todos os aparelhos para comparar com o plano recomendado.")
            with c1:
                html(titulo + f"<div class='eco-grande neutro'>{rs(co)}</div><div class='p-sub'>custo do plano recomendado</div>")
            with c2:
                st.warning("**Sem comparação com o horário habitual.** " + motivo)
        if resp["custo_fixo_rs"] > 0:
            html(f"<p class='p-sub' style='margin-top:12px'>Aparelhos programáveis {rs(co)} + cargas fixas {rs(resp['custo_fixo_rs'])} = "
                 f"<b>total do dia {rs(resp['custo_total_rs'])}</b>. As cargas fixas custam o mesmo em qualquer plano.</p>")


def painel_explicacao(req: dict, resp: dict) -> None:
    with st.container(key="painel-explicacao"):
        html(estilo.titulo_painel("Por que esse plano", "Leitura dos horários que o Prolog devolveu, aparelho por aparelho")
             + lista(explicacao.explicar(req, resp)))


def mostrar_ok(req: dict, resp: dict, nomes: dict) -> None:
    aviso_habitual(resp, nomes)
    painel_resumo_financeiro(resp)
    painel_programacao(req, resp)
    painel_linha_do_tempo(req, resp)
    painel_potencia(resp)
    painel_explicacao(req, resp)


# ------------------------------------------------------------ resultado: sem solução
def mostrar_infactivel(req: dict, resp: dict, nomes: dict) -> None:
    with st.container(key="painel-sem-solucao"):
        html(estilo.titulo_painel("Sem programação possível", "O Prolog verificou as restrições e não achou nenhuma combinação válida"))
        st.error("**Não existe programação que satisfaça todas as restrições.** Para o Prolog, isso é simplesmente a falha da busca.")
        if resp["causas"]:
            html("<p class='p-titulo'>Causas encontradas nos dados</p>"
                 + lista([("alerta", escape(frase(c, nomes))) for c in resp["causas"]]))
        if resp["relaxamentos"]:
            html("<p class='p-titulo' style='margin-top:.6rem'>O que resolveria (uma restrição a menos por vez; o Prolog testa de novo)</p>"
                 + lista([("ok", RELAXAMENTOS[r]) for r in resp["relaxamentos"]]))
        else:
            st.markdown("Nenhuma restrição sozinha explica o conflito: é uma combinação delas.")
    painel_linha_do_tempo(req, None)


# ------------------------------------------------------------ transparência
def painel_prolog(ultimo: dict) -> None:
    e = ultimo["resp"]["estatisticas"]
    with st.container(key="painel-prolog"):
        html(estilo.titulo_painel("O que o Prolog recebeu e respondeu",
                                  f"{e['tempo_ms']} ms · {num(e['inferencias'], 0)} inferências"))
        a, b = st.columns(2)
        a.caption("Enviado (JSON)")
        a.json(ultimo["req"], expanded=False)
        b.caption("Recebido (JSON)")
        b.json(ultimo["resp"], expanded=False)


# ------------------------------------------------------------ página
def resultados(req: dict, nome: str, ultimo: dict | None) -> None:
    if not ultimo or ultimo["nome"] != nome:
        with st.container(key="painel-programacao"):
            html(estilo.titulo_painel("Programação recomendada", "Horários encontrados pelo Prolog para cada aparelho")
                 + "<div class='vazio'><b>Ainda não há programação.</b> Revise os equipamentos e as configurações e clique em "
                   "<b>Otimizar horários</b>. O Prolog vai preencher esta tabela com o início, o fim, a energia e o custo de cada aparelho.</div>")
        painel_linha_do_tempo(req, None)
        return
    resp, nomes = ultimo["resp"], {e["id"]: e["nome"] for e in ultimo["req"]["equipamentos"]}
    if resp["status"] == "ok":
        mostrar_ok(ultimo["req"], resp, nomes)
    elif resp["status"] == "infactivel":
        mostrar_infactivel(ultimo["req"], resp, nomes)
    else:
        st.error(f"O Prolog rejeitou o cenário: {resp['mensagem']}")
    if resp["status"] != "erro":
        painel_prolog(ultimo)


def pagina(nome: str, req: dict) -> None:
    html(estilo.titulo_pagina("Planejamento Energético", req.get("descricao", nome)))
    kpis = st.empty()
    esq, dir_ = st.columns([5, 3], gap="medium")
    with esq:
        with st.container(key="painel-equip"):
            a, b = st.columns([3, 1.3], vertical_alignment="center")
            a.markdown(estilo.titulo_painel("Equipamentos cadastrados", "Cada aparelho é uma tarefa independente, usada uma vez ao dia"),
                       unsafe_allow_html=True)
            if b.button("Adicionar", icon=":material/add:", type="secondary", width="stretch", key="add-plan"):
                equipamentos.dialogo_adicionar(nome, req)
            equipamentos.tabela(nome, req, "plan")
    with dir_:
        with st.container(key="painel-config"):
            a, b = st.columns([2, 1.3], vertical_alignment="center")
            a.markdown(estilo.titulo_painel("Configurações do cenário", "Limite e Tarifa Branca"), unsafe_allow_html=True)
            if b.button("Editar", icon=":material/tune:", type="secondary", width="stretch", key="edit-cfg"):
                configuracoes.dialogo(nome, req)
            configuracoes.resumo(req)
    erro = painel_otimizacao(nome, req)
    ultimo = st.session_state.get("ultimo")
    with kpis.container():
        indicadores(ultimo, nome, req)
    if not erro and cenario.programaveis(req):
        resultados(req, nome, ultimo)
