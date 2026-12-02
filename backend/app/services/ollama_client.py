from typing import Any

import httpx


class OllamaClient:
    def __init__(self, base_url: str, model: str, timeout_seconds: float) -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout_seconds = timeout_seconds

    def reachable(self) -> bool:
        try:
            response = httpx.get(
                f"{self._base_url}/api/tags",
                timeout=self._timeout_seconds,
            )
            return response.status_code == 200
        except httpx.HTTPError:
            return False

    def generate_json(self, prompt: str) -> dict[str, Any]:
        payload = {
            "model": self._model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
        }
        try:
            response = httpx.post(
                f"{self._base_url}/api/generate",
                json=payload,
                timeout=self._timeout_seconds,
            )
            response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise RuntimeError("ollama request timed out") from exc
        except httpx.HTTPError as exc:
            raise RuntimeError("ollama request failed") from exc

        body = response.json()
        raw_response = body.get("response")
        if not isinstance(raw_response, str) or not raw_response.strip():
            raise ValueError("ollama returned empty response")

        try:
            return httpx.Response(200, text=raw_response).json()
        except ValueError as exc:
            raise ValueError("ollama response is not valid JSON") from exc
