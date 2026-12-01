import os

import streamlit as st
from google import genai
from google.genai import errors, types
from streamlit.errors import StreamlitSecretNotFoundError


MODEL = "gemini-3.5-flash-lite"
SYSTEM_PROMPT = "You are a helpful, clear, and friendly AI assistant."

st.set_page_config(
    page_title="AI Chat",
    page_icon=":material/smart_toy:",
    layout="centered",
)

if "messages" not in st.session_state:
    st.session_state.messages = []

st.session_state.pop("genai_api_key", None)
st.session_state.pop("genai_client", None)


def get_api_key() -> str:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if api_key:
        return api_key

    try:
        return st.secrets["GEMINI_API_KEY"].strip()
    except KeyError:
        return ""
    except StreamlitSecretNotFoundError:
        return ""


@st.cache_resource
def get_genai_client(api_key: str) -> genai.Client:
    return genai.Client(api_key=api_key)


api_key = get_api_key()


st.title("AI Chat")
st.caption("A simple space to ask questions, explore ideas, and get things done.")

with st.sidebar:
    st.header("Settings")
    st.caption(f"Model: `{MODEL}`")
    st.divider()
    st.caption("Your conversation stays in this browser session.")
    if st.button("Clear conversation", icon=":material/delete_outline:"):
        st.session_state.messages = []
        st.rerun()

if not st.session_state.messages:
    st.info("Start a conversation by sending a message below.")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("Message AI Chat"):
    if not api_key:
        st.error(
            "The chatbot is not configured yet. Ask the app owner to set "
            "`GEMINI_API_KEY` in the server environment or Streamlit secrets."
        )
    else:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            try:
                client = get_genai_client(api_key)

                with st.spinner("Thinking..."):
                    response = client.models.generate_content(
                        model=MODEL,
                        contents=[
                            {
                                "role": "model" if message["role"] == "assistant" else "user",
                                "parts": [{"text": message["content"]}],
                            }
                            for message in st.session_state.messages
                        ],
                        config=types.GenerateContentConfig(
                            system_instruction=SYSTEM_PROMPT
                        ),
                    )

                answer = response.text
                if not answer:
                    st.error("The model returned an empty response. Please try again.")
                else:
                    st.markdown(answer)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": answer}
                    )
            except errors.APIError as error:
                st.error(f"Gemini request failed: {error}")
            except RuntimeError as error:
                st.error(f"Client error: {error}")