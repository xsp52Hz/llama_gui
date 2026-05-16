"""
OpenAI-compatible HTTP + SSE streaming client.
Communicates with llama-server's /v1/chat/completions endpoint.
"""

import base64
import json
import mimetypes
from typing import Callable


class ChatAPIClient:
    def __init__(self, base_url: str = "http://127.0.0.1:8080", api_key: str = ""):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key

    def chat_completion(
        self,
        messages: list[dict],
        *,
        stream: bool = True,
        temperature: float = 0.7,
        top_p: float = 0.9,
        top_k: int = 40,
        max_tokens: int = 512,
        repeat_penalty: float = 1.1,
        seed: int = -1,
        tools: list[dict] | None = None,
        tool_choice: str = "auto",
        enable_thinking: bool | None = None,
        reasoning_format: str | None = None,
        on_delta: Callable[[dict], None] | None = None,
        on_done: Callable[[dict], None] | None = None,
        on_error: Callable[[str], None] | None = None,
    ) -> dict | None:
        import requests

        body = {
            "messages": messages,
            "stream": stream,
            "temperature": temperature,
            "top_p": top_p,
            "top_k": top_k,
            "max_tokens": max_tokens,
            "repeat_penalty": repeat_penalty,
        }

        if seed >= 0:
            body["seed"] = seed

        if reasoning_format:
            body["reasoning_format"] = reasoning_format

        if enable_thinking is not None:
            if "chat_template_kwargs" not in body:
                body["chat_template_kwargs"] = {}
            body["chat_template_kwargs"]["enable_thinking"] = enable_thinking

        if tools:
            body["tools"] = tools
            body["tool_choice"] = tool_choice

        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        try:
            resp = requests.post(
                f"{self.base_url}/v1/chat/completions",
                json=body,
                headers=headers,
                stream=stream,
                timeout=(10, 300),
            )
            resp.raise_for_status()
        except requests.exceptions.ConnectionError:
            if on_error:
                on_error("Cannot connect to server. Is it running?")
            return None
        except requests.exceptions.HTTPError as e:
            if on_error:
                detail = ""
                try:
                    detail = e.response.text[:500]
                except Exception:
                    pass
                on_error(f"Server error {e.response.status_code}: {detail}")
            return None

        if not stream:
            return resp.json()

        # Parse SSE stream with explicit UTF-8 decoding
        final = {}
        for raw_line in resp.iter_lines(decode_unicode=False):
            if raw_line is None:
                continue
            try:
                line = raw_line.decode("utf-8")
            except UnicodeDecodeError:
                continue
            if not line.startswith("data: "):
                continue
            data_str = line[6:]
            if data_str.strip() == "[DONE]":
                break
            try:
                chunk = json.loads(data_str)
            except json.JSONDecodeError:
                continue

            choices = chunk.get("choices", [])
            if not choices:
                continue

            delta = choices[0].get("delta", {})
            finish = choices[0].get("finish_reason")

            if on_delta and delta:
                on_delta(delta)

            if finish:
                final = {
                    "finish_reason": finish,
                    "message": delta,
                }
                if on_done:
                    on_done(final)

        return final

    # ── model management ────────────────────────────────────────

    def list_models(self, on_error: Callable[[str], None] | None = None) -> dict | None:
        import requests
        headers = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        try:
            resp = requests.get(
                f"{self.base_url}/v1/models",
                headers=headers,
                timeout=10,
            )
            resp.raise_for_status()
            return resp.json()
        except requests.exceptions.ConnectionError:
            if on_error:
                on_error("Cannot connect to server. Is it running?")
            return None
        except requests.exceptions.HTTPError as e:
            if on_error:
                detail = ""
                try:
                    detail = e.response.text[:500]
                except Exception:
                    pass
                on_error(f"Server error {e.response.status_code}: {detail}")
            return None

    def load_model(self, model_name: str,
                   on_error: Callable[[str], None] | None = None) -> dict | None:
        import requests
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        try:
            resp = requests.post(
                f"{self.base_url}/models/load",
                json={"model": model_name},
                headers=headers,
                timeout=(10, 60),
            )
            resp.raise_for_status()
            return resp.json()
        except requests.exceptions.ConnectionError:
            if on_error:
                on_error("Cannot connect to server. Is it running?")
            return None
        except requests.exceptions.HTTPError as e:
            if on_error:
                detail = ""
                try:
                    detail = e.response.text[:500]
                except Exception:
                    pass
                on_error(f"Load failed: {detail}")
            return None

    def unload_model(self, model_name: str,
                     on_error: Callable[[str], None] | None = None) -> dict | None:
        import requests
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        try:
            resp = requests.post(
                f"{self.base_url}/models/unload",
                json={"model": model_name},
                headers=headers,
                timeout=10,
            )
            resp.raise_for_status()
            return resp.json()
        except requests.exceptions.ConnectionError:
            if on_error:
                on_error("Cannot connect to server. Is it running?")
            return None
        except requests.exceptions.HTTPError as e:
            if on_error:
                detail = ""
                try:
                    detail = e.response.text[:500]
                except Exception:
                    pass
                on_error(f"Unload failed: {detail}")
            return None

    # ── image helpers ───────────────────────────────────────────

    @staticmethod
    def encode_image_to_data_uri(image_path: str) -> str:
        mime, _ = mimetypes.guess_type(image_path)
        if not mime:
            mime = "image/png"
        with open(image_path, "rb") as f:
            data = base64.b64encode(f.read()).decode("ascii")
        return f"data:{mime};base64,{data}"

    @staticmethod
    def build_messages_with_images(
        system_prompt: str,
        user_text: str,
        image_paths: list[str] | None = None,
        history: list[dict] | None = None,
    ) -> list[dict]:
        messages = []
        if history:
            messages.extend(history)
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        content: list[dict] = []
        if image_paths:
            for path in image_paths:
                uri = ChatAPIClient.encode_image_to_data_uri(path)
                content.append({
                    "type": "image_url",
                    "image_url": {"url": uri},
                })
        content.append({"type": "text", "text": user_text})

        messages.append({"role": "user", "content": content})
        return messages
