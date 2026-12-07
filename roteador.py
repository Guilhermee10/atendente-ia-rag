from typing import Literal

from google.genai import errors, types
from pydantic import BaseModel

from agente import VETORES_FAQ, client, rodar_agente
from rag import WHATSAPP, responder

MODELOS_ROTEADOR = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]

PROMPT_ROTEADOR = """
Classifique a mensagem do cliente de uma loja de roupas e suplementos.

- duvida_loja: dúvidas gerais (pagamento, horário, entrega, trocas, sabores),
  sem pedir preço, estoque ou cálculo.
- pedido_ou_preco: preço, estoque, quantidade, total de uma compra, ou um pedido.
  Também mensagens curtas que continuam um pedido ("e se for 3?", "adiciona mais um").
- fora_do_assunto: nada a ver com a loja.

Exemplos:
"vocês trocam produto?" → duvida_loja
"quanto custa a camiseta?" → pedido_ou_preco
"quero 2 whey" → pedido_ou_preco
"qual a capital da França?" → fora_do_assunto
"""


class Rota(BaseModel):
    motivo: str
    categoria: Literal["duvida_loja", "pedido_ou_preco", "fora_do_assunto"]


def classificar(pergunta):
    for modelo in MODELOS_ROTEADOR:
        try:
            resposta = client.models.generate_content(
                model=modelo,
                contents=pergunta,
                config=types.GenerateContentConfig(
                    system_instruction=PROMPT_ROTEADOR,
                    temperature=0.0,
                    response_mime_type="application/json",
                    response_schema=Rota,
                ),
            )
        except errors.APIError as erro:
            if erro.code not in (429, 503):
                raise
            continue
        return Rota.model_validate_json(resposta.text)

    # Nenhum modelo do roteador disponível: na dúvida, manda para a rota mais capaz
    return Rota(motivo="roteador indisponível", categoria="pedido_ou_preco")


def registrar(historico, pergunta, resposta):
    """Guarda no histórico a conversa que NÃO passou pelo agente, para ele lembrar depois."""
    historico.append(types.Content(role="user", parts=[types.Part.from_text(text=pergunta)]))
    historico.append(types.Content(role="model", parts=[types.Part.from_text(text=resposta)]))


def atender(pergunta, historico):
    rota = classificar(pergunta)
    print(f"🧭 rota: {rota.categoria}  ({rota.motivo})")

    if rota.categoria == "fora_do_assunto":
        resposta = f"Só consigo ajudar com dúvidas da Loja Fit. Fale com a gente no WhatsApp: {WHATSAPP}"
        registrar(historico, pergunta, resposta)
        return resposta
    if rota.categoria == "duvida_loja":
        resposta, _ = responder(pergunta, VETORES_FAQ)
        registrar(historico, pergunta, resposta)
        return resposta
    # o agente já registra a pergunta e as respostas dele no histórico
    return rodar_agente(pergunta, historico)


if __name__ == "__main__":
    historico = []
    while True:
        pergunta = input("\nVocê: ").strip()
        if not pergunta:
            continue
        if pergunta.lower() == "sair":
            break
        try:
            print(f"\nAtendente: {atender(pergunta, historico)}")
        except errors.APIError as erro:
            if erro.code not in (429, 503):
                raise
            print("\nAtendente: Estamos com instabilidade. Tente de novo em instantes.")