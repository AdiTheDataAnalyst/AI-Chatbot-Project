"""Echo - a voice-enabled Gemini chatbot for Streamlit.

The whole interface is a custom HTML component (components/chat_ui/index.html).
This file only does three things:
  1. reads the secret Gemini API key (never sent to the browser),
  2. talks to Gemini on the server,
  3. passes messages back and forth with the HTML component.
"""
from __future__ import annotations

import hmac
import os
import re
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

# ----------------------------------------------------------------------------
# Configuration (edit freely)
# ----------------------------------------------------------------------------
# Google renames and retires models over time. If one stops working, change this
# list, or type any model name under Settings > Model > Custom in the app.
MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.8-flash"]
MAX_TURNS = 24            # how many recent messages are sent to Gemini
MAX_INPUT_CHARS = 4000    # longest single message accepted
MAX_PERSONA_CHARS = 1500  # longest custom instruction accepted

BASE_SYSTEM_PROMPT = (
    "You are Echo, a friendly and accurate assistant. Answer clearly and "
    "concisely. Use Markdown only when it helps (short lists, code blocks). "
    "If you are not sure about something, say so instead of guessing."
)
VOICE_HINT = (
    "The user is speaking by voice. Keep the reply short, natural and easy to "
    "listen to. Avoid tables and long code unless asked."
)

st.set_page_config(
    page_title="Echo - Gemini voice chat",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# The HTML front end. It is served from this folder, so no build step is needed.
_chat_ui = components.declare_component(
    "echo_chat_ui", path=str(Path(__file__).parent / "components" / "chat_ui")
)

# Removes Streamlit's own chrome so the HTML app fills the whole screen.
PAGE_CSS = """
<style>
  #MainMenu, footer, header[data-testid="stHeader"], [data-testid="stToolbar"],
  [data-testid="stDecoration"], [data-testid="stStatusWidget"] { display: none !important; }
  html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
    overflow: hidden !important;
  }
  .block-container, [data-testid="stMainBlockContainer"] {
    padding: 0 !important; max-width: 100% !important;
  }
  [data-testid="stVerticalBlock"] { gap: 0 !important; }
  iframe { border: 0 !important; display: block; }
</style>
"""


# ----------------------------------------------------------------------------
# Secrets
# ----------------------------------------------------------------------------
def get_secret(name: str) -> str | None:
    """Read from .streamlit/secrets.toml (or Streamlit Cloud secrets), then env vars."""
    try:
        value = st.secrets[name]
    except Exception:
        value = os.getenv(name)
    return str(value).strip() if value else None


def show_setup_help() -> None:
    st.title("Almost there: add your Gemini API key")
    st.write(
        "Echo keeps your key on the server, so it is never shown in the browser. "
        "Add it in one of these places:"
    )
    st.markdown("**Running locally** - create `.streamlit/secrets.toml` with:")
    st.code('GEMINI_API_KEY = "paste-your-key-here"', language="toml")
    st.markdown(
        "**On Streamlit Community Cloud** - open your app, then "
        "*Settings > Secrets*, and paste the same line."
    )
    st.markdown("Get a free key at https://aistudio.google.com/apikey")


def require_passcode() -> None:
    """Optional: if APP_PASSWORD is set in secrets, visitors must enter it."""
    expected = get_secret("APP_PASSWORD")
    if not expected or st.session_state.get("authed"):
        return
    st.title("Echo is private")
    with st.form("passcode_gate"):
        attempt = st.text_input("Passcode", type="password")
        submitted = st.form_submit_button("Unlock")
    if submitted:
        if hmac.compare_digest(attempt.encode(), expected.encode()):
            st.session_state.authed = True
            st.rerun()
        else:
            st.error("That passcode isn't right. Try again.")
    st.stop()


# ----------------------------------------------------------------------------
# Gemini
# ----------------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def get_client(api_key: str):
    from google import genai

    return genai.Client(api_key=api_key)


def build_contents(messages: list[dict]):
    """Convert chat history to Gemini 'contents' (merging same-role neighbours)."""
    from google.genai import types

    turns: list[list[str]] = []
    for m in messages:
        if m.get("error"):
            continue
        role = "user" if m["role"] == "user" else "model"
        if turns and turns[-1][0] == role:
            turns[-1][1] += "\n\n" + m["text"]
        else:
            turns.append([role, m["text"]])
    turns = turns[-MAX_TURNS:]
    while turns and turns[0][0] != "user":
        turns.pop(0)
    return [
        types.Content(role=r, parts=[types.Part.from_text(text=t)]) for r, t in turns
    ]


def parse_settings(raw) -> tuple[str, float, str]:
    """Validate the settings sent from the browser (never trust the client)."""
    raw = raw if isinstance(raw, dict) else {}
    model = str(raw.get("model") or MODELS[0]).strip()
    if not re.fullmatch(r"[A-Za-z0-9._\-/]{3,80}", model):
        model = MODELS[0]
    try:
        temperature = float(raw.get("temperature", 0.7))
    except (TypeError, ValueError):
        temperature = 0.7
    temperature = min(max(temperature, 0.0), 2.0)
    persona = str(raw.get("persona") or "")[:MAX_PERSONA_CHARS].strip()
    return model, temperature, persona


def generate_reply(client, messages, model, temperature, persona, via_voice) -> str:
    from google.genai import types

    system = BASE_SYSTEM_PROMPT
    if persona:
        system += "\n\nExtra instructions from the user:\n" + persona
    if via_voice:
        system += "\n\n" + VOICE_HINT

    response = client.models.generate_content(
        model=model,
        contents=build_contents(messages),
        config=types.GenerateContentConfig(
            system_instruction=system, temperature=temperature
        ),
    )
    text = (response.text or "").strip()
    return text or (
        "I couldn't produce an answer to that. It may have been blocked by a "
        "safety filter. Try rephrasing it."
    )


def friendly_error(exc: Exception, api_key: str) -> str:
    raw = str(exc).replace(api_key, "***")
    low = raw.lower()
    if any(k in low for k in ("api key", "api_key_invalid", "permission_denied", "401", "403")):
        return "Gemini rejected the API key. Check GEMINI_API_KEY in your secrets."
    if any(k in low for k in ("429", "quota", "resource_exhausted", "rate limit")):
        return "Gemini's rate limit or quota was reached. Wait a minute and try again."
    if "404" in low or "not found" in low:
        return "Gemini doesn't know that model name. Pick another one in Settings."
    if any(k in low for k in ("503", "unavailable", "overloaded")):
        return "Gemini is busy right now. Try again in a moment."
    return "Something went wrong while contacting Gemini: " + raw[:200]


# ----------------------------------------------------------------------------
# App
# ----------------------------------------------------------------------------
require_passcode()

API_KEY = get_secret("GEMINI_API_KEY")
if not API_KEY:
    show_setup_help()
    st.stop()

st.markdown(PAGE_CSS, unsafe_allow_html=True)

ss = st.session_state
ss.setdefault("messages", [])
ss.setdefault("last_id", None)

# Render the HTML front end. It returns an "event" whenever the user sends a
# message (typed or spoken) or starts a new chat.
event = _chat_ui(
    messages=ss.messages,
    models=MODELS,
    last_id=ss.last_id,
    key="echo",
    default=None,
)

if isinstance(event, dict) and event.get("id") and str(event["id"]) != ss.last_id:
    ss.last_id = str(event["id"])[:64]
    kind = event.get("type")

    if kind == "clear":
        ss.messages = []
        st.rerun()

    elif kind == "message":
        text = str(event.get("text") or "").strip()[:MAX_INPUT_CHARS]
        if text:
            ss.messages.append({"role": "user", "text": text})
            model, temperature, persona = parse_settings(event.get("settings"))
            try:
                reply = generate_reply(
                    get_client(API_KEY),
                    ss.messages,
                    model,
                    temperature,
                    persona,
                    bool(event.get("via_voice")),
                )
                ss.messages.append({"role": "assistant", "text": reply})
            except Exception as exc:  # show a readable message instead of a stack trace
                ss.messages.append(
                    {"role": "assistant", "text": friendly_error(exc, API_KEY), "error": True}
                )
        st.rerun()
