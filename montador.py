PADROES = {
    "few_shot": {
        "template": (
            "Classifique o sentimento da avaliação como positivo, negativo ou misto.\n\n"
            'Avaliação: "Coxinha deliciosa, chegou quentinha"\n'
            "Sentimento: positivo\n\n"
            'Avaliação: "Demorou 1 hora e veio fria"\n'
            "Sentimento: negativo\n\n"
            'Avaliação: "Massa ótima, mas pouco recheio"\n'
            "Sentimento: misto\n\n"
            'Avaliação: "{avaliacao}"\n'
            "Sentimento:"
        ),
        "variaveis": ["avaliacao"],
        "temperatura": 0.0,
    },

    "extrair_pedido": {
     "template": (
        "Extraia os itens do pedido da mensagem do cliente.\n"
        "Responda APENAS com JSON, sem texto antes ou depois, neste formato:\n"
        '{{"itens": [{{"produto": "coxinha", "quantidade": 2}}], "observacao": "sem cebola"}}\n'
        'Se não houver observação, use "observacao": null.\n\n'
        'Mensagem: "{mensagem}"\n'
        "JSON:"
    ),
    "variaveis": ["mensagem"],
    "temperatura": 0.0,
},
}


def montar_prompt(nome_padrao, variaveis):
    padrao = PADROES.get(nome_padrao)
    if padrao is None:
        raise ValueError(f"Padrão desconhecido: {nome_padrao}. Disponíveis: {list(PADROES)}")

    faltando = [v for v in padrao["variaveis"] if v not in variaveis]
    if faltando:
        raise ValueError(f"Faltam variáveis para {nome_padrao}: {faltando}")

    return {
        "prompt": padrao["template"].format(**variaveis),
        "temperatura": padrao["temperatura"],
    }

if __name__ == "__main__":
    resultado = montar_prompt(
        "extrair_pedido",
        {"mensagem": "Quero 2 coxinhas e 1 pastel, a coxinha sem catupiry"},
    )
    print(resultado["prompt"])

    try:
        montar_prompt("extrair_pedido", {})
    except ValueError as erro:
        print("Teste 1 OK:", erro)

    try:
        montar_prompt("traduzir", {"texto": "oi"})
    except ValueError as erro:
        print("Teste 2 OK:", erro)