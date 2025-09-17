## LLM Guardrails with Ollama

A minimal Flask app that wraps an Ollama model behind a simple HTTP API and static UI with lightweight guardrails (prompt length, banned words, and model allowlist).

### Features
- **/api/generate**: Calls Ollama's non-streaming `generate` API
- **Guardrails**: Enforced via `guardrails.yaml`
- **Static UI**: `static/index.html` for quick manual testing
- **Health check**: `/healthz`

### Requirements
- Python 3.10+
- An Ollama server running locally or remotely

### Quick Start
1) Clone and enter the project directory
2) Create a virtual environment and install dependencies
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
3) Ensure Ollama is running and has your models pulled. Example:
```bash
ollama pull gemma:2b
ollama pull llama3:8b
```
4) (Optional) Configure environment variables
```bash
cp .env.example .env
# edit .env to your needs
```
5) Start the server
```bash
python app.py
# The server listens on http://localhost:8000
```
6) Open the UI
```text
http://localhost:8000
```

### API
#### POST /api/generate
Request body:
```json
{
  "prompt": "Explain reinforcement learning simply",
  "model": "gemma:2b",           // optional, defaults to env DEFAULT_MODEL
  "temperature": 0.7,             // optional (float)
  "max_tokens": 512               // optional (int)
}
```
Successful response:
```json
{
  "model": "gemma:2b",
  "created_at": "2025-09-17T00:00:00Z",
  "response": "...model output...",
  "done": true,
  "total_duration": 1234567
}
```
Error response (guardrails or upstream issues):
```json
{ "error": "message" }
```

Curl example:
```bash
curl -sS -X POST http://localhost:8000/api/generate \
  -H 'Content-Type: application/json' \
  -d '{
    "prompt": "Write a haiku about autumn.",
    "model": "gemma:2b",
    "temperature": 0.7,
    "max_tokens": 128
  }' | jq
```

### Guardrails
Guardrails are configured in `guardrails.yaml`:
```yaml
max_prompt_chars: 2000
banned_words:
  - "(?i)api\\s*key"
  - "social\\s*security\\s*number"
  - "password"
model_allowlist:
  - "gemma:2b"
  - "llama3:8b"
```
- **max_prompt_chars**: Rejects prompts exceeding this character length
- **banned_words**: List of case-insensitive regex patterns or plain strings
- **model_allowlist**: Restricts models to the listed identifiers

Override file path via env var `GUARDRAILS_CONFIG`.

### Environment Variables
These can be placed in `.env` and are auto-loaded:
- `OLLAMA_BASE_URL` (default: `http://localhost:11434`)
- `DEFAULT_MODEL` (default: `gemma:2b`)
- `TIMEOUT_SECONDS` (default: `120`)
- `GUARDRAILS_CONFIG` (default: `./guardrails.yaml`)
- `PORT` (default: `8000`)

### Project Structure
```text
.
├── app.py                  # Flask app with endpoints and guardrails
├── ollama_client.py        # Thin client for Ollama generate API
├── guardrails.yaml         # Guardrails configuration
├── requirements.txt        # Python dependencies
└── static/
    └── index.html          # Minimal UI for testing
```

### Troubleshooting
- Ensure Ollama is running and the model exists (e.g., `ollama list`).
- If you enabled a `model_allowlist`, make sure `DEFAULT_MODEL` or the request's `model` is included.
- Increase `TIMEOUT_SECONDS` for large generations.
- Check server logs for upstream errors (HTTP 502 indicates upstream failure from Ollama or connection issues).

### License
MIT (or your preferred license)


