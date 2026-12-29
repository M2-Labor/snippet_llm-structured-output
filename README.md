# llm-structured-output

![Banner](assets/banner.svg)

[![CI](https://github.com/M2-Labor/snippet_llm-structured-output/actions/workflows/ci.yml/badge.svg)](https://github.com/M2-Labor/snippet_llm-structured-output/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE) ![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![Tests](https://img.shields.io/badge/tests-8%20passed-brightgreen) ![PoC](https://img.shields.io/badge/PoC-validado-blue)

Chama LLM via API REST com saída estruturada em JSON e valida o contrato com Pydantic.

## Em 30 segundos

- **Problema:** saída de LLM em texto livre quebra o contrato que a aplicação espera.
- **Decisão:** exigir JSON do modelo, validar com Pydantic e tratar falha/JSON inválido com fallback explícito.
- **Prova:** chamada OpenRouter + validação de schema + testes offline.
- **Limitação:** valida estrutura, não qualidade semântica do conteúdo.

O modelo documentado como padrão é o `nvidia/nemotron-3.5-super-vl:free` (gratuito, 1M de contexto).
Para os testes iniciais, foi usado o `deepseek/deepseek-v4.1-flash-1214` (também compatível com `json_object`).

## Pré-requisito

Chave da API OpenRouter em `OPENROUTER_API_KEY` (veja `.env.example`).
Crie a chave em <https://openrouter.ai/keys>.

## Rodar

Modo automático (cria `.venv`, instala `requirements.txt` e roda):

```bash
python run.py
```

Ou manual:

```bash
pip install -r requirements.txt
```

**Linux/macOS:**

```bash
export OPENROUTER_API_KEY="sk-or-v1-..."
python llm_classifier.py
```

**Windows (PowerShell):**

```powershell
$env:OPENROUTER_API_KEY="sk-or-v1-..."
python llm_classifier.py
```

## O que prova

- Chamo LLM via API REST (SDK oficial OpenAI apontando para OpenRouter)
- Uso o modelo `deepseek/deepseek-v4.1-flash-1214` (teste) — `nvidia/nemotron-3.5-super-vl:free` documentado como padrão
- Pego saída estruturada com schema definido (Pydantic + `response_format={"type":"json_object"}`)
- Valido o contrato — se o LLM devolver algo fora do schema, lanço `ValidationError`
- Tenho fallback de extração de JSON (`_extrair_json`) para quando o modelo ignora o `response_format` ou inclui texto de raciocínio antes do JSON
- Trato `APIError` (rede, rate limit, auth) e `ValueError` (saída inválida)
- Meço latência, tokens e custo por chamada

## Output real

```texto
TEXTO                                                   | CATEGORIA  | CONF
----------------------------------------------------------------------------------
meu pedido atrasou 5 dias e ninguém responde            | urgente    | 0.95
tudo certo, obrigado pelo atendimento                   | normal     | 0.95
PROMOÇÃO IMPERDÍVEL clique aqui e ganhe prêmio          | spam       | 0.98
preciso cancelar minha assinatura hoje                  | normal     | 0.90
qual o horário de funcionamento?                        | normal     | 0.95

Tempo total: 5.87s para 5 chamadas
Tokens: 502 in + 316 out = 818
Custo estimado: US$ 0.000207 (deepseek/deepseek-v4.1-flash-1214)
```

## Análise do resultado

**4 de 5 classificações corretas.** O caso `"preciso cancelar minha assinatura hoje"`
foi classificado como `normal` quando o esperado era `urgente` — o modelo não
capturou a urgência implícita do verbo "cancelar" + "hoje".

Isso não é bug do código: é limitação do modelo/prompt. Próximos passos naturais:

- **Melhorar o prompt**: adicionar few-shot com exemplo de cancelamento → `urgente`
- **Comparar prompts** (vem no `prompt-ab-test`): medir se v2 acerta 5/5
- **Trocar de modelo**: testar Nemotron ou outro e comparar acurácia
- **Adicionar campo `justificativa`** no schema: força o modelo a "pensar" antes de classificar

Documentar o erro é mais valioso do que escondê-lo — mostra que validei o output
em vez de aceitar o que a IA devolveu.

## Limitação

- 4/5 de acurácia no teste atual (ver análise acima)
- Sem retry automático em rate limit (`429`)
- Sem cache de chamadas idênticas
- Sem comparação entre prompts (vem no `prompt-ab-test`)
- Schema fixo (não parametrizado)
- O modelo pode incluir texto de raciocínio antes do JSON ou ignorar o `response_format`; o `_extrair_json` e o Pydantic lidam com isso, mas não é garantia total

## Notas sobre o modelo gratuito (Nemotron)

- **Limites:** 20 requisições por minuto e 50 por dia (sobe para 1.000/dia após comprar US$ 10 em créditos). Este snippet faz 5 chamadas — bem dentro do limite.
- **Conteúdo vazio:** se o `response_format` falhar e o modelo retornar string vazia, o código lança `ValueError` e a linha aparece como `ERRO`.

## Nota sobre o teste com DeepSeek

Para os testes iniciais, o script usa `deepseek/deepseek-v4.1-flash-1214`. Esse modelo aceita `response_format: {"type": "json_object"}` (ele rejeita apenas o formato `json_schema`), então o código funciona sem alterações além do nome do modelo. Para voltar ao Nemotron, basta trocar a linha `model=` em `llm_classifier.py`.

## Solução de Problemas

### Erro 404: "0 endpoints out of 1 requested are available matching your guardrail restrictions and data policy"

**Causa:** As configurações de privacidade da sua conta OpenRouter (ou do workspace) estão bloqueando o roteamento para provedores de modelos gratuitos que podem treinar com seus prompts.

**Solução:**

1. Acesse <https://openrouter.ai/settings/privacy>.
2. Ative a opção **"Enable training of prompts"**.
3. Se necessário, verifique os guardrails do workspace em <https://openrouter.ai/workspaces/default/guardrails> e certifique-se de que `enable_free_model_training` está permitido (`true`).
4. Execute o script novamente.

## Estrutura

```texto
03-llm-structured-output/
├── llm_classifier.py    # código do snippet (modelo DeepSeek para teste)
├── requirements.txt     # openai, pydantic
├── .env.example         # OPENROUTER_API_KEY
├── .gitignore           # inclui .env e .venv/
└── README.md
```
