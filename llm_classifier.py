"""Chama LLM via OpenRouter com saída JSON validada por Pydantic."""

from __future__ import annotations

import json
import os
import re
import sys
import time
from typing import Literal

from openai import APIError, OpenAI
from pydantic import BaseModel, Field, ValidationError


class Classificacao(BaseModel):
    """Schema esperado da resposta do LLM."""

    categoria: Literal["urgente", "normal", "spam"]
    confianca: float = Field(ge=0.0, le=1.0)


def _extrair_json(texto: str) -> str:
    """Remove cercas de markdown e texto de raciocínio antes do JSON."""
    texto = texto.strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)```", texto)
    if match:
        texto = match.group(1).strip()
    inicio = texto.find("{")
    fim = texto.rfind("}")
    if inicio != -1 and fim != -1 and fim > inicio:
        return texto[inicio : fim + 1]
    return texto


def classificar(cliente: OpenAI, texto: str) -> tuple[Classificacao, int, int]:
    """Classifica uma mensagem e retorna o objeto validado + tokens usados.

    Args:
        cliente: Instância do OpenAI apontando para a OpenRouter.
        texto: Mensagem do cliente a ser classificada.

    Returns:
        Tupla (classificação validada, prompt_tokens, completion_tokens).

    Raises:
        ValueError: Se o LLM devolver algo fora do schema.
        APIError: Em falha de rede, rate limit ou autenticação.
    """
    resposta = cliente.chat.completions.create(
        model="deepseek/deepseek-v4.1-flash-1214",  # DeepSeek V4.1 Flash (teste)
        messages=[
            {
                "role": "system",
                "content": (
                    "Classifique a mensagem do cliente. "
                    "Responda APENAS com JSON válido, sem texto antes ou depois, no formato: "
                    '{"categoria": "urgente|normal|spam", "confianca": 0.0-1.0}'
                ),
            },
            {"role": "user", "content": texto},
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )

    conteudo = resposta.choices[0].message.content
    if not conteudo:
        raise ValueError("LLM retornou conteúdo vazio")

    try:
        dados = json.loads(_extrair_json(conteudo))
        classificacao = Classificacao.model_validate(dados)
    except (json.JSONDecodeError, ValidationError) as e:
        raise ValueError(f"Saída fora do schema: {e} | bruto={conteudo[:200]!r}")

    uso = resposta.usage
    prompt_tokens = uso.prompt_tokens if uso is not None else 0
    completion_tokens = uso.completion_tokens if uso is not None else 0
    return classificacao, prompt_tokens, completion_tokens


def main() -> None:
    """Roda classificação em 5 casos e imprime tabela + tokens."""
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        sys.exit("Defina OPENROUTER_API_KEY no ambiente (veja .env.example)")

    cliente = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
    )

    casos = [
        "meu pedido atrasou 5 dias e ninguém responde",
        "tudo certo, obrigado pelo atendimento",
        "PROMOÇÃO IMPERDÍVEL clique aqui e ganhe prêmio",
        "preciso cancelar minha assinatura hoje",
        "qual o horário de funcionamento?",
    ]

    print(f"{'TEXTO':<55} | {'CATEGORIA':<10} | CONF")
    print("-" * 82)

    total_in = total_out = 0
    inicio = time.perf_counter()

    for texto in casos:
        try:
            r, tin, tout = classificar(cliente, texto)
            total_in += tin
            total_out += tout
            print(f"{texto[:55]:<55} | {r.categoria:<10} | {r.confianca:.2f}")
        except ValueError as e:
            print(f"{texto[:55]:<55} | ERRO: {e}")
        except APIError as e:
            print(f"{texto[:55]:<55} | API ERRO: {e}")

    duracao = time.perf_counter() - inicio
    custo_usd = (total_in * 0.034 + total_out * 0.60) / 1_000_000  # preços aprox. DeepSeek

    print(f"\nTempo total: {duracao:.2f}s para {len(casos)} chamadas")
    print(f"Tokens: {total_in} in + {total_out} out = {total_in + total_out}")
    print(f"Custo estimado: US$ {custo_usd:.6f} (deepseek/deepseek-v4.1-flash-1214)")


if __name__ == "__main__":
    main()