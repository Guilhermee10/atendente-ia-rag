from modelos import Pedido          # 1. importar o modelo (no topo)
import json
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from montador import montar_prompt

MODELO = "gemini-3.5-flash-lite"

load_dotenv()
client = genai.Client()


def extrair_pedido(mensagem):
    montado = montar_prompt("extrair_pedido", {"mensagem": mensagem})

    resposta = client.models.generate_content(
        model=MODELO,
        contents=montado["prompt"],
        config=types.GenerateContentConfig(
            temperature=montado["temperatura"],
            response_mime_type="application/json",
            response_schema=Pedido,          # 2. entregar o "contrato" ao Gemini
        ),
    )
    return Pedido.model_validate_json(resposta.text)   # 3. validar em vez de json.loads


if __name__ == "__main__":
    from pydantic import ValidationError
    
    mensagem = "quero 2 pizzas e 1 coxinha"
    try:
        pedido = extrair_pedido(mensagem)
    except errors.ServerError:
        print("O Gemini está sobrecarregado. Tente de novo em alguns minutos.")
    except ValidationError as e:
        print("Dados do pedido inválidos:", e.errors())
    else:
        if not pedido.itens:
            print("Não identifiquei nenhum pedido nessa mensagem.")
        else:
            for item in pedido.itens:
                print(f"{item.quantidade}x {item.produto}")
            if pedido.observacao:
                print("Observação:", pedido.observacao)
            if pedido.itens_fora_do_cardapio:
                fora = ", ".join(pedido.itens_fora_do_cardapio)
                print(f"⚠️ Não temos: {fora}. Quer trocar por outro item?")