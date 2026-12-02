from typing import Literal

from pydantic import BaseModel, Field


class Item(BaseModel):
    produto: Literal["coxinha", "pastel", "suco", "guaraná", "refrigerante"]
    quantidade: int = Field(ge=1)    # ge = greater or equal (maior ou igual)


class Pedido(BaseModel):
    itens: list[Item]
    itens_fora_do_cardapio: list[str]
    observacao: str | None

if __name__ == "__main__":
    from pydantic import ValidationError

    bom = Pedido.model_validate(
        {"itens": [{"produto": "coxinha", "quantidade": "3"}], "itens_fora_do_cardapio": [], "observacao": None}
    )
    print(bom)
    print(bom.itens[0].quantidade + 1)

    testes_ruins = [
        {"produtos": [], "itens_fora_do_cardapio": [], "observacao": None},
        {"itens": [{"produto": "pizza", "quantidade": 1}], "itens_fora_do_cardapio": [], "observacao": None},
        {"itens": [{"produto": "coxinha", "quantidade": -2}], "itens_fora_do_cardapio": [], "observacao": None},
        {"itens": [{"produto": "coxinha", "quantidade": "três"}], "itens_fora_do_cardapio": [], "observacao": None},
    ]
    for dados in testes_ruins:
        try:
            Pedido.model_validate(dados)
        except ValidationError as erro:
            print("Recusado:", erro.errors()[0]["loc"], "→", erro.errors()[0]["msg"])