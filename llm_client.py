"""
llm_client.py
-------------
A tiny wrapper so the rest of the app doesn't care whether we're calling
Anthropic (Claude) or Groq (free, e.g. Llama models). Switch providers with
one environment variable -- no other code changes needed.

Set in your .env file:
    LLM_PROVIDER=groq        # free, no billing required
or
    LLM_PROVIDER=anthropic   # paid, requires Anthropic credit

Why this exists: the original build used Claude directly. Groq is included
as a free alternative for anyone who doesn't want to add billing credit --
the challenge brief explicitly allows "a free model via Groq/Ollama."
"""

import os


def get_llm_client():
    """Returns a configured client object based on LLM_PROVIDER."""
    provider = os.environ.get("LLM_PROVIDER", "anthropic").lower()

    if provider == "groq":
        from groq import Groq
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            raise SystemExit(
                "LLM_PROVIDER=groq but GROQ_API_KEY is not set. "
                "Get a free key at console.groq.com/keys and add it to your .env file."
            )
        return Groq(api_key=api_key)

    else:
        from anthropic import Anthropic
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise SystemExit(
                "LLM_PROVIDER=anthropic but ANTHROPIC_API_KEY is not set. "
                "Add it to your .env file, or set LLM_PROVIDER=groq to use the free option."
            )
        return Anthropic(api_key=api_key)


def call_llm(client, system: str, user_content: str, max_tokens: int = 1000) -> str:
    """
    Sends one message to whichever provider is configured and returns the
    plain text response. This is the ONLY place that needs to know the two
    providers have slightly different request/response shapes.
    """
    provider = os.environ.get("LLM_PROVIDER", "anthropic").lower()

    if provider == "groq":
        model = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
        response = client.chat.completions.create(
            model=model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user_content},
            ],
        )
        return response.choices[0].message.content.strip()

    else:
        model = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5")
        response = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user_content}],
        )
        return response.content[0].text.strip()
