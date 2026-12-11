"""Interface (Streamlit):  streamlit run interface/app.py

Três páginas: Planejamento (resumo + otimizar + resultado), Equipamentos e Configurações.
O cenário vive na sessão como um dict no mesmo formato do JSON que o Prolog recebe; cada edição é gravada
em dados/<cenário>.json (o original em cenarios/ nunca é alterado). O Prolog valida de novo e decide.
"""
from __future__ import annotations

import streamlit as st

import cenario
import configuracoes
import equipamentos
import estilo
import planejamento
from ui import html

st.set_page_config(page_title="Planejamento Energético", page_icon=":material/bolt:", layout="wide")


def sidebar() -> str:
    arquivos = cenario.nomes()
    with st.sidebar:
        nome = st.selectbox("Cenário", arquivos, format_func=lambda s: s.replace("_", " "))
        if cenario.foi_editado(nome) and st.button("Restaurar cenário original", width="stretch", icon=":material/restore:"):
            cenario.restaurar(nome)
            st.session_state.pop(f"req:{nome}", None)
            st.rerun()
        html("<div class='rodape-menu'><b>Planejamento Energético</b><br>Otimização com Prolog (CLP(FD))</div>")
    return nome


def main() -> None:
    html(estilo.CSS)
    nome = sidebar()
    chave = f"req:{nome}"
    if chave not in st.session_state:
        st.session_state[chave] = cenario.carregar(nome)
    req = st.session_state[chave]

    html(estilo.cabecalho(nome.replace("_", " "), len(cenario.programaveis(req)), req.get("limite_potencia_w")))
    if aviso := st.session_state.pop("aviso", None):
        st.toast(aviso, icon=":material/check_circle:")
    paginas = [
        st.Page(lambda: planejamento.pagina(nome, req), title="Planejamento", icon=":material/event_note:", default=True),
        st.Page(lambda: equipamentos.pagina(nome, req), title="Equipamentos", icon=":material/devices:", url_path="equipamentos"),
        st.Page(lambda: configuracoes.pagina(nome, req), title="Configurações", icon=":material/tune:", url_path="configuracoes"),
    ]
    st.navigation(paginas).run()


main()
