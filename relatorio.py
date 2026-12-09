"""Lê logs/atendimentos.jsonl e mostra as métricas do atendente."""
import json
from collections import Counter

from observabilidade import ARQUIVO_LOG


def percentil(valores, p):
    ordenados = sorted(valores)
    posicao = round(p / 100 * (len(ordenados) - 1))
    return ordenados[posicao]


def resumo_latencia(atendimentos):
    tempos = [a["latencia_ms"] for a in atendimentos]
    return f"p50 {percentil(tempos, 50) / 1000:.2f}s  |  p95 {percentil(tempos, 95) / 1000:.2f}s"


if __name__ == "__main__":
    if not ARQUIVO_LOG.exists():
        raise SystemExit("Nenhum log ainda. Converse com o roteador.py primeiro.")

    linhas = ARQUIVO_LOG.read_text(encoding="utf-8").splitlines()
    atendimentos = [json.loads(linha) for linha in linhas if linha.strip()]
    chamadas = [c for a in atendimentos for c in a["chamadas_llm"]]

    print(f"\n📊 {len(atendimentos)} atendimentos  |  {resumo_latencia(atendimentos)}")

    print("\n🧭 Por rota")
    for rota, quantidade in Counter(a["rota"] for a in atendimentos).most_common():
        da_rota = [a for a in atendimentos if a["rota"] == rota]
        print(f"   {str(rota):<18} {quantidade:>3}   {resumo_latencia(da_rota)}")

    com_cache = [a for a in atendimentos if a["cache"] is not None]
    if com_cache:
        tipos = Counter(a["cache"] for a in com_cache)
        acertos = tipos["exato"] + tipos["semantico"]
        print(f"\n⚡ Cache (rota FAQ): {acertos}/{len(com_cache)} acertos ({acertos / len(com_cache):.0%})")
        for tipo, quantidade in tipos.most_common():
            da_rota = [a for a in com_cache if a["cache"] == tipo]
            print(f"   {tipo:<10} {quantidade:>3}   {resumo_latencia(da_rota)}")

    print(f"\n🤖 Chamadas ao modelo: {len(chamadas)}")
    for status, quantidade in Counter(str(c["status"]) for c in chamadas).most_common():
        print(f"   status {status:<4} {quantidade:>3}")
    ok = [c for c in chamadas if c["status"] == "ok"]
    for modelo, quantidade in Counter(c["gen_ai.request.model"] for c in ok).most_common():
        print(f"   {modelo:<24} {quantidade:>3} respostas")

    entrada = sum(c["gen_ai.usage.input_tokens"] or 0 for c in ok)
    saida = sum(c["gen_ai.usage.output_tokens"] or 0 for c in ok)
    print(f"\n🔤 Tokens: {entrada} de entrada  |  {saida} de saída")

    ferramentas = Counter(f for a in atendimentos for f in a["ferramentas"])
    if ferramentas:
        print("\n🔧 Ferramentas mais usadas")
        for nome, quantidade in ferramentas.most_common():
            print(f"   {nome:<20} {quantidade:>3}")

    falhas = [a for a in atendimentos if a["erro"] is not None]
    print(f"\n❌ Atendimentos que falharam: {len(falhas)}")
    for a in falhas:
        print(f"   [{a['momento']}] erro {a['erro']}  {a['pergunta'][:50]!r}")

    lentos = sorted(atendimentos, key=lambda a: a["latencia_ms"], reverse=True)[:3]
    print("\n🐢 Os 3 mais lentos")
    for a in lentos:
        print(f"   {a['latencia_ms'] / 1000:>6.2f}s  {str(a['rota']):<16} {a['pergunta'][:50]!r}")

    # Linha do tempo do mais lento: onde o tempo foi gasto?
    # (só os registros que já têm os tempos de cada passo)
    com_tempo = [a for a in atendimentos if a.get("marcos")]
    mais_lento = max(com_tempo, key=lambda a: a["latencia_ms"]) if com_tempo else lentos[0]
    eventos = [
        (c["t_ms"], f"{c['etapa']:<9} {c['gen_ai.request.model']}  ({c['status']})")
        for c in mais_lento["chamadas_llm"] if "t_ms" in c
    ] + [(m["t_ms"], f"★ {m['evento']}") for m in mais_lento.get("marcos", [])]
    if eventos:
        print(f"\n⏱️  Linha do tempo de {mais_lento['pergunta'][:40]!r}")
        anterior = 0
        for t_ms, descricao in sorted(eventos):
            print(f"   {t_ms / 1000:>7.2f}s  (+{(t_ms - anterior) / 1000:>6.2f}s)  {descricao}")
            anterior = t_ms
        print(f"   {mais_lento['latencia_ms'] / 1000:>7.2f}s  (+{(mais_lento['latencia_ms'] - anterior) / 1000:>6.2f}s)  fim")
    print()
