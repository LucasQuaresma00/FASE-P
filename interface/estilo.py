"""Identidade visual da tela: CSS e pequenos componentes HTML.

Paleta: azul-marinho (menu), azul intenso (ações e destaques), branco (painéis), cinza muito claro (fundo),
cinza-azulado (texto secundário), verde (economia), âmbar/vermelho (limite e violações).
Os mesmos valores estão em .streamlit/config.toml, que cuida do tema base dos widgets.
"""
from __future__ import annotations

from html import escape

NAVY, AZUL, AZUL_SUAVE = "#1B2440", "#3B4BCC", "#E8EBFB"
FUNDO, TEXTO, MUDO, LINHA = "#F3F4FA", "#111827", "#6B7790", "#E6E9F2"
VERDE = "#15803D"
CINZA = "#98A2BC"
# postos tarifários: fundo suave (barras e gráficos) e marca (pontos de legenda)
POSTO_TOM = {"fora_ponta": "#E6F4EC", "intermediario": "#FFF1D6", "ponta": "#FBE0DE"}
POSTO_MARCA = {"fora_ponta": "#2E9B5F", "intermediario": "#D9962B", "ponta": "#D64545"}
POSTO_NOME = {"fora_ponta": "Fora de ponta", "intermediario": "Intermediário", "ponta": "Ponta"}

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
:root {{ --navy:{NAVY}; --azul:{AZUL}; --azul-suave:{AZUL_SUAVE}; --fundo:{FUNDO}; --texto:{TEXTO};
        --mudo:{MUDO}; --linha:{LINHA}; --verde:{VERDE}; }}
html, body, .stApp, [data-testid="stAppViewContainer"], button, input, select, textarea {{
  font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif !important; }}
.stApp {{ background: var(--fundo); color: var(--texto); }}

/* ---------- cabeçalho fixo (branco) ---------- */
[data-testid="stHeader"] {{ background: transparent; height: 72px; }}
[data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] {{ display: none !important; }}
.cab-app {{ position: fixed; top: 0; left: 0; right: 0; height: 72px; z-index: 999970; background: #fff;
  border-bottom: 1px solid var(--linha); display: flex; align-items: center; justify-content: space-between;
  padding: 0 28px; gap: 16px; }}
.cab-app .nome {{ font-size: 1.3rem; font-weight: 700; letter-spacing: -.01em; line-height: 1.2; }}
.cab-app .desc {{ font-size: .8rem; color: var(--mudo); line-height: 1.3; }}
.cab-app .resumo {{ background: var(--azul-suave); color: #2B3AB0; font-weight: 600; font-size: .85rem;
  border-radius: 999px; padding: 8px 18px; white-space: nowrap; }}
.cab-app .resumo i {{ font-style: normal; opacity: .45; margin: 0 .5em; }}

/* ---------- menu lateral (azul-marinho) ---------- */
section[data-testid="stSidebar"] {{ top: 72px; height: calc(100vh - 72px); background: var(--navy); border: 0; }}
section[data-testid="stSidebar"] > div {{ background: var(--navy); }}
[data-testid="stSidebarHeader"] {{ height: 1.6rem; padding: 0 .6rem; margin-bottom: .6rem; }}
[data-testid="stSidebarHeader"] button, [data-testid="stSidebarCollapseButton"] button {{ color: #9FB0D9; }}
[data-testid="stSidebarNav"] {{ padding: 0 .5rem 0; }}
[data-testid="stSidebarNavSeparator"], [data-testid="stSidebarNav"] + div hr {{ display: none; }}
[data-testid="stSidebarNavLink"] {{ color: #C3CCE6 !important; border-radius: 10px; padding: .6rem .85rem;
  margin-bottom: 4px; font-weight: 500; }}
[data-testid="stSidebarNavLink"] * {{ color: inherit !important; }}
[data-testid="stSidebarNavLink"]:hover {{ background: rgba(255,255,255,.07); }}
[data-testid="stSidebarNavLink"][aria-current="page"] {{ background: var(--azul); color: #fff !important; font-weight: 600; }}
.rodape-menu {{ position: fixed; bottom: 18px; left: 22px; font-size: .75rem; color: #8F9BBB; line-height: 1.45; }}
.rodape-menu b {{ color: #C3CCE6; font-weight: 600; }}
section[data-testid="stSidebar"] label p {{ color: #C3CCE6; font-size: .82rem; }}
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {{ color: #8F9BBB; line-height: 1.45; }}
section[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] {{ background: rgba(255,255,255,.07);
  border: 1px solid rgba(255,255,255,.14); color: #E6EBFA; }}
section[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"]:hover {{ background: rgba(255,255,255,.14); }}

/* ---------- área principal ---------- */
[data-testid="stMainBlockContainer"] {{ padding: 6.2rem 2rem 3rem; max-width: 1320px; }}
h1.pag-titulo {{ font-size: 1.65rem; font-weight: 700; letter-spacing: -.02em; margin: 0 0 .15rem; padding: 0; }}
[data-testid="stMarkdownContainer"] p.pag-desc {{ color: var(--mudo); margin: 0 0 1.1rem; font-size: .95rem; max-width: 80ch; line-height: 1.5; }}

div[class*="st-key-painel"] {{ background: #fff; border: 1px solid rgba(16,24,40,.05); border-radius: 16px;
  box-shadow: 0 1px 2px rgba(16,24,40,.04), 0 6px 20px rgba(16,24,40,.05); padding: 1.15rem 1.3rem 1.25rem; gap: .7rem; }}
[data-testid="stMarkdownContainer"] p.p-titulo {{ font-size: 1.02rem; font-weight: 650; letter-spacing: -.01em; margin: 0; line-height: 1.3; }}
[data-testid="stMarkdownContainer"] p.p-sub, [data-testid="stMarkdownContainer"] div.p-sub {{ font-size: .82rem; color: var(--mudo); margin: .15rem 0 .5rem; line-height: 1.45; }}
div[class*="st-key-painel"] + div[class*="st-key-painel"] {{ margin-top: .3rem; }}

/* ---------- indicadores (st.metric vira cartão) ---------- */
[data-testid="stMetric"] {{ background: #fff; border: 1px solid rgba(16,24,40,.04); border-radius: 14px; padding: .75rem 1rem;
  box-shadow: 0 1px 2px rgba(16,24,40,.04), 0 4px 14px rgba(16,24,40,.04); min-height: 112px; }}
[data-testid="stMetricLabel"] p {{ color: var(--mudo); font-size: .76rem; font-weight: 500; }}
[data-testid="stMetricValue"] {{ color: #2B3AB0; font-weight: 700; letter-spacing: -.02em; font-size: 1.5rem; }}
[data-testid="stMetricDelta"] {{ font-size: .78rem; font-weight: 600; }}

/* ---------- tabelas ---------- */
.tabela-wrap {{ overflow-x: auto; }}
table.tab {{ width: 100%; border-collapse: collapse; font-size: .88rem; border: 0 !important; }}
table.tab td, table.tab th {{ border-left: 0 !important; border-right: 0 !important; border-top: 0 !important; }}
table.tab td.nw {{ white-space: nowrap; }}
table.tab th {{ text-align: left; font-weight: 600; font-size: .74rem; color: var(--mudo); padding: .5rem .6rem;
  border-bottom: 1px solid var(--linha); white-space: nowrap; }}
table.tab td {{ padding: .62rem .6rem; border-bottom: 1px solid #F0F2F8; vertical-align: middle; }}
table.tab tr:last-child td {{ border-bottom: 0; }}
table.tab td.num, table.tab th.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
table.tab tr.total td {{ border-top: 1px solid var(--linha); background: #FAFBFE; }}
.pill {{ display: inline-block; padding: .18rem .6rem; border-radius: 999px; font-weight: 650; font-size: .85rem;
  background: var(--azul-suave); color: #2B3AB0; font-variant-numeric: tabular-nums; }}
.mudo {{ color: var(--mudo); font-size: .76rem; display: block; line-height: 1.3; }}
.tag {{ display: inline-block; padding: .1rem .5rem; border-radius: 6px; font-size: .72rem; font-weight: 600; }}
.tag.amb {{ background: #FFF1D6; color: #8A4B08; }}
.tag.vrd {{ background: #E3F5EA; color: #166534; }}
.tag.cnz {{ background: #EEF0F6; color: #4A5470; }}
.economia {{ color: var(--verde); font-weight: 600; }}

.rotulo {{ font-size: .78rem; color: var(--mudo); }}
div[class*="st-key-linha"] {{ border-bottom: 1px solid #F0F2F8; padding: .1rem 0; gap: 0; }}
div[class*="st-key-linha"]:last-child {{ border-bottom: 0; }}
div[class*="st-key-cab-eq"] {{ border-bottom: 1px solid var(--linha); padding-bottom: .1rem; }}
.celula {{ font-size: .88rem; line-height: 1.3; }}
.lbl-m {{ display: none; }}
.vazio {{ border: 1.5px dashed #CBD2E6; border-radius: 12px; padding: 1.1rem 1.2rem; background: #FAFBFE; color: #4A5470; font-size: .9rem; }}
.vazio b {{ color: var(--texto); }}
[data-testid="stMarkdownContainer"] p.acao-titulo {{ font-size: 1.1rem; font-weight: 650; margin: 0; }}
[data-testid="stDialog"] div[role="dialog"] {{ border-radius: 16px; }}
[data-testid="stBaseButton-secondary"] {{ background: #fff; border: 1px solid #D5DAEA; color: #1F2A55; }}
[data-testid="stBaseButton-tertiary"] {{ color: #5A6785; }}
[data-testid="stBaseButton-tertiary"]:hover {{ color: var(--azul); background: var(--azul-suave); }}

/* barra de 24 h */
.b24 {{ position: relative; height: 12px; border-radius: 6px; overflow: hidden; background: #EEF0F6; min-width: 120px; }}
.b24 span.f {{ position: absolute; top: 0; bottom: 0; }}
.b24 span.j {{ min-width: 5px; position: absolute; top: 2px; bottom: 2px; background: var(--azul); border-radius: 4px; opacity: .9; }}

/* legenda e listas explicativas */
.legenda {{ display: flex; flex-wrap: wrap; gap: .4rem 1.1rem; font-size: .78rem; color: #3E4863; margin: .1rem 0 .2rem; }}
.legenda .q {{ display: inline-block; width: 11px; height: 11px; border-radius: 3px; margin-right: .38rem; vertical-align: -1px; }}
ul.expl {{ list-style: none; padding: 0; margin: 0; }}
ul.expl li {{ display: flex; gap: .65rem; padding: .5rem 0; border-bottom: 1px solid #F0F2F8; font-size: .9rem; line-height: 1.45; }}
ul.expl li:last-child {{ border-bottom: 0; }}
ul.expl .m {{ display: block; flex: 0 0 8px; width: 8px; height: 8px; border-radius: 50%; margin-top: .5rem; }}
ul.expl .mk-ok {{ background: #2E9B5F; }} ul.expl .mk-alerta {{ background: #D9962B; }} ul.expl .mk-info {{ background: #9AA6C6; }}

/* resumo financeiro */
.eco-grande {{ font-size: 2rem; font-weight: 700; color: var(--verde); letter-spacing: -.02em; line-height: 1.1; }}
.eco-grande.neutro {{ color: #4A5470; }}
.cmp-linha {{ display: grid; grid-template-columns: 6.2rem 1fr 5.5rem; align-items: center; gap: .7rem; font-size: .84rem; margin: .38rem 0; }}
.cmp-linha .trilho {{ background: #EEF0F6; border-radius: 6px; height: 14px; overflow: hidden; }}
.cmp-linha .barra {{ height: 100%; border-radius: 6px; }}
.cmp-linha .val {{ text-align: right; font-weight: 600; font-variant-numeric: tabular-nums; }}

/* ---------- widgets nativos ---------- */
.stButton > button, [data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-primary"] {{ border-radius: 10px; font-weight: 600; }}
[data-testid="stBaseButton-primary"] {{ background: var(--azul); border-color: var(--azul); color: #fff; }}
[data-testid="stBaseButton-primary"]:hover {{ background: #2F3DB0; border-color: #2F3DB0; }}
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div, [data-testid="stNumberInputContainer"] {{ border-radius: 10px; }}
[data-testid="stAlert"] {{ border-radius: 12px; font-size: .9rem; }}
[data-testid="stExpander"] details {{ border-radius: 12px; border: 1px solid var(--linha); background: #fff; }}
[data-testid="stExpander"] summary {{ font-weight: 600; }}
[data-testid="stJson"] {{ border-radius: 12px; }}
@media (max-width: 640px) {{
  div[class*="st-key-cab-eq"] {{ display: none; }}
  .lbl-m {{ display: inline; color: var(--mudo); margin-right: .5rem; font-size: .78rem; }}
  div[class*="st-key-linha"] {{ padding: .6rem 0; gap: .15rem; }}
  div[class*="st-key-linha"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] {{ flex-direction: row; flex-wrap: nowrap; }}
  div[class*="st-key-linha"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] > div {{ min-width: 0; width: auto; flex: 0 0 auto; }}
}}
@media (max-width: 768px) {{
  .cab-app {{ padding-left: 64px; padding-right: 12px; }}
  .cab-app .resumo, .cab-app .desc {{ display: none; }}
  [data-testid="stMainBlockContainer"] {{ padding: 5.6rem 1rem 2rem; }}
  .cmp-linha {{ grid-template-columns: 5rem 1fr 4.6rem; }}
}}
@media (prefers-reduced-motion: reduce) {{ * {{ transition: none !important; animation: none !important; }} }}
</style>
"""


# ------------------------------------------------------------ formatação (pt-BR)
def num(v: float, casas: int = 2) -> str:
    return f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def rs(v: float | None, casas: int = 2) -> str:
    return "—" if v is None else f"R$ {num(v, casas)}"


def hhmm(minutos: int | None) -> str:
    return "—" if minutos is None else f"{minutos // 60:02d}:{minutos % 60:02d}"


def hhmm_slot(slot: int) -> str:
    """Intervalo de 30 min (como o Prolog devolve) -> 'HH:MM'."""
    return hhmm(slot * 30)


def intervalo_slots(ini: int, fim: int) -> str:
    return f"{hhmm_slot(ini)}–{hhmm_slot(fim)}"


# ------------------------------------------------------------ componentes HTML
def cabecalho(nome_cenario: str, n_equip: int, limite_w: int | None) -> str:
    lim = f"{num(limite_w, 0)} W" if limite_w else "sem limite"
    return ("<div class='cab-app'><div><div class='nome'>Planejamento Energético</div>"
            "<div class='desc'>Tarifa Branca otimizada com Prolog (CLP(FD))</div></div>"
            f"<div class='resumo'>{escape(nome_cenario)}<i>•</i>{n_equip} equipamento{'s' if n_equip != 1 else ''}"
            f"<i>•</i>limite {lim}</div></div>")


def titulo_pagina(titulo: str, descricao: str) -> str:
    return f"<h1 class='pag-titulo'>{escape(titulo)}</h1><p class='pag-desc'>{escape(descricao)}</p>"


def titulo_painel(titulo: str, sub: str | None = None) -> str:
    return f"<p class='p-titulo'>{escape(titulo)}</p>" + (f"<p class='p-sub'>{escape(sub)}</p>" if sub else "")


def faixa_de_postos(faixas: list[dict]) -> list[tuple[str, int, int]]:
    """Segmentos (posto, ini, fim), em minutos, cobrindo as 24 h: faixas do cenário + fora de ponta no restante."""
    segs, cursor = [], 0
    for f in sorted(faixas, key=lambda f: f["ini_min"]):
        if f["ini_min"] > cursor:
            segs.append(("fora_ponta", cursor, f["ini_min"]))
        segs.append((f["posto"], f["ini_min"], f["fim_min"]))
        cursor = f["fim_min"]
    if cursor < 1440:
        segs.append(("fora_ponta", cursor, 1440))
    return segs


def barra_24h(faixas: list[dict], janela: tuple[int, int] | None = None) -> str:
    """Barra de 24 h com os postos tarifários ao fundo e, opcionalmente, um período (minutos) em destaque."""
    partes = "".join(f"<span class='f' style='left:{a / 14.4:.2f}%;width:{(b - a) / 14.4:.2f}%;background:{POSTO_TOM[p]}'></span>"
                     for p, a, b in faixa_de_postos(faixas))
    if janela:
        partes += f"<span class='j' style='left:{janela[0] / 14.4:.2f}%;width:{(janela[1] - janela[0]) / 14.4:.2f}%'></span>"
    return f"<div class='b24'>{partes}</div>"


def legenda_postos(faixas: list[dict]) -> str:
    itens = []
    for posto in ("fora_ponta", "intermediario", "ponta"):
        trechos = [f"{hhmm(a)}–{hhmm(b)}" for p, a, b in faixa_de_postos(faixas) if p == posto]
        itens.append(f"<span><span class='q' style='background:{POSTO_TOM[posto]};outline:1px solid {POSTO_MARCA[posto]}55'></span>"
                     f"{POSTO_NOME[posto]} {' e '.join(trechos)}</span>")
    return "<div class='legenda'>" + "".join(itens) + "</div>"


def legenda(itens: list[tuple[str, str]]) -> str:
    """Legenda simples: [(cor de fundo CSS, texto)]."""
    return "<div class='legenda'>" + "".join(
        f"<span><span class='q' style='background:{cor}'></span>{escape(txt)}</span>" for cor, txt in itens) + "</div>"
