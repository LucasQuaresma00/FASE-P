"""O cenário na memória: um dict com o MESMO formato do JSON que o Prolog recebe.

Este módulo só mexe em dados: adicionar, editar e remover aparelhos e regras, e guardar em arquivo.

    cenarios/   cenários de exemplo (somente leitura)
    dados/      cópia de trabalho: o que foi editado na tela (apagar = voltar ao original)
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
MODELOS = RAIZ / "cenarios"
DADOS = RAIZ / "dados"

TEMPOS = [f"{m // 60:02d}:{m % 60:02d}" for m in range(0, 1441, 30)]     # 00:00 ... 24:00
DURACOES = list(range(30, 721, 30))                                          # 30 min ... 12 h


def minutos(texto: str) -> int:
    h, m = texto.split(":")
    return int(h) * 60 + int(m)


def duracao_txt(m: int) -> str:
    h, r = divmod(m, 60)
    return f"{h} h {r} min" if h and r else (f"{h} h" if h else f"{r} min")


# ------------------------------------------------------------------ arquivos
def nomes() -> list[str]:
    return sorted(p.stem for p in MODELOS.glob("*.json"))


def carregar(nome: str) -> dict:
    """A cópia editada, se existir; senão o exemplo original."""
    p = DADOS / f"{nome}.json"
    if not p.exists():
        p = MODELOS / f"{nome}.json"
    return json.loads(p.read_text(encoding="utf-8"))


def salvar(nome: str, req: dict) -> None:
    DADOS.mkdir(exist_ok=True)
    (DADOS / f"{nome}.json").write_text(json.dumps(req, ensure_ascii=False, indent=1), encoding="utf-8")


def restaurar(nome: str) -> None:
    (DADOS / f"{nome}.json").unlink(missing_ok=True)


def foi_editado(nome: str) -> bool:
    return (DADOS / f"{nome}.json").exists()


# ------------------------------------------------------------------ aparelhos
def slug(nome: str, existentes: set[str]) -> str:
    base = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    base = re.sub(r"[^a-z0-9]+", "_", base.lower()).strip("_") or "aparelho"
    cand, n = base, 2
    while cand in existentes:
        cand, n = f"{base}_{n}", n + 1
    return cand


def eh_fixo(e: dict) -> bool:
    return e.get("categoria") == "fixo"


def programaveis(req: dict) -> list[dict]:
    return [e for e in req["equipamentos"] if not eh_fixo(e)]


def achar(req: dict, id_: str) -> dict | None:
    return next((e for e in req["equipamentos"] if e["id"] == id_), None)


def regras_do(req: dict, id_: str) -> dict[str, list[str]]:
    """Regras em que o aparelho aparece, do ponto de vista dele."""
    return {
        "depois_de": [a for a, b in req.get("precedencias", []) if b == id_],      # a termina antes de ele começar
        "antes_de": [b for a, b in req.get("precedencias", []) if a == id_],       # ele termina antes de b começar
        "incompativeis": [b if a == id_ else a for a, b in req.get("incompativeis", []) if id_ in (a, b)],
    }


def validar_aparelho(req: dict, c: dict, regras: dict | None = None) -> list[str]:
    """Erros que impedem de salvar. (O Prolog valida de novo ao receber o cenário.)"""
    erros = []
    if not c["nome"].strip():
        erros.append("Informe o nome do aparelho.")
    if not (isinstance(c["potencia_w"], int) and c["potencia_w"] > 0):
        erros.append("A potência deve ser um inteiro positivo (W).")
    if c["categoria"] != "fixo":
        if c["janela_ini_min"] >= c["janela_fim_min"]:
            erros.append("O início permitido deve ser anterior ao fim permitido.")
        if c["habitual_inicio_min"] is not None and c["habitual_inicio_min"] + c["duracao_min"] > 1440:
            erros.append("O horário habitual + a duração passa de 24:00 (o planejamento é de um único dia).")
        if regras:
            listas = [set(regras["depois_de"]), set(regras["antes_de"]), set(regras["incompativeis"])]
            if any(listas[i] & listas[j] for i in range(3) for j in range(i + 1, 3)):
                erros.append("O mesmo aparelho não pode estar em duas das listas de regras.")
    return erros


def salvar_aparelho(req: dict, c: dict, regras: dict | None = None, id_atual: str | None = None) -> str:
    """Adiciona (id_atual=None) ou atualiza um aparelho e refaz as regras dele. Devolve o id."""
    erros = validar_aparelho(req, c, regras)
    if erros:
        raise ValueError(" ".join(erros))
    id_ = id_atual or slug(c["nome"], {e["id"] for e in req["equipamentos"]})
    if c["categoria"] == "fixo":
        novo = {"id": id_, "nome": c["nome"].strip(), "potencia_w": c["potencia_w"], "categoria": "fixo"}
    else:
        novo = {"id": id_, "nome": c["nome"].strip(), "potencia_w": c["potencia_w"],
                "duracao_min": c["duracao_min"], "janela_ini_min": c["janela_ini_min"],
                "janela_fim_min": c["janela_fim_min"]}
        if c["habitual_inicio_min"] is not None:
            novo["habitual_inicio_min"] = c["habitual_inicio_min"]
    lista = req["equipamentos"]
    i = next((k for k, e in enumerate(lista) if e["id"] == id_), None)
    if i is None:
        lista.append(novo)
    else:
        lista[i] = novo
    _tira_regras(req, id_)
    if regras and c["categoria"] != "fixo":
        req.setdefault("precedencias", []).extend([a, id_] for a in regras["depois_de"])
        req["precedencias"].extend([id_, b] for b in regras["antes_de"])
        req.setdefault("incompativeis", []).extend([id_, b] for b in regras["incompativeis"])
    return id_


def remover_aparelho(req: dict, id_: str) -> None:
    req["equipamentos"] = [e for e in req["equipamentos"] if e["id"] != id_]
    _tira_regras(req, id_)


def _tira_regras(req: dict, id_: str) -> None:
    for chave in ("incompativeis", "precedencias"):
        req[chave] = [par for par in req.get(chave, []) if id_ not in par]


# ------------------------------------------------------------------ limite e tarifas
def validar_tarifa(precos: dict, faixas: list[dict], limite: int | None) -> list[str]:
    erros = []
    if limite is not None and limite <= 0:
        erros.append("O limite de potência deve ser positivo.")
    for posto, v in precos.items():
        if v < 0 or abs(v * 100000 - round(v * 100000)) > 1e-6:
            erros.append(f"O preço de {posto} deve ter no máximo 5 casas decimais.")
    for f in faixas:
        if f["posto"] not in ("ponta", "intermediario"):
            erros.append("Cada faixa deve ser de ponta ou intermediário (o resto do dia é fora de ponta).")
        if f["ini_min"] >= f["fim_min"]:
            erros.append(f"Faixa de {f['posto']}: o início deve ser anterior ao fim.")
    ordem = sorted(faixas, key=lambda f: f["ini_min"])
    if any(a["fim_min"] > b["ini_min"] for a, b in zip(ordem, ordem[1:])):
        erros.append("As faixas não podem se sobrepor.")
    return list(dict.fromkeys(erros))


# ------------------------------------------------------------------ postos tarifários (formulário)
def horarios_dos_postos(faixas: list[dict]) -> dict:
    """Faixas do cenário -> {inter_ini, ponta_ini, ponta_fim, inter_fim} em minutos, para o formulário.
    Intermediário = trecho antes da ponta + trecho depois dela; o restante do dia é fora de ponta."""
    ponta = next((f for f in faixas if f["posto"] == "ponta"), None)
    if ponta is None:
        return {}
    ini = next((f["ini_min"] for f in faixas if f["posto"] == "intermediario" and f["fim_min"] == ponta["ini_min"]),
               ponta["ini_min"])
    fim = next((f["fim_min"] for f in faixas if f["posto"] == "intermediario" and f["ini_min"] == ponta["fim_min"]),
               ponta["fim_min"])
    return {"inter_ini": ini, "ponta_ini": ponta["ini_min"], "ponta_fim": ponta["fim_min"], "inter_fim": fim}


def faixas_dos_horarios(inter_ini: int, ponta_ini: int, ponta_fim: int, inter_fim: int) -> list[dict]:
    """Inverso de horarios_dos_postos; trechos de tamanho zero não viram faixa."""
    if not (0 <= inter_ini <= ponta_ini < ponta_fim <= inter_fim <= 1440):
        raise ValueError("use: início do intermediário ≤ início da ponta < fim da ponta ≤ fim do intermediário")
    fx = []
    if inter_ini < ponta_ini:
        fx.append({"posto": "intermediario", "ini_min": inter_ini, "fim_min": ponta_ini})
    fx.append({"posto": "ponta", "ini_min": ponta_ini, "fim_min": ponta_fim})
    if ponta_fim < inter_fim:
        fx.append({"posto": "intermediario", "ini_min": ponta_fim, "fim_min": inter_fim})
    return fx


def _chave(f: dict) -> tuple:
    return f["posto"], f["ini_min"], f["fim_min"]


def faixas_cabem_no_formulario(faixas: list[dict]) -> bool:
    """True se o formulário (uma ponta + intermediário colado antes/depois) consegue representar as faixas."""
    h = horarios_dos_postos(faixas)
    return bool(h) and sorted(map(_chave, faixas)) == sorted(map(_chave, faixas_dos_horarios(**h)))


# ------------------------------------------------------------------ regras entre aparelhos
TIPOS_REGRA = {"incompativeis": "Incompatíveis (não juntos)", "precedencias": "Ordem (A termina antes de B)"}


def listar_regras(req: dict) -> list[tuple[str, str, str]]:
    return [(t, a, b) for t in TIPOS_REGRA for a, b in req.get(t, [])]


def validar_regra(req: dict, tipo: str, a: str, b: str) -> list[str]:
    prog = {e["id"] for e in programaveis(req)}
    if a == b:
        return ["Escolha dois aparelhos diferentes."]
    if a not in prog or b not in prog:
        return ["Regras só valem entre aparelhos programáveis."]
    ja = req.get(tipo, [])
    if [a, b] in ja or (tipo == "incompativeis" and [b, a] in ja):
        return ["Essa regra já existe."]
    if tipo == "precedencias" and [b, a] in ja:
        return ["Já existe a regra inversa (B antes de A): as duas juntas não têm solução."]
    return []


def adicionar_regra(req: dict, tipo: str, a: str, b: str) -> None:
    erros = validar_regra(req, tipo, a, b)
    if erros:
        raise ValueError(" ".join(erros))
    req.setdefault(tipo, []).append([a, b])


def remover_regra(req: dict, tipo: str, a: str, b: str) -> None:
    req[tipo] = [p for p in req.get(tipo, []) if p != [a, b]]
