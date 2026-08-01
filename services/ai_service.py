import logging
from typing import Generator
import anthropic
from config import Config
from utils.prompts import build_system_prompt

logger = logging.getLogger(__name__)

_client: anthropic.AnthropicBedrock | None = None


def _get_client() -> anthropic.AnthropicBedrock:
    global _client
    if _client is None:
        _client = anthropic.AnthropicBedrock(
            aws_access_key=Config.AWS_ACCESS_KEY_ID,
            aws_secret_key=Config.AWS_SECRET_ACCESS_KEY,
            aws_region=Config.AWS_REGION,
        )
    return _client


def ask_claude(
    user_message: str,
    context: str = "",
    historial: list[dict] | None = None,
    memoria_larga: str = "",
) -> str:
    """Consulta a Claude y devuelve la respuesta completa (sin streaming).
    Usado internamente para generar resúmenes de memoria."""
    try:
        system_prompt = build_system_prompt(context, memoria_larga)
        mensajes = list(historial or [])
        mensajes.append({"role": "user", "content": user_message})

        message = _get_client().messages.create(
            model="us.anthropic.claude-haiku-4-5-20251001-v1:0",
            max_tokens=1024,
            system=system_prompt,
            messages=mensajes,
        )
        return message.content[0].text
    except Exception as e:
        logger.error("Error al consultar Claude en Bedrock: %s", e)
        raise


def ask_claude_stream(
    user_message: str,
    context: str = "",
    historial: list[dict] | None = None,
    memoria_larga: str = "",
) -> Generator[str, None, None]:
    """Consulta a Claude con streaming. Devuelve un generador de chunks de texto."""
    system_prompt = build_system_prompt(context, memoria_larga)
    mensajes = list(historial or [])
    mensajes.append({"role": "user", "content": user_message})

    with _get_client().messages.stream(
        model="us.anthropic.claude-haiku-4-5-20251001-v1:0",
        max_tokens=1024,
        system=system_prompt,
        messages=mensajes,
    ) as stream:
        for text in stream.text_stream:
            yield text


def ask_claude_raw(prompt: str) -> str:
    """Consulta a Claude con un prompt simple, sin contexto ni historial.
    Usado internamente para generar resúmenes de memoria."""
    try:
        message = _get_client().messages.create(
            model="us.anthropic.claude-haiku-4-5-20251001-v1:0",
            max_tokens=512,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text
    except Exception as e:
        logger.error("Error al consultar Claude (raw): %s", e)
        raise