# Echo: a Gemini voice chatbot for Streamlit

A responsive chatbot with a custom HTML interface, voice input (speak your message),
voice output (replies read aloud), light and dark themes, and a secret Gemini API key
that never reaches the browser.

![Echo chatbot in action](docs/screenshot-chat-2.png)

```
echo-gemini-chatbot/
├── app.py                       # Streamlit backend: secrets + Gemini calls
├── components/chat_ui/index.html  # The HTML/CSS/JS front end
├── requirements.txt
├── .gitignore                   # keeps secrets.toml out of GitHub
├── .streamlit/
│   ├── config.toml
│   └── secrets.toml.example     # copy to secrets.toml and add your key
└── .vscode/launch.json          # press F5 in VS Code to run
```

## 1. Run it locally in VS Code

1. Open the folder in VS Code (File > Open Folder).
2. Open a terminal (Ctrl+`) and create a virtual environment:
   ```
   python -m venv .venv
   .venv\Scripts\activate        # Windows
   source .venv/bin/activate     # macOS / Linux
   pip install -r requirements.txt
   ```
3. Get a free key at https://aistudio.google.com/apikey
4. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and paste your key.
5. Run:
   ```
   streamlit run app.py
   ```
   (or press F5 in VS Code and choose "Streamlit: Echo")

## 2. Voice features

- Tap the mic (or press Alt+M), speak, and your message is sent automatically.
  Turn that off in Settings if you prefer to review it first.
- Voice commands (English): "send", "new chat", "stop", "read that again", "cancel".
- Turn on the speaker icon to have every reply read aloud, or tap Listen under any reply.
- Pick your voice language (English India, Hindi, Marathi and more) in Settings.
- Voice input works in Chrome, Edge and Safari, on localhost or HTTPS (Streamlit Cloud is HTTPS).
  Firefox doesn't support speech recognition; typing still works.
- The first time, the browser asks for microphone permission. Choose Allow.

## 3. Deploy on Streamlit Community Cloud

1. Create a GitHub repository and push this folder. Check that `.streamlit/secrets.toml`
   is NOT in the repo (the `.gitignore` already excludes it).
2. Go to https://share.streamlit.io and sign in with GitHub.
3. Click Create app, pick your repository and branch, and set the main file to `app.py`.
4. Open Advanced settings > Secrets and paste:
   ```
   GEMINI_API_KEY = "your-real-key"
   APP_PASSWORD = "optional-passcode"
   ```
5. Click Deploy.

## 4. Keep it safe

- The key lives only on the server (secrets.toml locally, Secrets on Streamlit Cloud).
- Anyone who can open your app uses YOUR Gemini quota. Either set the app to private
  (restrict viewers in the app's sharing settings) or set `APP_PASSWORD` in secrets.
- If a key ever leaks, delete it in Google AI Studio and create a new one.

## 5. Customize

- Models: edit the `MODELS` list at the top of `app.py`, or type any model name under
  Settings > Model > Custom. Google renames models over time.
- Personality: use Settings > Custom instructions, or edit `BASE_SYSTEM_PROMPT` in `app.py`.
- Look and feel: colors are CSS variables at the top of `components/chat_ui/index.html`.

## Troubleshooting

- "Almost there" screen: the key isn't found. Check the secrets file name and spelling.
- "Gemini doesn't know that model name": choose another model in Settings.
- Mic does nothing: allow microphone access in the browser's site settings.
- Reply never arrives: check the terminal for errors and confirm your key and quota.
