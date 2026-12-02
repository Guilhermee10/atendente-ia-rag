import math

from google import genai
from google.genai import types

MODELO_EMBEDDING = "gemini-embedding-2"

client = genai.Client()


def gerar_embedding(texto, tipo):
    resultado = client.models.embed_content(
        model=MODELO_EMBEDDING,
        contents=texto,
        config=types.EmbedContentConfig(task_type=tipo),
    )
    return resultado.embeddings[0].values


def similaridade_cosseno(a, b):
    produto = sum(x * y for x, y in zip(a, b))
    tamanho_a = math.sqrt(sum(x * x for x in a))
    tamanho_b = math.sqrt(sum(x * x for x in b))
    return produto / (tamanho_a * tamanho_b)