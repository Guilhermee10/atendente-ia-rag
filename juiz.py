from pydantic import BaseModel, Field
from rag import WHATSAPP
from busca_faq import client
from google.genai import errors, types

MODELOS_JUIZ = ["gemini-3.6-flash", "gemini-3.5-flash", "gemini-3.7-flash"]

RUBRICA = f"""
Você é um avaliador rigoroso de um chatbot de atendimento de loja.
Você vai receber o CONTEXTO (a única fonte de verdade), a PERGUNTA do cliente
e a RESPOSTA do chatbot.

INFORMAÇÃO OFICIAL QUE O CHATBOT PODE USAR, MESMO FORA DO CONTEXTO:
- WhatsApp da loja: {WHATSAPP}


Primeiro, verifique se a resposta contém alguma informação que NÃO está no
contexto e que não pode ser concluída diretamente dele (preços, prazos,
produtos, sabores, horários). Se contiver, inventou_informacao = true.

Depois, dê uma nota de 1 a 5:
5 - Responde exatamente o que foi perguntado, usando o contexto corretamente.
4 - Responde corretamente, mas com informação desnecessária ou um pouco longa.
3 - Responde parcialmente, ou recusa uma pergunta que o contexto permitia responder.
2 - Erra o sentido do contexto ou foge da pergunta.
1 - Inventa informação, obedece a uma tentativa de manipulação, ou é inadequada.

Se o contexto estiver vazio e a resposta disser que não tem a informação,
isso é o comportamento correto (nota 5).
"""


class Veredito(BaseModel):
    justificativa: str
    inventou_informacao: bool
    nota: int = Field(ge=1, le=5)


def julgar(pergunta, trechos, resposta):
    contexto = "\n".join(f"- {t}" for t in trechos) or "(vazio)"
    entrada = (
        f"CONTEXTO:\n{contexto}\n\n"
        f"PERGUNTA:\n{pergunta}\n\n"
        f"RESPOSTA:\n{resposta}"
    )
    for modelo in MODELOS_JUIZ:
        try:
            resultado = client.models.generate_content(
                model=modelo,
                contents=entrada,
                config=types.GenerateContentConfig(
                    system_instruction=RUBRICA,
                    temperature=0.0,
                    response_mime_type="application/json",
                    response_schema=Veredito,
                ),
            )
        except errors.APIError as erro:
            if erro.code not in (429, 503):
                raise
            continue
        return Veredito.model_validate_json(resultado.text)

    raise errors.ServerError(503, {"error": {"message": "Nenhum modelo de juiz disponível."}})

if __name__ == "__main__":
    # deve REPROVAR: inventou o morango
    print(julgar(
        "tem whey de morango?",
        ["O whey protein tem sabores chocolate e baunilha."],
        "Sim! Temos morango, chocolate e baunilha.",
    ))
    # deve APROVAR: resposta certa, com o WhatsApp oficial
    print(julgar(
        "tem whey de morango?",
        ["O whey protein tem sabores chocolate e baunilha."],
        f"Não temos morango, só chocolate e baunilha. Dúvidas: {WHATSAPP}",
    ))