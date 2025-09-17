import os
import re
import json
from typing import Any, Dict, List

from flask import Flask, jsonify, request, send_from_directory
from dotenv import load_dotenv

from ollama_client import OllamaClient
import yaml


load_dotenv()


def load_guardrails(config_path: str) -> Dict[str, Any]:
    if not os.path.exists(config_path):
        # Default minimal guardrails if config is missing
        return {
            "max_prompt_chars": 4000,
            "banned_words": [],
            "model_allowlist": [],
        }
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


GUARDRAILS_PATH = os.environ.get("GUARDRAILS_CONFIG", os.path.join(os.path.dirname(__file__), "guardrails.yaml"))
GUARDRAILS = load_guardrails(GUARDRAILS_PATH)


def validate_request(data: Dict[str, Any]) -> List[str]:
    errors: List[str] = []

    prompt = data.get("prompt")
    model = data.get("model")

    if not isinstance(prompt, str) or not prompt.strip():
        errors.append("'prompt' must be a non-empty string")

    max_chars = GUARDRAILS.get("max_prompt_chars")
    if isinstance(max_chars, int) and isinstance(prompt, str) and len(prompt) > max_chars:
        errors.append(f"prompt exceeds max length of {max_chars} characters")

    banned_words = GUARDRAILS.get("banned_words") or []
    if isinstance(prompt, str) and banned_words:
        lowered = prompt.lower()
        for word in banned_words:
            try:
                pattern = re.compile(word, re.IGNORECASE)
                if pattern.search(prompt):
                    errors.append(f"prompt contains banned pattern: {word}")
            except re.error:
                # Fallback to simple containment if invalid regex
                if str(word).lower() in lowered:
                    errors.append(f"prompt contains banned word: {word}")

    allowlist = GUARDRAILS.get("model_allowlist") or []
    if allowlist:
        if not model:
            # If client didn't specify, we will use default model; check that default is allowed
            default_model = os.environ.get("DEFAULT_MODEL", "gemma:2b")
            if default_model not in allowlist:
                errors.append("default model is not in allowlist")
        elif model not in allowlist:
            errors.append("specified model is not in allowlist")

    return errors


def create_app() -> Flask:
    app = Flask(__name__, static_folder="static", static_url_path="/static")

    base_url = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    default_model = os.environ.get("DEFAULT_MODEL", "gemma:2b")
    timeout_seconds = int(os.environ.get("TIMEOUT_SECONDS", "120"))

    client = OllamaClient(base_url=base_url, default_model=default_model, timeout_seconds=timeout_seconds)

    @app.get("/")
    def index() -> Any:
        # Serve the static index.html
        return send_from_directory(app.static_folder, "index.html")

    @app.post("/api/generate")
    def generate() -> Any:
        try:
            data = request.get_json(silent=True) or {}
        except Exception:
            return jsonify({"error": "Invalid JSON"}), 400

        errors = validate_request(data)
        if errors:
            return jsonify({"error": "; ".join(errors)}), 400

        prompt: str = data.get("prompt")
        model: str = data.get("model") or None
        temperature = data.get("temperature")
        max_tokens = data.get("max_tokens")

        try:
            response = client.generate(
                prompt=prompt,
                model=model,
                temperature=float(temperature) if temperature is not None else 0.7,
                max_tokens=int(max_tokens) if max_tokens is not None else 512,
            )
        except Exception as e:
            return jsonify({"error": str(e)}), 502

        # Normalize Ollama response to a simple schema
        return jsonify({
            "model": response.get("model"),
            "created_at": response.get("created_at"),
            "response": response.get("response"),
            "done": response.get("done", True),
            "total_duration": response.get("total_duration"),
        })

    @app.get("/healthz")
    def healthz() -> Any:
        return jsonify({"status": "ok"})

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    app.run(host="0.0.0.0", port=port)


