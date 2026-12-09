import os

from basis.llm.types import ModelSpec, ProviderName, Tier

_A = ProviderName.ANTHROPIC
_O = ProviderName.OPENAI
_G = ProviderName.GEMINI

ENV_KEYS = {
    _A: "ANTHROPIC_API_KEY",
    _O: "OPENAI_API_KEY",
    _G: "GEMINI_API_KEY",
}
LOCAL_MODEL_ENV = "BASIS_LOCAL_MODELO"
LOCAL_URL_ENV = "BASIS_LOCAL_URL"


def local_url() -> str:
    return (os.environ.get(LOCAL_URL_ENV) or "http://localhost:11434").strip().rstrip("/")


def ready(provider: ProviderName) -> bool:
    """Whether this machine has what the provider needs: an API key, or the name of a local model."""
    variable = LOCAL_MODEL_ENV if provider is ProviderName.LOCAL else ENV_KEYS[provider]
    return bool(os.environ.get(variable, "").strip())


def provider_of(key: str) -> ProviderName | None:
    if key.startswith("sk-ant-"):
        return _A
    if key.startswith("AIza"):
        return _G
    if key.startswith("sk-"):
        return _O
    return None


CATALOG: dict[ProviderName, dict[Tier, ModelSpec]] = {
    _A: {
        Tier.FAST: ModelSpec(_A, "claude-haiku-5-5", "low", 0.10, 0.50, 0.01, 0.125),
        Tier.MID: ModelSpec(_A, "claude-sonnet-5-5", "low", 2.00, 10.00, 0.10, 2.50),
        Tier.TOP: ModelSpec(_A, "claude-opus-5-5", "medium", 4.00, 20.00, 0.20, 5.00),
    },
    _O: {
        Tier.FAST: ModelSpec(_O, "gpt-6-luna", "low", 0.10, 0.50, 0.01, 0.125),
        Tier.MID: ModelSpec(_O, "gpt-6.2-sol", "low", 2.00, 10.00, 0.10, 2.50),
        Tier.TOP: ModelSpec(_O, "gpt-6.2-astra", "medium", 8.00, 40.00, 0.40, 10.00),
    },
    _G: {
        Tier.FAST: ModelSpec(_G, "gemini-3.5-flash-lite", "low", 0.30, 2.50, 0.03, 0.30),
        Tier.MID: ModelSpec(_G, "gemini-4-hydrogen", "low", 1.50, 7.50, 0.075, 1.50),
        Tier.TOP: ModelSpec(_G, "gemini-4-carbon", "medium", 4.00, 20.00, 0.20, 4.00),
    },
}


def models_for(provider: ProviderName) -> dict[Tier, ModelSpec]:
    """The model behind each tier."""
    if provider is ProviderName.LOCAL:
        spec = spec_named(provider, os.environ.get(LOCAL_MODEL_ENV, "").strip())
        return dict.fromkeys(Tier, spec)
    return dict(CATALOG[provider])


def spec_named(provider: ProviderName, name: str) -> ModelSpec:
    """The model of this provider with this name; a local model runs at no cost."""
    if provider is ProviderName.LOCAL:
        return ModelSpec(provider, name, "", 0.0, 0.0, 0.0, 0.0)
    return next(spec for spec in CATALOG[provider].values() if spec.name == name)


HAIKU_LONG_PROMPT = 100_000
HAIKU_LONG = ModelSpec(_A, "claude-haiku-5-5", "low", 0.50, 2.50, 0.05, 0.625)
