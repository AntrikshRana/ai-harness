import os

from dotenv import load_dotenv
from openai import OpenAI

from .base_model import BaseModel

load_dotenv()


class QwenModel(BaseModel):
    def __init__(self, model: str | None = None):
        super().__init__("qwen")
        self.model = model or os.getenv("QWEN_MODEL", "qwen-plus")
        self.api_key = os.getenv("DASHSCOPE_API_KEY") or os.getenv("QWEN_API_KEY")
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=os.getenv(
                "DASHSCOPE_BASE_URL",
                "https://dashscope.aliyuncs.com/compatible-mode/v1",
            ),
        ) if self.api_key else None

    def generate(self, prompt: str) -> str:
        if not self.is_available():
            raise RuntimeError("DASHSCOPE_API_KEY or QWEN_API_KEY is not configured")

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content.strip()

    def is_available(self) -> bool:
        return bool(os.getenv("DASHSCOPE_API_KEY") or os.getenv("QWEN_API_KEY"))