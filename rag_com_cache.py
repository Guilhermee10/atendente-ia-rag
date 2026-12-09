import time

from google.genai import errors

from busca_faq import FAQ, gerar_embeddings
import observabilidade as obs
from cache_semantico import CacheSemantico
from rag import responder


def responder_com_cache(pergunta, vetores_faq, cache, pular_exato=False):
    item = None if pular_exato else cache.buscar_exato(pergunta)
    if item is not None:
        print(f"   ⚡ cache EXATO  igual a: {item['pergunta']!r}")
        obs.anotar(cache="exato")
        return item["resposta"]
    vetor = gerar_embeddings([pergunta], "RETRIEVAL_QUERY")[0]
    item, nota = cache.buscar(vetor)

    if item is not None:
        print(f"   ⚡ cache HIT  ({nota:.3f})  parecida com: {item['pergunta']!r}")
        obs.anotar(cache="semantico", nota_cache=round(nota, 3))
        return item["resposta"]

    print(f"   🐢 cache MISS (mais parecida: {nota:.3f})  chamando o Gemini...")
    obs.anotar(cache="miss", nota_cache=round(nota, 3))
    resposta, trechos = responder(pergunta, vetores_faq)
    if trechos:   # só guarda respostas que vieram do FAQ
        cache.guardar(pergunta, vetor, resposta)
    return resposta


if __name__ == "__main__":
    vetores_faq = gerar_embeddings(FAQ, "RETRIEVAL_DOCUMENT")
    cache = CacheSemantico()
    print(f"FAQ carregado. Cache com {len(cache.itens)} respostas guardadas.")
    print("Comandos: 'sair', 'limpar' (apaga o cache)\n")

    while True:
        pergunta = input("Você: ").strip()
        if not pergunta:
            continue
        if pergunta.lower() == "sair":
            break
        if pergunta.lower() == "limpar":
            cache.limpar()
            print("Cache apagado.\n")
            continue

        inicio = time.perf_counter()
        try:
            resposta = responder_com_cache(pergunta, vetores_faq, cache)
        except errors.APIError as erro:
            if erro.code not in (429, 503):
                raise
            print("Atendente: Estamos com instabilidade. Tente de novo em instantes.\n")
            continue
        segundos = time.perf_counter() - inicio

        print(f"Atendente: {resposta}")
        print(f"   ⏱️  {segundos:.2f}s  |  taxa de acerto: {cache.taxa_acerto:.0%}\n")