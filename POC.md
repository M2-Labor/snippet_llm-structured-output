# PoC — saída estruturada de LLM com contrato validado

- **Hipótese:** é possível obrigar um LLM via API REST a devolver JSON válido em
  um contrato Pydantic, com fallback determinístico quando o modelo falha.
- **Critério de aceite:** 5 casos reais classificados com JSON válido e schema
  aceito; falha do modelo cai em fallback sem exceção.
- **Execução real (2026-12-29, OpenRouter):** 5 casos processados; saída
  validada; ~751 tokens e custo ~US$ 0,000166 na corrida de demonstração.
- **Evidência reproduzível:** `python run.py` (requer `OPENROUTER_API_KEY`).
- **Limitação:** valida estrutura, não qualidade semântica; provedor pode variar
  resposta mesmo com `temperature=0`.
- **Próximo passo (MVP):** registrar cada classificação em persistência e expor
  interface — ver `mvp-triagem-chamados`.
