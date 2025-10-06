"""LLM provider adapters for various services."""

import asyncio
import json
from typing import Any
from urllib.request import Request, urlopen


class LMStudioProvider:
    """LLM provider for LMStudio local server."""

    def __init__(
        self,
        base_url: str = "http://localhost:1234",
        timeout: float | None = None,
    ):
        """Initialize the LMStudio provider.

        Args:
            base_url: Base URL for the LMStudio server
            timeout: Request timeout in seconds (default: 60.0)
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout if timeout is not None else 60.0
        self.model = None  # Will auto-detect available model

    async def is_server_available(self) -> bool:
        """Check if the LMStudio server is available.

        Returns:
            True if server is reachable, False otherwise
        """

        def _check_server():
            try:
                # Try the models endpoint to check if server is running
                req = Request(f"{self.base_url}/v1/models")
                req.add_header("Content-Type", "application/json")
                with urlopen(req, timeout=self.timeout) as response:
                    return response.status == 200
            except Exception:
                return False

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _check_server)

    async def get_available_models(self) -> list[dict[str, Any]]:
        """Get list of available models from LMStudio.

        Returns:
            List of model information dictionaries
        """

        def _get_models():
            try:
                req = Request(f"{self.base_url}/v1/models")
                req.add_header("Content-Type", "application/json")
                with urlopen(req, timeout=self.timeout) as response:
                    if response.status == 200:
                        content = response.read().decode()
                        data = json.loads(content)
                        return data.get("data", [])
                return []
            except Exception:
                return []

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _get_models)

    async def _get_model_name(self) -> str:
        """Get the first available model name."""
        if self.model:
            return self.model

        models = await self.get_available_models()
        if models:
            self.model = models[0].get("id", "gpt-3.5-turbo")
            return self.model

        # Fallback to common model name
        return "gpt-3.5-turbo"

    async def generate(self, prompt: str) -> str:
        """Generate a response using LMStudio.

        Args:
            prompt: The prompt to send to the LLM

        Returns:
            Generated text response
        """
        # Get model name first
        model_name = await self._get_model_name()

        def _generate():
            try:
                # Prepare the request payload
                payload = {
                    "model": model_name,
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are a helpful assistant that creates concise, well-structured narratives about daily activities. Format your response in markdown.",
                        },
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.3,
                    "max_tokens": 2000,
                    "stream": False,
                }

                # Make the request
                req = Request(
                    f"{self.base_url}/v1/chat/completions",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )

                with urlopen(req, timeout=self.timeout) as response:
                    if response.status == 200:
                        content = response.read().decode()
                        data = json.loads(content)

                        # Extract the generated text
                        choices = data.get("choices", [])
                        if choices:
                            message = choices[0].get("message", {})
                            return message.get("content", "").strip()

                return "Unable to generate response from LMStudio."

            except Exception as e:
                # Fallback response for when LMStudio is not available
                return f"LMStudio connection failed. Please ensure LMStudio is running on {self.base_url}. Error: {e!s}"

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _generate)
