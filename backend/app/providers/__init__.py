"""LLM provider module boundary — NOT IMPLEMENTED in Task 01.

Reserved for a future task that will add a multi-provider LLM abstraction:

* A provider-agnostic interface (chat/completion, structured output,
  streaming, token usage reporting).
* Adapters for OpenAI, Anthropic, and Google Gemini, plus a registry so new
  providers can be added without changing callers.
* API keys loaded via ``app.core.config.Settings`` as ``SecretStr`` — never
  hardcoded, never logged, never returned by any endpoint.

No provider SDKs are installed and no external API calls are made yet.
"""
