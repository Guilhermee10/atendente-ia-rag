import math


def produto_escalar(a, b):
    return sum(x * y for x, y in zip(a, b))


def tamanho(v):
    return math.sqrt(sum(x * x for x in v))


def similaridade_cosseno(a, b):
    return produto_escalar(a, b) / (tamanho(a) * tamanho(b))


# [comida, bebida, reclamação]
if __name__ == "__main__":
    vetores = {
     "a coxinha estava deliciosa": [0.9, 0.1, 0.0],
     "o salgado veio muito bom": [0.8, 0.1, 0.1],
     "o suco estava gelado": [0.1, 0.9, 0.0],
     "demorou demais para chegar": [0.1, 0.0, 0.9],
    }

    busca = [0.85, 0.05, 0.05]  # imagine que é o vetor de "gostei do lanche"

    ranking = sorted(
        vetores.items(),
        key=lambda par: similaridade_cosseno(busca, par[1]),
        reverse=True,
    )
    for frase, vetor in ranking:
        print(f"{similaridade_cosseno(busca, vetor):.3f}  {frase}")