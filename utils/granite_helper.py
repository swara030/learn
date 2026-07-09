"""
utils/granite_helper.py
-----------------------
Thin wrapper around the IBM watsonx.ai Granite model.

Environment variables (set in .env or the host environment)
------------------------------------------------------------
WATSONX_API_KEY      – IBM Cloud IAM API key
WATSONX_PROJECT_ID   – watsonx.ai project ID
WATSONX_URL          – watsonx.ai instance URL
                       e.g. https://us-south.ml.cloud.ibm.com
MODEL_ID             – Granite model ID
                       e.g. ibm/granite-13b-chat-v2

Graceful degradation
--------------------
If any required variable is missing, or if the ibm-watsonx-ai package is
not installed, ``get_granite_response()`` returns a safe fallback string so
the Streamlit app keeps running without a crash.
"""

from __future__ import annotations

import os
from typing import Optional

# ── Optional dependency: load .env if python-dotenv is available ──────────────
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv not installed — rely on environment variables already set


# ── Constants ─────────────────────────────────────────────────────────────────
_REQUIRED_ENV_VARS = (
    "WATSONX_API_KEY",
    "WATSONX_PROJECT_ID",
    "WATSONX_URL",
    "MODEL_ID",
)

_FALLBACK_MESSAGE = (
    "⚠️ **AI Mentor unavailable** — the Granite model is not configured.\n\n"
    "To enable AI-powered guidance, add the following to a `.env` file in "
    "the project root:\n"
    "```\n"
    "WATSONX_API_KEY=<your-ibm-cloud-api-key>\n"
    "WATSONX_PROJECT_ID=<your-watsonx-project-id>\n"
    "WATSONX_URL=https://us-south.ml.cloud.ibm.com\n"
    "MODEL_ID=ibm/granite-3-3-8b-instruct\n"
    "```\n"
    "The rest of LearnMate Lite (scores, roadmap, resources) works without "
    "the AI mentor."
)

# ── Generation parameters (tune as needed) ────────────────────────────────────
_DECODING_METHOD  = "greedy"
_MAX_NEW_TOKENS   = 600
_MIN_NEW_TOKENS   = 50
_REPETITION_PENALTY = 1.1


# ── Internal helpers ──────────────────────────────────────────────────────────

def _is_configured() -> bool:
    """Return True only when all required environment variables are set."""
    return all(os.getenv(var) for var in _REQUIRED_ENV_VARS)


# ── Known valid IBM Cloud watsonx.ai URL patterns ────────────────────────────
_VALID_URL_PREFIXES = (
    "https://us-south.ml.cloud.ibm.com",
    "https://eu-de.ml.cloud.ibm.com",
    "https://eu-gb.ml.cloud.ibm.com",
    "https://jp-tok.ml.cloud.ibm.com",
    "https://au-syd.ml.cloud.ibm.com",
    "https://ca-tor.ml.cloud.ibm.com",
)


def _normalize_watsonx_url(url: str | None) -> str | None:
    """Convert common IBM Cloud watsonx endpoints to the SaaS URL form used by the SDK."""
    if not url:
        return None
    cleaned = url.strip().rstrip("/")
    if cleaned.startswith("https://"):
        cleaned = cleaned.replace(".dai.cloud.ibm.com", ".ml.cloud.ibm.com")
    return cleaned or None


def _validate_url(url: str | None) -> str | None:
    """
    Return a clear error message if the URL looks wrong, else None.

    The IBM SDK raises an opaque WMLClientError when given a Cloud Pak for
    Data on-premise URL without ``instance_id='openshift'``.  We catch this
    before the SDK does and surface a plain English message.
    """
    if not url:
        return "WATSONX_URL is empty."
    normalized = _normalize_watsonx_url(url)
    if not normalized:
        return "WATSONX_URL is empty."
    if not any(normalized.startswith(p) for p in _VALID_URL_PREFIXES):
        return (
            f"WATSONX_URL '{normalized}' does not look like a valid IBM Cloud "
            f"watsonx.ai endpoint.\n\n"
            f"It must be one of:\n"
            + "\n".join(f"  • {p}" for p in _VALID_URL_PREFIXES)
            + "\n\nIf you are using Cloud Pak for Data on-premise, this app "
            "only supports IBM Cloud (SaaS) watsonx.ai."
        )
    return None


def _build_client():
    """
    Instantiate and return an ``ibm_watsonx_ai.ModelInference`` object.

    Returns ``None`` if the package is not installed.
    Returns a plain-string error message if credentials are invalid.
    Never raises — all SDK exceptions are caught here.
    """
    try:
        from ibm_watsonx_ai import Credentials
        from ibm_watsonx_ai.foundation_models import ModelInference
        from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams
    except ImportError:
        return None

    # ── Validate URL before touching the SDK ─────────────────────────────────
    url_error = _validate_url(os.getenv("WATSONX_URL"))
    if url_error:
        return url_error   # caller detects str → returns it as error message

    try:
        credentials = Credentials(
            url=_normalize_watsonx_url(os.getenv("WATSONX_URL", "")) or "",
            api_key=os.getenv("WATSONX_API_KEY"),
        )

        params = {
            GenParams.DECODING_METHOD:    _DECODING_METHOD,
            GenParams.MAX_NEW_TOKENS:     _MAX_NEW_TOKENS,
            GenParams.MIN_NEW_TOKENS:     _MIN_NEW_TOKENS,
            GenParams.REPETITION_PENALTY: _REPETITION_PENALTY,
        }

        model = ModelInference(
            model_id=os.getenv("MODEL_ID"),
            credentials=credentials,
            project_id=os.getenv("WATSONX_PROJECT_ID"),
            params=params,
        )
        return model

    except Exception as exc:  # noqa: BLE001
        return str(exc)   # caller detects str → returns it as error message


# ── Public API ────────────────────────────────────────────────────────────────

def get_granite_response(prompt: str) -> str:
    """
    Send *prompt* to the configured Granite model and return the response.

    Graceful degradation
    --------------------
    Returns :data:`_FALLBACK_MESSAGE` (a markdown-formatted string) in any
    of these situations:

    * A required environment variable is missing.
    * The ``ibm-watsonx-ai`` package is not installed.
    * The API call raises an exception.

    Parameters
    ----------
    prompt : str
        Full prompt string, typically built by one of the helpers in
        ``utils.prompts``.

    Returns
    -------
    str
        Model response text, or the fallback message.
    """
    if not _is_configured():
        return _FALLBACK_MESSAGE

    model = _build_client()
    if model is None:
        return (
            "⚠️ **AI Mentor unavailable** — the `ibm-watsonx-ai` package is "
            "not installed.\n\nRun `pip install ibm-watsonx-ai` and restart "
            "the app."
        )

    # _build_client() returns: ModelInference | None | str(error)
    if isinstance(model, str):
        # URL validation or SDK initialisation error — show friendly message
        return (
            f"⚠️ **AI Mentor configuration error**\n\n"
            f"{model}\n\n"
            "**How to fix:** open your `.env` file and set `WATSONX_URL` to your "
            "IBM Cloud watsonx.ai regional endpoint, e.g.:\n"
            "```\nWATSONX_URL=https://us-south.ml.cloud.ibm.com\n```"
        )

    try:
        response = model.generate_text(prompt=prompt)
        # ibm-watsonx-ai returns a plain string from generate_text()
        return response.strip() if isinstance(response, str) else str(response)
    except Exception as exc:  # noqa: BLE001
        return (
            f"⚠️ **AI Mentor error** — the request to Granite failed.\n\n"
            f"Details: `{exc}`\n\n"
            "Please check your API key, project ID, and network connection."
        )


def is_granite_available() -> bool:
    """
    Quick health-check helper for the Streamlit UI.

    Returns
    -------
    bool
        ``True`` when all env vars are set **and** ``ibm-watsonx-ai``
        is importable, so the UI can decide whether to show the AI
        mentor panel.
    """
    if not _is_configured():
        return False
    try:
        import ibm_watsonx_ai  # noqa: F401
        return True
    except ImportError:
        return False
