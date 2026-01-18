"""Utility module for LangChain LLM initialization and management."""

from typing import Tuple

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI

from talk_to_text.utils.config import get_settings
from talk_to_text.utils.logging_utils import get_logger

logger = get_logger(__name__)


# Type alias for image-capable models (same as chat models for now)
ImageModel = BaseChatModel

_chat_model = None
_image_model = None


def _get_model(
    provider: str, model: str, base_url: str | None, model_type: str = "model"
) -> BaseChatModel:
    """
    Internal helper to create a model instance based on provider configuration.

    :param provider: The provider name (openai, google, ollama).
    :param model: The model name/identifier.
    :param base_url: Optional base URL for the provider (used by Ollama).
    :param model_type: Type description for logging (e.g., "chat model", "image model").
    :returns: A LangChain chat model instance.
    :raises ValueError: If the provider is not supported.
    """
    provider_lower = provider.lower()
    settings = get_settings()

    logger.debug(
        f"Initializing {model_type} with provider: {provider_lower}, model: {model}"
    )

    if provider_lower == "openai":
        api_key = settings.openai.api_key or "sk-not-needed"
        if not settings.openai.api_key and not base_url:
            logger.warning(
                "OpenAI API key not set. Set TTT_OPENAI__API_KEY or OPENAI_API_KEY."
            )
        if base_url:
            logger.info(f"Using OpenAI-compatible API at {base_url} with model: {model}")
            return ChatOpenAI(
                model=model,
                api_key=api_key,
                base_url=base_url,
                temperature=0.0,
            )
        return ChatOpenAI(
            model=model, api_key=api_key, temperature=0.0  # type: ignore[arg-type]
        )

    elif provider_lower == "google":
        api_key = settings.google.api_key
        if not api_key:
            logger.warning(
                "Google API key not set. Set TTT_GOOGLE__API_KEY or GOOGLE_API_KEY."
            )
        return ChatGoogleGenerativeAI(model=model, google_api_key=api_key)

    elif provider_lower == "ollama":
        effective_base_url = base_url or "http://localhost:11434"
        logger.info(
            f"Using Ollama {model_type} at {effective_base_url} with model: {model}"
        )
        return ChatOllama(model=model, base_url=effective_base_url)

    else:
        raise ValueError(
            f"Unsupported provider: {provider_lower}. Supported: openai, google, ollama"
        )


def get_chat_model() -> Tuple[str, BaseChatModel]:
    """
    Get the appropriate chat model based on the configured provider.

    Supports multiple providers:
    - openai: Uses OpenAI's API (requires OPENAI_API_KEY or TTT_OPENAI__API_KEY)
    - google: Uses Google's Generative AI (requires GOOGLE_API_KEY or TTT_GOOGLE__API_KEY)
    - ollama: Uses local Ollama instance (no API key needed)

    :returns: A tuple of (model_name, LangChain chat model instance).
    :raises ValueError: If the provider is not supported.
    """
    global _chat_model
    settings = get_settings()
    if _chat_model is None:
        _chat_model = _get_model(
            provider=settings.ai_summary.provider,
            model=settings.ai_summary.model,
            base_url=settings.ai_summary.base_url,
            model_type="chat model",
        )
    return settings.ai_summary.model, _chat_model


def get_image_model() -> Tuple[str, ImageModel]:
    """
    Get the appropriate image/vision model based on the configured provider.

    Vision models can analyze images and respond to questions about them.

    Supports multiple providers:
    - openai: Uses OpenAI's vision models (gpt-4o, gpt-4-vision)
    - google: Uses Google's Gemini vision models
    - ollama: Uses local Ollama vision models like llava (no API key needed)

    :returns: A tuple of (model_name, LangChain chat model instance with vision capabilities).
    :raises ValueError: If the provider is not supported.
    """
    global _image_model
    settings = get_settings()
    if _image_model is None:
        _image_model = _get_model(
            provider=settings.ai_image.provider,
            model=settings.ai_image.model,
            base_url=settings.ai_image.base_url,
            model_type="image model",
        )
    return settings.ai_image.model, _image_model
