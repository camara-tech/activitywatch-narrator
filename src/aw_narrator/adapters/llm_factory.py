"""LLM Provider Factory for dependency injection."""

from aw_narrator.adapters.llm_providers import LMStudioProvider
from aw_narrator.streams.generators import LLMProvider, SimpleLLMProvider


class LLMProviderFactory:
    """Factory for creating LLM providers with dependency injection."""

    _providers: dict[str, type[LLMProvider]] = {
        "simple": SimpleLLMProvider,
        "lmstudio": LMStudioProvider,
    }

    @classmethod
    def register_provider(cls, name: str, provider_class: type[LLMProvider]) -> None:
        """Register a new LLM provider type.

        Args:
            name: Provider name
            provider_class: Provider class implementing LLMProvider protocol
        """
        cls._providers[name] = provider_class

    @classmethod
    def create(cls, provider_type: str, **kwargs) -> LLMProvider:
        """Create an LLM provider instance.

        Args:
            provider_type: Type of provider to create
            **kwargs: Provider-specific configuration

        Returns:
            LLMProvider instance

        Raises:
            ValueError: If provider_type is not registered
        """
        if provider_type not in cls._providers:
            available = ", ".join(cls._providers.keys())
            raise ValueError(
                f"Unknown provider '{provider_type}'. Available: {available}"
            )

        provider_class = cls._providers[provider_type]

        # Handle provider-specific configuration
        if provider_type == "lmstudio":
            base_url = kwargs.get("base_url", "http://localhost:1234")
            timeout = kwargs.get("timeout")
            return provider_class(base_url=base_url, timeout=timeout)
        else:
            return provider_class()

    @classmethod
    def get_available_providers(cls) -> list[str]:
        """Get list of available provider types."""
        return list(cls._providers.keys())


# Example of configuration-based injection
class LLMConfig:
    """Configuration for LLM providers."""

    def __init__(
        self,
        default_provider: str = "simple",
        lmstudio_url: str = "http://localhost:1234",
        lmstudio_timeout: float = 60.0,
    ):
        self.default_provider = default_provider
        self.lmstudio_url = lmstudio_url
        self.lmstudio_timeout = lmstudio_timeout

    def create_provider(self, provider_type: str | None = None) -> LLMProvider:
        """Create provider using configuration."""
        provider_type = provider_type or self.default_provider

        return LLMProviderFactory.create(
            provider_type,
            base_url=self.lmstudio_url,
            timeout=self.lmstudio_timeout,
        )
