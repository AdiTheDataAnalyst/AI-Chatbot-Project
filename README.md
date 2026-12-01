# AI Chat

A Streamlit chatbot powered by Google's Gemini API, with session-based conversation history.

## Run locally

1. Install Python 3.10 or later.
2. Install the dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Create a Gemini API key in [Google AI Studio](https://aistudio.google.com/api-keys).
4. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and replace the placeholder with your key:

   ```toml
   GEMINI_API_KEY = "your-gemini-api-key"
   ```

5. Start the app:

   ```powershell
   streamlit run app.py
   ```

The app reads the key on the server and does not show it to chat users. The local secrets file is excluded from version control. For hosting, configure `GEMINI_API_KEY` in the host's environment or Streamlit secrets settings.

The app uses the `gemini-3.5-flash-lite` model. API usage is subject to Google's current model availability, rate limits, and pricing. Conversation history is kept in Streamlit session state and cleared when you clear it or end the session.
