import requests
from typing import Any, Dict, Optional


class OllamaClient:
    def __init__(self, base_url: str = "http://localhost:11434", default_model: str = "gemma:2b", timeout_seconds: int = 120) -> None:
        self.base_url = base_url.rstrip("/")
        self.default_model = default_model
        self.timeout_seconds = timeout_seconds

    def generate(self, prompt: str, model: Optional[str] = None, temperature: float = 0.7, max_tokens: int = 512) -> Dict[str, Any]:
        """
        Call Ollama's /api/generate endpoint (non-streaming) and return the final response object.
        """
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": model or self.default_model,
            "prompt": prompt,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            },
            "stream": False
        }
        resp = requests.post(url, json=payload, timeout=self.timeout_seconds)
        resp.raise_for_status()
        return resp.json()
