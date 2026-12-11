"""Pequenos utilitários de tela compartilhados pelas páginas."""
from __future__ import annotations

import streamlit as st

import cenario


def html(texto: str) -> None:
    st.markdown(texto, unsafe_allow_html=True)


def avisar(msg: str) -> None:
    """Mensagem (toast) mostrada na próxima renderização."""
    st.session_state["aviso"] = msg


def gravar(nome: str, req: dict, aviso: str) -> None:
    """Grava o cenário editado em dados/, avisa e redesenha a tela (fecha o diálogo aberto)."""
    cenario.salvar(nome, req)
    avisar(aviso)
    st.rerun()
