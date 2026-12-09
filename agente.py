from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

import observabilidade as obs
from busca_faq import FAQ, buscar, gerar_embeddings
from atendente_tools import calcular_total, consultar_produto, listar_produtos

MODELOS = [
    "gemini-3.5-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.7-flash",
    "gemini-3.1-flash-lite",
]
MAX_TURNOS = 6

load_dotenv()
client = genai.Client()
VETORES_FAQ = gerar_embeddings(FAQ, "RETRIEVAL_DOCUMENT")

def buscar_faq(pergunta: str) -> dict:
    """Busca informações gerais da loja: sabores dos produtos, formas de pagamento,
    horário de funcionamento, entrega e trocas.

    Use para qualquer dúvida que NÃO seja preço ou estoque.
    Não use para preço ou estoque: para isso existe consultar_produto.

    Args:
        pergunta: a dúvida do cliente, escrita como uma pergunta curta.
    """
    print(f"   🔧 [chamou buscar_faq(pergunta={pergunta!r})]")
    trechos = buscar(pergunta, VETORES_FAQ)
    if not trechos:
        return {
            "encontrado": False,
            "mensagem": "Nada sobre isso no FAQ. Diga ao cliente que não tem essa informação.",
        }
    return {"encontrado": True, "trechos": [texto for _, texto in trechos]}

# Ingrediente 2: o registro de ferramentas (nome → função)
FERRAMENTAS = {f.__name__: f for f in [listar_produtos, consultar_produto, calcular_total, buscar_faq]}

SYSTEM_PROMPT = """
Você é o atendente virtual da Loja Fit, uma loja de roupas e suplementos.
TOM: cordial e profissional. Máximo de 100 palavras por resposta.

REGRAS:
- Para preço ou estoque, SEMPRE use as ferramentas. NUNCA invente valores.
- Para calcular totais, SEMPRE use calcular_total.
- Ao informar um total, copie EXATAMENTE o campo total_formatado da ferramenta.
- Se o estoque for 0, diga logo no início que o produto está esgotado.
- Para sabores, pagamento, horário, entrega ou trocas, SEMPRE use buscar_faq.
- Se a informação não aparecer em nenhuma ferramenta, diga que não sabe. NUNCA invente.
"""

CONFIG = types.GenerateContentConfig(
    system_instruction=SYSTEM_PROMPT,
    temperature=0.3,
    tools=list(FERRAMENTAS.values()),
    automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
)


# Ingrediente 5: o formatador de observações (erro vira texto, nunca crash)
def executar_ferramenta(nome, argumentos):
    obs.registrar_ferramenta(nome)
    funcao = FERRAMENTAS.get(nome)
    if funcao is None:
        return {"erro": True, "mensagem": f"Ferramenta '{nome}' não existe. Disponíveis: {list(FERRAMENTAS)}"}
    try:
        return funcao(**argumentos)
    except TypeError as erro:
        return {"erro": True, "mensagem": f"Argumentos inválidos para {nome}: {erro}"}


def chamar_modelo(historico):
    for modelo in MODELOS:
        try:
            resposta = client.models.generate_content(
                model=modelo, contents=historico, config=CONFIG
            )
        except errors.APIError as erro:
            obs.registrar_chamada_llm("agente", modelo, status=erro.code)
            if erro.code not in (429, 503):
                raise
            print(f"   ⚠️  {modelo} indisponível ({erro.code}), tentando o próximo...")
            continue
        obs.registrar_chamada_llm("agente", modelo, resposta.usage_metadata)
        print(f"   🤖 {modelo}")
        return resposta
    raise errors.ServerError(503, {"error": {"message": "Nenhum modelo disponível."}})


def rodar_agente(pergunta, historico, trajetoria=None):
    # Ingrediente 1: o histórico que cresce
    historico.append(types.Content(role="user", parts=[types.Part.from_text(text=pergunta)]))

    # Ingrediente 4: o limite de voltas
    for turno in range(1, MAX_TURNOS + 1):
        print(f"\n--- turno {turno} ---")
        resposta = chamar_modelo(historico)
        historico.append(resposta.candidates[0].content)

        # Ingrediente 3: a condição de parada
        chamadas = resposta.function_calls
        if not chamadas:
            print("✅ o modelo respondeu sem pedir ferramenta: fim do loop")
            return resposta.text

        resultados = []
        for chamada in chamadas:
            argumentos = dict(chamada.args or {})
            resultado = executar_ferramenta(chamada.name, argumentos)
            print(f"   👁️  observação: {resultado}")
            if trajetoria is not None:
                trajetoria.append(
                    {"ferramenta": chamada.name, "argumentos": argumentos, "resultado": resultado}
                )
            resultados.append(
                types.Part.from_function_response(
                    name=chamada.name, response={"resultado": resultado}
                )
            )
        historico.append(types.Content(role="user", parts=resultados))

    return "Desculpe, não consegui concluir o atendimento. Fale com a gente no WhatsApp."


if __name__ == "__main__":
    historico = []
    print("\nAtendente: Olá! Sou o atendente virtual da Loja Fit. Como posso ajudar você hoje?")
    while True:
        pergunta = input("\nVocê: ").strip()
        if not pergunta:
            continue
        if pergunta.lower() == "sair":
            break
        try:
            print(f"\nAtendente: {rodar_agente(pergunta, historico)}")
        except errors.APIError as erro:
            if erro.code not in (429, 503):
                raise
            print("\nAtendente: Estamos com instabilidade. Tente de novo em instantes.")


