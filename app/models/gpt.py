import os

from dotenv import load_dotenv
from openai import OpenAI

from .base_model import BaseModel

load_dotenv()


class GPTModel(BaseModel):
    def __init__(self, model: str | None = None):
        super().__init__("gpt")
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.client = OpenAI(api_key=self.api_key) if self.api_key else None

    def generate(self, prompt: str) -> str:
        if not self.is_available():
            raise RuntimeError("OPENAI_API_KEY is not configured")

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content.strip()

    def is_available(self) -> bool:
        return bool(os.getenv("OPENAI_API_KEY"))