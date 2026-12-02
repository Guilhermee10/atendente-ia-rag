from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

from similaridade import similaridade_cosseno

MODELO_EMBEDDING = "gemini-embedding-2"   # troque pelo nome que apareceu na lista

load_dotenv()
client = genai.Client()
NOTA_MINIMA = 0.65

FAQ = [
    "Aceitamos pagamento por pix, cartão de crédito e débito.",
    "Se o cartão for recusado, confira o limite ou tente pagar por pix.",
    "A entrega no centro de Alagoinhas leva até 40 minutos.",
    "Funcionamos de segunda a sábado, das 10h às 18h.",
    "Trocas podem ser feitas em até 7 dias com a nota fiscal.",
    "O whey protein tem sabores chocolate e baunilha.",
]


def gerar_embeddings(textos, tipo):
    vetores = []
    for texto in textos:
        resultado = client.models.embed_content(
            model=MODELO_EMBEDDING,
            contents=texto,
            config=types.EmbedContentConfig(task_type=tipo),
        )
        vetores.append(resultado.embeddings[0].values)
    return vetores


def buscar(pergunta, vetores_faq, quantidade=2):
    vetor_pergunta = gerar_embeddings([pergunta], "RETRIEVAL_QUERY")[0]
    pontuados = [
        (similaridade_cosseno(vetor_pergunta, vetor), texto)
        for texto, vetor in zip(FAQ, vetores_faq)
    ]
    pontuados.sort(reverse=True)
    return [par for par in pontuados[:quantidade] if par[0] >= NOTA_MINIMA]


if __name__ == "__main__":
    try:
        vetores_faq = gerar_embeddings(FAQ, "RETRIEVAL_DOCUMENT")
    except errors.ServerError:
        print("O Gemini está sobrecarregado. Tente de novo em alguns minutos.")
        raise SystemExit

    print(f"FAQ carregado: {len(vetores_faq)} textos, {len(vetores_faq[0])} números cada.\n")

    while True:
        pergunta = input("Pergunta (ou 'sair'): ").strip()
        if not pergunta:
            continue
        if pergunta.lower() == "sair":
            break
        resultados = buscar(pergunta, vetores_faq)
        if not resultados:
            print("Não encontrei nada sobre isso no FAQ.")
        else:
            for nota, texto in resultados:
                print(f"  {nota:.3f}  {texto}")
        print()