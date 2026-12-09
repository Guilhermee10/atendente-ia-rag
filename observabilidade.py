"""Registra cada atendimento numa linha de JSON (logs/atendimentos.jsonl).

Uso:  iniciar(pergunta) -> anotar(...) / registrar_*(...) -> finalizar()
Se nenhum atendimento foi iniciado, as funções não fazem nada. Assim, os
scripts que não usam observabilidade continuam funcionando normalmente.
"""
import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from privacidade import mascarar

ARQUIVO_LOG = Path("logs") / "atendimentos.jsonl"

# O atendimento em andamento. Funciona porque o terminal atende uma pessoa
# por vez. Num servidor com vários clientes ao mesmo tempo (Django), cada
# requisição precisaria do seu próprio registro (ex: contextvars ou OpenTelemetry).
_atual = None
_inicio = 0.0


def iniciar(pergunta):
    global _atual, _inicio
    _inicio = time.perf_counter()
    _atual = {
        "id": uuid.uuid4().hex[:8],
        "momento": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "pergunta": mascarar(pergunta),   # nunca grava dados pessoais no log
        "rota": None,
        "cache": None,
        "chamadas_llm": [],
        "ferramentas": [],
        "marcos": [],
        "erro": None,
    }


def _agora_ms():
    """Milissegundos desde o início do atendimento."""
    return round((time.perf_counter() - _inicio) * 1000)


def anotar(**campos):
    if _atual is not None:
        _atual.update(campos)


def registrar_chamada_llm(etapa, modelo, uso=None, status="ok"):
    """Uma tentativa de chamada ao modelo. Os nomes seguem a convenção GenAI do OpenTelemetry."""
    if _atual is None:
        return
    _atual["chamadas_llm"].append({
        "etapa": etapa,
        "gen_ai.request.model": modelo,
        "gen_ai.usage.input_tokens": getattr(uso, "prompt_token_count", None),
        "gen_ai.usage.output_tokens": getattr(uso, "candidates_token_count", None),
        "status": status,
        "t_ms": _agora_ms(),
    })


def marcar(evento):
    """Anota o momento em que algo aconteceu, para montar a linha do tempo."""
    if _atual is not None:
        _atual["marcos"].append({"evento": evento, "t_ms": _agora_ms()})


def registrar_ferramenta(nome):
    if _atual is not None:
        _atual["ferramentas"].append(nome)


def finalizar():
    global _atual
    if _atual is None:
        return
    _atual["latencia_ms"] = _agora_ms()
    ARQUIVO_LOG.parent.mkdir(exist_ok=True)
    with ARQUIVO_LOG.open("a", encoding="utf-8") as arquivo:
        arquivo.write(json.dumps(_atual, ensure_ascii=False) + "\n")
    _atual = None
