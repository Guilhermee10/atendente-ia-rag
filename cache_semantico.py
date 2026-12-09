import json
from pathlib import Path

from similaridade import similaridade_cosseno
import string
import unicodedata


def normalizar(texto):
    """'Vocês aceitam PIX?' -> 'voces aceitam pix'"""
    texto = unicodedata.normalize("NFD", texto.lower().strip())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")   # tira os acentos
    texto = "".join(c for c in texto if c not in string.punctuation)        # tira a pontuação
    return " ".join(texto.split())                                          # espaços repetidos

class CacheSemantico:
    def __init__(self, arquivo="cache_respostas.json", limiar=0.95):
        self.arquivo = Path(arquivo)
        self.limiar = limiar
        self.acertos = 0
        self.consultas = 0
        if self.arquivo.exists():
            self.itens = json.loads(self.arquivo.read_text(encoding="utf-8"))
        else:
            self.itens = []

    def buscar(self, vetor):
        melhor_nota, melhor_item = 0.0, None
        for item in self.itens:
            nota = similaridade_cosseno(vetor, item["vetor"])
            if nota > melhor_nota:
                melhor_nota, melhor_item = nota, item

        if melhor_item is not None and melhor_nota >= self.limiar:
            self.acertos += 1
            return melhor_item, melhor_nota
        return None, melhor_nota

    def guardar(self, pergunta, vetor, resposta):
        self.itens.append({"pergunta": pergunta, "vetor": vetor, "resposta": resposta})
        self.arquivo.write_text(json.dumps(self.itens, ensure_ascii=False), encoding="utf-8")

    def limpar(self):
        self.itens = []
        self.arquivo.write_text("[]", encoding="utf-8")

    def buscar_exato(self, pergunta):
        self.consultas += 1          # ← conta aqui, uma vez por pergunta
        chave = normalizar(pergunta)
        for item in self.itens:
            if normalizar(item["pergunta"]) == chave:
                self.acertos += 1
                return item
        return None

    @property
    def taxa_acerto(self):
        return self.acertos / self.consultas if self.consultas else 0.0