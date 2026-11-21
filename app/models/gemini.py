import os
from dotenv import load_dotenv
from google import genai

from .base_model import BaseModel

load_dotenv()

class GeminiModel(BaseModel):
    def __init__(self, model: str | None = None):
        super().__init__("gemini")
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.client = genai.Client(api_key=self.api_key) if self.api_key else None
        
    def generate(self, prompt: str) -> str:
        if not self.is_available():
            raise RuntimeError("GEMINI_API_KEY is not configured")

        response = self.client.models.generate_content(
            model=self.model,
            contents = prompt
        )
        return response.text
    
    def is_available(self) -> bool:
        return bool(os.getenv("GEMINI_API_KEY"))