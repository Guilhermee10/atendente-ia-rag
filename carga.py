"""Teste de carga do atendente, com uma IA FALSA (não gasta cota).

Simula vários clientes ao mesmo tempo e mede: tempos (p50/p95), quantos
levaram 429, quantos usaram o cache e se o log ficou correto.

Rode:  python carga.py
"""
import json
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import observabilidade as obs

obs.ARQUIVO_LOG = Path("logs") / "carga.jsonl"   # não mistura com o log de verdade

PERGUNTAS_REAIS = [
    "aceita pix?", "vocês abrem domingo?", "qual o horário?", "quero 2 camisetas",
    "tem whey de morango?", "quanto fica 1 whey?", "entregam no centro?",
    "posso trocar um produto?", "tem creatina?", "aceita cartão?",
    "quanto custa a camiseta?", "qual o prazo de entrega?",
]

# ---------- a IA falsa (o "dublê" do Gemini)
CAPACIDADE = 4                       # o provedor atende 4 pedidos ao mesmo tempo
ESPERA_MAXIMA = 2.0                  # quem espera mais que isso na fila leva 429
_vagas = threading.Semaphore(CAPACIDADE)


def ia_falsa(pergunta, cliente):
    if not _vagas.acquire(timeout=ESPERA_MAXIMA):
        obs.registrar_chamada_llm("carga", cliente, status=429)
        raise RuntimeError("429")
    try:
        time.sleep(random.uniform(0.3, 1.2))       # o tempo de "pensar" da IA
    finally:
        _vagas.release()
    # o "modelo" registrado é o próprio cliente: assim dá para conferir
    # depois se cada chamada foi parar no registro do cliente certo
    obs.registrar_chamada_llm("carga", cliente)
    return f"resposta para {pergunta!r}"


# ---------- um atendimento simplificado (cache exato + IA), com observabilidade
_cache = {}
_trava_cache = threading.Lock()


def atender(cliente, pergunta, atraso):
    time.sleep(atraso)                              # o momento em que o cliente "chega"
    obs.iniciar(pergunta)
    obs.anotar(cliente=cliente)
    inicio = time.perf_counter()
    status = "ok"
    try:
        with _trava_cache:
            resposta = _cache.get(pergunta)
        if resposta is not None:
            obs.anotar(cache="exato")
        else:
            obs.anotar(cache="miss")
            resposta = ia_falsa(pergunta, cliente)
            with _trava_cache:
                _cache[pergunta] = resposta
    except RuntimeError:
        status = "429"
        obs.anotar(erro=429)
    finally:
        obs.finalizar()
    return {"cliente": cliente, "status": status, "segundos": time.perf_counter() - inicio}


def percentil(valores, p):
    ordenados = sorted(valores)
    return ordenados[round(p / 100 * (len(ordenados) - 1))]


def conferir_log(clientes):
    """O log tem uma linha por cliente, e cada linha só tem chamadas do próprio cliente?"""
    linhas = [json.loads(l) for l in obs.ARQUIVO_LOG.read_text(encoding="utf-8").splitlines() if l.strip()]
    trocados = 0
    for linha in linhas:
        donos = {c["gen_ai.request.model"] for c in linha["chamadas_llm"]}
        if donos - {linha.get("cliente")}:
            trocados += 1
    return len(linhas), trocados


def cenario(nome, clientes, perguntas, intervalo):
    _cache.clear()
    obs.ARQUIVO_LOG.unlink(missing_ok=True)

    with ThreadPoolExecutor(max_workers=clientes) as executor:
        tarefas = [
            executor.submit(atender, f"cliente-{i:02d}", random.choice(perguntas), i * intervalo)
            for i in range(clientes)
        ]
        resultados = [t.result() for t in tarefas]

    tempos = [r["segundos"] for r in resultados]
    erros = sum(r["status"] == "429" for r in resultados)
    linhas_log, trocados = conferir_log(clientes)
    acertos_cache = sum(
        1 for l in obs.ARQUIVO_LOG.read_text(encoding="utf-8").splitlines() if '"cache": "exato"' in l
    )

    print(f"\n=== {nome}  ({clientes} clientes)")
    print(f"   tempo:  p50 {percentil(tempos, 50):.2f}s  |  p95 {percentil(tempos, 95):.2f}s")
    print(f"   429:    {erros}/{clientes} ({erros / clientes:.0%})")
    print(f"   cache:  {acertos_cache} acertos registrados no log")
    situacao = "✅" if linhas_log == clientes and trocados == 0 else "❌"
    print(f"   log:    {situacao} {linhas_log}/{clientes} linhas gravadas, {trocados} com chamadas de OUTRO cliente")


if __name__ == "__main__":
    random.seed(42)
    cenario("1. UNIFORME: todos fazem a mesma pergunta", 30, ["aceita pix?"], intervalo=0.1)
    cenario("2. REALISTA: perguntas variadas, chegando aos poucos", 30, PERGUNTAS_REAIS, intervalo=0.1)
    cenario("3. PICO: perguntas variadas, todos ao mesmo tempo", 30, PERGUNTAS_REAIS, intervalo=0.0)
    print()
