"""Ponte Python -> Prolog.

Manda o cenário (JSON) para `swipl prolog/main.pl` e devolve o JSON da resposta.

Para depurar sem Python:  swipl -q -s prolog/main.pl -g main -t halt < cenarios/demo.json
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
MAIN_PL = RAIZ / "prolog" / "main.pl"


class ErroMotor(RuntimeError):
    """Falha de infraestrutura (swipl ausente, saída inválida)."""


def localizar_swipl() -> str:
    """Variável SWIPL -> PATH -> pasta padrão do Windows."""
    achado = os.environ.get("SWIPL") or shutil.which("swipl")
    if not achado and os.name == "nt":
        padrao = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "swipl" / "bin" / "swipl.exe"
        achado = str(padrao) if padrao.is_file() else None
    if not achado:
        raise ErroMotor("SWI-Prolog (swipl) não encontrado. Instale-o em https://www.swi-prolog.org/Download.html "
                        "e coloque-o no PATH, ou defina a variável de ambiente SWIPL com o caminho do executável.")
    return achado


def executar(cenario: dict, timeout: int = 60) -> dict:
    """Roda o motor Prolog. Devolve {status: ok | infactivel | erro, ...}."""
    cmd = [localizar_swipl(), "-q", "-s", str(MAIN_PL), "-g", "main", "-t", "halt"]
    try:
        p = subprocess.run(cmd, input=json.dumps(cenario), capture_output=True, text=True,
                           encoding="utf-8", timeout=timeout)
    except subprocess.TimeoutExpired:
        raise ErroMotor(f"O motor Prolog passou de {timeout} s sem responder.") from None
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        raise ErroMotor(f"Resposta inválida do Prolog.\n{p.stdout[:500]}\n{p.stderr[:500]}") from None
