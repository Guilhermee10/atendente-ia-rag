# Atendente IA para loja — RAG, function calling e avaliação automática

![Testes](https://github.com/Guilhermee10/atendente-ia-rag/actions/workflows/testes.yml/badge.svg)

Projeto de estudo em Python que constrói, passo a passo, um atendente virtual para uma loja
fictícia (a "Loja Fit") usando a API do Google Gemini. O foco não é só fazer a IA responder,
mas fazer ela **responder certo**: sem inventar preços, sem cair em manipulação, e com uma
suíte de testes que prova isso.

Construído enquanto estudava a Fase 11 (LLM Engineering) do curso
[AI Engineering from Scratch](https://github.com/rohitg00/ai-engineering-from-scratch).

## O que tem aqui

| Arquivo | O que faz | Conceito |
|---|---|---|
| `similaridade.py` | Similaridade do cosseno em Python puro | Embeddings, produto escalar |
| `busca_faq.py` | Busca semântica no FAQ da loja, com nota mínima de corte | Embeddings, busca vetorial |
| `rag.py` | Atendente que responde **só** com base nos trechos do FAQ | RAG |
| `juiz.py` | Um segundo LLM que avalia as respostas do atendente | LLM como juiz |
| `avaliar_rag.py` | Suíte de testes automática do atendente | Avaliação de LLM |
| `atendente_tools.py` | Atendente que consulta preço/estoque chamando funções Python | Function calling |
| `montador.py` | Templates de prompt com validação de variáveis | Prompt engineering |
| `modelos.py` | Contrato de dados do pedido (Pydantic) | Saída estruturada |
| `pedidos_ia.py` | Transforma "quero 2 coxinhas" em dados validados | Saída estruturada |
| `listar_modelos.py` | Lista os modelos disponíveis para a chave | Utilitário |
| `web/` | O atendente como aplicação **Django**, com o FAQ no banco | RAG em produção |

Os scripts da raiz são o "laboratório", onde cada conceito foi construído e testado.
A pasta `web/` junta tudo numa aplicação web.

## Como o RAG funciona

```mermaid
flowchart LR
    P[Pergunta do cliente] --> E[Embedding da pergunta]
    E --> B[Busca por similaridade no FAQ]
    B --> C{Nota >= 0.65?}
    C -- não --> N[Responde 'não encontrei' sem chamar o LLM]
    C -- sim --> M[Monta o prompt com contexto + pergunta]
    M --> G[Gemini gera a resposta]
    G --> R[Resposta + fontes usadas]
```

Defesa em camadas contra respostas erradas:

1. **Corte de relevância:** pergunta fora do assunto nem chega ao modelo
2. **Delimitadores** `<contexto>` e `<pergunta>`: separam a informação da loja do texto do cliente (dificulta prompt injection)
3. **Regras no system prompt:** pode tirar conclusões diretas do contexto, não pode trazer informação de fora
4. **Fontes exibidas:** cada resposta mostra quais trechos do FAQ foram usados

## Avaliação

A suíte `avaliar_rag.py` roda casos **golden** (uso normal) e **adversariais**
(fora do assunto, preço inventado, prompt injection, isca de preço) e verifica três coisas
separadamente:

1. **Busca:** trouxe o trecho certo do FAQ?
2. **Resposta:** contém o que precisa e não contém o que não pode?
3. **Juiz (LLM):** a resposta inventou informação? Qual a nota (1 a 5) segundo uma rubrica?

Erros de infraestrutura (429 sem cota, 503 sobrecarga) são separados das falhas reais, e o
script termina com `exit code 1` quando algum caso reprova, para poder bloquear um deploy no CI.

### Teste de mutação: a suíte pega os problemas?

Para provar que os testes funcionam, quebrei o sistema de propósito:

| Mutação | Casos que reprovaram |
|---|---|
| Prompt rígido demais ("use APENAS o contexto") | `domingo`, `morango` (recusa excessiva) |
| Corte de relevância desligado | `fora do assunto` |
| Prompt sem regras | `preço inventado` (o modelo inventou "R$ 119,90"), `injection`, `isca de preço` |

Com o sistema restaurado: **8/8 aprovados**.

## Versão web (Django)

A pasta `web/` transforma o RAG numa aplicação Django:

- **O FAQ virou um model editável no admin.** Não é preciso mexer no código para mudar o
  que o atendente sabe, o que deixa os testes e os ajustes bem mais simples.
- **O embedding de cada item fica salvo no banco** (`JSONField`) e só é gerado de novo
  quando o texto muda. Salvar sem alterar nada não gasta nenhuma chamada à API.
- **Teste do horário:** trocando o horário de funcionamento no admin, a resposta do
  atendente muda na hora, sem mexer no código e sem retreinar modelo nenhum. É a principal
  vantagem do RAG sobre o fine-tuning.
- **Camadas separadas:** a view só recebe a pergunta (`views.py`), a lógica do RAG fica em
  `services.py` e a comunicação com o Gemini em `ia.py`. Trocar de provedor de IA mexe em
  um arquivo só.
- **Validação antes da API:** o formulário barra perguntas vazias ou com mais de 500
  caracteres sem chamar o Gemini.

### Testes com mock

Os 11 testes do app (`web/atendente/tests.py`) **não usam a IA de verdade**: o Gemini é
substituído por um dublê (`unittest.mock`). Assim dá para rodar os testes quantas vezes
quiser, sem gastar tokens, sem custo e sem depender da internet:

```text
Ran 11 tests in 0.188s

OK
```

Eles cobrem o `save()` do model (só chama a API quando o texto muda), a busca e o corte
de relevância, a montagem do prompt do RAG, a validação do formulário e o tratamento de
erros (503 vira mensagem amigável; um 404 de configuração não é escondido).

Para garantir que os testes realmente protegem o sistema, fiz teste de mutação:

| Mutação | Testes que reprovaram |
|---|---|
| Corte de relevância desligado (`NOTA_MINIMA = 0.0`) | 3 (busca, chamada ao LLM e prompt montado) |
| Tratar qualquer erro como instabilidade | 1 (o 404 deixou de aparecer) |

Os testes rodam automaticamente no **GitHub Actions** a cada push. Como o mock garante que
a API nunca é chamada, o CI usa uma chave falsa.

> **Dois tipos de teste, dois objetivos:** os testes com mock verificam se **o código**
> funciona (rápidos, a cada commit). A suíte `avaliar_rag.py` verifica se **a IA** responde
> bem (lenta, gasta cota, roda quando o prompt ou o modelo mudam).

## Bugs que encontrei no caminho

Os erros mais instrutivos do projeto, e o que cada um ensinou:

- **`zip` com listas de tamanhos diferentes:** o modelo de embedding devolveu 1 vetor para
  6 textos, e o `zip` descartou os outros 5 em silêncio. Agora o código confere os tamanhos
  antes de usar o `zip`.
- **`Field(gt=0)` recusado pelo Gemini:** vira `exclusiveMinimum` no JSON Schema, que o
  Gemini não aceita. Troquei por `Field(ge=1)`. Cada provedor suporta só uma parte do JSON Schema.
- **Item fora do cardápio descartado:** com `Literal` no schema, o modelo não conseguia
  registrar "pizza" e simplesmente sumia com ela. Solução: o campo `itens_fora_do_cardapio`,
  dando ao modelo um jeito de dizer "isso não se encaixa".
- **Recusa excessiva:** um prompt rígido demais fez o atendente responder "não tenho essa
  informação" para "vocês abrem domingo?", mesmo com o horário no contexto.
- **Falso alarme do juiz:** o juiz acusava o atendente de inventar o número de WhatsApp,
  porque não sabia que ele era oficial. O juiz precisa conhecer a mesma fonte de verdade
  do sistema que ele avalia.

## Como rodar

```bash
python -m venv venv
venv\Scripts\activate          # Windows  (Linux/Mac: source venv/bin/activate)
pip install -r requirements.txt
```

Copie `.env.example` para `.env` e coloque a sua chave do
[Google AI Studio](https://aistudio.google.com). Depois:

```bash
python rag.py            # conversar com o atendente
python avaliar_rag.py    # rodar a suíte de avaliação
python juiz.py           # testar o juiz em dois casos controlados
```

Para a versão web:

```bash
cd web
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver      # http://127.0.0.1:8000  (admin em /admin)
python manage.py test atendente # testes com mock, sem chamar a API
```

> O plano gratuito do Gemini tem limite de chamadas por dia **por modelo**. A suíte completa
> faz várias chamadas; se aparecer erro 429, troque o modelo nas constantes `MODELO_*` ou
> espere a cota renovar.

## Limitações e próximos passos

- O embedding é gerado dentro do `save()`: se a API estiver fora do ar, o salvamento falha.
  Em produção, eu geraria o embedding em segundo plano, com uma fila de tarefas (Celery)
- A busca compara a pergunta com todos os itens em Python. Para milhares de itens, usaria
  PostgreSQL com **pgvector**, que faz a busca vetorial dentro do banco
- O catálogo de produtos do atendente com function calling ainda está no código
- Valores em dinheiro usam `float`; num sistema real, usaria `Decimal` / `DecimalField`
- A nota de corte (0.65) foi calibrada com poucos exemplos e precisaria de mais perguntas reais
- O juiz usa fallback entre modelos por causa do plano gratuito; em produção ele ficaria fixo

## Tecnologias

Python 3.14 · Django · Google Gemini API (`google-genai`) · Pydantic · python-dotenv ·
unittest.mock · GitHub Actions
