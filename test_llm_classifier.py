"""Testes offline de llm_classifier.py — cliente OpenAI mockado."""

from types import SimpleNamespace
from typing import cast

import pytest
from openai import OpenAI
from pydantic import ValidationError

import llm_classifier as lc


def _cliente_fake(conteudo: str | None, usage: object | None = None) -> OpenAI:
    if usage is None:
        usage = SimpleNamespace(prompt_tokens=10, completion_tokens=5)

    def criar(**_kwargs):
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=conteudo))],
            usage=usage,
        )

    return cast(OpenAI, SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=criar))))


def test_extrair_json_simples() -> None:
    assert lc._extrair_json('{"categoria": "urgente", "confianca": 0.9}') == (
        '{"categoria": "urgente", "confianca": 0.9}'
    )


def test_extrair_json_cerca_markdown() -> None:
    texto = '```json\n{"categoria": "spam", "confianca": 0.5}\n```'
    assert lc._extrair_json(texto) == '{"categoria": "spam", "confianca": 0.5}'


def test_extrair_json_com_texto_ao_redor() -> None:
    texto = 'Pensando...\n{"categoria": "normal", "confianca": 1.0}\nfim'
    assert lc._extrair_json(texto) == '{"categoria": "normal", "confianca": 1.0}'


def test_classificar_ok() -> None:
    cls, prompt_tokens, completion_tokens = lc.classificar(
        _cliente_fake('{"categoria": "urgente", "confianca": 0.95}'), "pedido atrasou"
    )
    assert cls.categoria == "urgente"
    assert cls.confianca == 0.95
    assert (prompt_tokens, completion_tokens) == (10, 5)


def test_classificar_usage_none() -> None:
    # usage None no objeto de resposta (cliente re-mockado com usage ausente)
    def criar(**_kwargs):
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content='{"categoria": "normal", "confianca": 0.7}'))],
            usage=None,
        )

    cliente = cast(OpenAI, SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=criar))))
    cls, prompt_tokens, completion_tokens = lc.classificar(cliente, "ok")
    assert cls.categoria == "normal"
    assert (prompt_tokens, completion_tokens) == (0, 0)


def test_classificar_conteudo_vazio() -> None:
    with pytest.raises(ValueError, match="vazio"):
        lc.classificar(_cliente_fake(None), "x")


def test_classificar_fora_do_schema() -> None:
    with pytest.raises(ValueError, match="fora do schema"):
        lc.classificar(_cliente_fake('{"categoria": "invalida", "confianca": 0.5}'), "x")


def test_classificacao_valida_limites() -> None:
    with pytest.raises(ValidationError):
        lc.Classificacao(categoria="urgente", confianca=1.5)
    with pytest.raises(ValidationError):
        lc.Classificacao.model_validate({"categoria": "outra", "confianca": 0.5})
