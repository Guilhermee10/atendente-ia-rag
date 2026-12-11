"""Registra cada atendimento numa linha de JSON (logs/atendimentos.jsonl).

Uso:  iniciar(pergunta) -> anotar(...) / registrar_*(...) -> finalizar()
Se nenhum atendimento foi iniciado, as funções não fazem nada. Assim, os
scripts que não usam observabilidade continuam funcionando normalmente.
"""
import json
import threading
import time
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone
from pathlib import Path

from privacidade import mascarar

ARQUIVO_LOG = Path("logs") / "atendimentos.jsonl"

# O atendimento em andamento. Uma ContextVar guarda um valor SEPARADO para
# cada thread (cada cliente atendido ao mesmo tempo): um não enxerga o do outro.
_atual = ContextVar("atendimento_atual", default=None)
_trava_arquivo = threading.Lock()   # duas threads não podem escrever no arquivo ao mesmo tempo


def iniciar(pergunta):
    _atual.set({
        "_inicio": time.perf_counter(),
        "id": uuid.uuid4().hex[:8],
        "momento": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "pergunta": mascarar(pergunta),   # nunca grava dados pessoais no log
        "rota": None,
        "cache": None,
        "chamadas_llm": [],
        "ferramentas": [],
        "marcos": [],
        "erro": None,
    })


def _agora_ms():
    """Milissegundos desde o início do atendimento."""
    return round((time.perf_counter() - _atual.get()["_inicio"]) * 1000)


def anotar(**campos):
    atual = _atual.get()
    if atual is not None:
        atual.update(campos)


def registrar_chamada_llm(etapa, modelo, uso=None, status="ok"):
    """Uma tentativa de chamada ao modelo. Os nomes seguem a convenção GenAI do OpenTelemetry."""
    atual = _atual.get()
    if atual is None:
        return
    atual["chamadas_llm"].append({
        "etapa": etapa,
        "gen_ai.request.model": modelo,
        "gen_ai.usage.input_tokens": getattr(uso, "prompt_token_count", None),
        "gen_ai.usage.output_tokens": getattr(uso, "candidates_token_count", None),
        "status": status,
        "t_ms": _agora_ms(),
    })


def marcar(evento):
    """Anota o momento em que algo aconteceu, para montar a linha do tempo."""
    atual = _atual.get()
    if atual is not None:
        atual["marcos"].append({"evento": evento, "t_ms": _agora_ms()})


def registrar_ferramenta(nome):
    atual = _atual.get()
    if atual is not None:
        atual["ferramentas"].append(nome)


def finalizar():
    atual = _atual.get()
    if atual is None:
        return
    atual["latencia_ms"] = _agora_ms()
    del atual["_inicio"]                 # não precisa ir para o log
    linha = json.dumps(atual, ensure_ascii=False) + "\n"
    with _trava_arquivo:
        ARQUIVO_LOG.parent.mkdir(exist_ok=True)
        with ARQUIVO_LOG.open("a", encoding="utf-8") as arquivo:
            arquivo.write(linha)
    _atual.set(None)
