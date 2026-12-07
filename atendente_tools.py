from dotenv import load_dotenv
from google import genai
from google.genai import types

MODELO = "gemini-3.5-flash"   # troque pelo que funcionou na aula passada

load_dotenv()
client = genai.Client()

# Simula o banco de dados da loja (no Django, seria Produto.objects...)
CATALOGO = {
    "camiseta dry fit": {"preco": 59.90, "estoque": 15},
    "whey protein 900g": {"preco": 129.90, "estoque": 8},
    "creatina 300g": {"preco": 89.90, "estoque": 0},
}


def listar_produtos() -> list[str]:
    """Lista os nomes de todos os produtos vendidos pela loja."""
    print("   🔧 [chamou listar_produtos()]")
    return list(CATALOGO)



def consultar_produto(nome: str) -> dict:
    """Busca o preço (em reais) e a quantidade em estoque de um produto da loja.

    Args:
        nome: nome do produto exatamente como aparece em listar_produtos().
    """
    print(f"   🔧 [chamou consultar_produto(nome={nome!r})]")
    produto = CATALOGO.get(nome.lower().strip())
    if produto is None:
        return {
            "erro": True,
            "mensagem": f"Produto '{nome}' não encontrado. Use listar_produtos() para ver os nomes.",
        }
    return produto

def formatar_reais(valor):
    """1234.5 -> 'R$ 1.234,50' (padrão brasileiro)."""
    texto = f"{valor:,.2f}"                     # '1,234.50' (padrão americano)
    texto = texto.replace(",", "_").replace(".", ",").replace("_", ".")
    return f"R$ {texto}"


def calcular_total(produtos: list[str], quantidades: list[int]) -> dict:
    """Calcula o valor total, em reais, de uma compra com um ou mais produtos.

    Use sempre que o cliente perguntar quanto fica uma compra.

    Args:
        produtos: nomes dos produtos, exatamente como em listar_produtos().
        quantidades: quantidade de cada produto, na mesma ordem da lista produtos.
    """
    print(f"   🔧 [chamou calcular_total(produtos={produtos!r}, quantidades={quantidades!r})]")

    if len(produtos) != len(quantidades):
        return {
            "erro": True,
            "mensagem": f"Recebi {len(produtos)} produtos e {len(quantidades)} quantidades. As listas precisam ter o mesmo tamanho.",
        }

    total = 0.0
    for nome, qtd in zip(produtos, quantidades):
        if qtd <= 0:
            return {"erro": True, "mensagem": f"Quantidade inválida para '{nome}': {qtd}."}
        produto = CATALOGO.get(nome.lower().strip())
        if produto is None:
            return {
                "erro": True,
                "mensagem": f"Produto '{nome}' não encontrado. Use listar_produtos() para ver os nomes.",
            }
        if produto["estoque"] < qtd:
            return {
                "erro": True,
                "mensagem": (
                    f"Estoque insuficiente para '{nome}': pedido {qtd}, "
                    f"disponível {produto['estoque']}. Informe o cliente e "
                    "recalcule o total sem esse item, se ele quiser."
                ),
            }
        total += produto["preco"] * qtd
        

    total = round(total, 2)
    return {"erro": False, "total": total, "total_formatado": formatar_reais(total)}


SYSTEM_PROMPT = """
Você é o atendente virtual da Loja Fit, uma loja de roupas e suplementos.
TOM: cordial e profissional. Máximo de 100 palavras por resposta.

REGRAS:
- Para preço ou estoque, SEMPRE use as ferramentas. NUNCA invente valores.
- Se o estoque for 0, diga que o produto está esgotado.
- Se a pergunta não for sobre os produtos, diga que só pode ajudar com dúvidas da loja.
"""
if __name__ == "__main__":
    chat = client.chats.create(
        model=MODELO,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.3,
            tools=[listar_produtos, consultar_produto, calcular_total],
        ),
    )

    print("Atendente da Loja Fit (digite 'sair' para encerrar)\n")
    while True:
        mensagem = input("Você: ")
        if mensagem.lower() == "sair":
            break
        resposta = chat.send_message(mensagem)
        print(f"Atendente: {resposta.text}\n")