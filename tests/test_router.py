from app.harness.model_router import ModelRouter
from app.models.model_registry import ModelRegistry

from app.models.gemini import GeminiModel
from app.models.base_model import BaseModel

import pytest

class FakeModel(BaseModel):
    def __init__(self,available,name):
        super().__init__(name)
        self.available = available
    
    def generate(self,prompt: str) -> str:
        return f"Hi i'm fake {self.name}"
        
    def is_available(self) -> bool:
        return self.available

# To test the normal routing.
# Example : If gemini is available then call gemini
def test_normal_routing():
    registry = ModelRegistry()
    
    gemini = GeminiModel()
    registry.add("gemini",gemini)
    
    router = ModelRouter(registry)
    
    already_tried = []
    model = router.route("reasoning",already_tried)
    
    assert isinstance(model,GeminiModel), "Not gemini model"

# This is a fallback test.
# If gemini is unavailable then route to the next model
def test_fallback_routing():
    registry = ModelRegistry()
    
    fake_gemini = FakeModel(False,"gemini")
    fake_gpt = FakeModel(True,"gpt")    
    
    registry.add(fake_gemini.name,fake_gemini)
    registry.add(fake_gpt.name,fake_gpt)
        
    router = ModelRouter(registry)
    
    already_tried = []
    model = router.route("reasoning",already_tried)
    
    assert model is fake_gpt, "No model selected"

# When none of the models are available we need to raise the exception
def test_no_model_available():
    registry = ModelRegistry()
    
    fake_gemini = FakeModel(False,"gemini")
    fake_gpt = FakeModel(False,"gpt")    
    
    registry.add(fake_gemini.name,fake_gemini)
    registry.add(fake_gpt.name,fake_gpt)
        
    router = ModelRouter(registry)
    
    already_tried = []
    with pytest.raises(RuntimeError):
        router.route("reasoning",already_tried)
    

def test_unknown_task_type():
    
    registry = ModelRegistry()
      
    router = ModelRouter(registry)
    
    already_tried = []
    with pytest.raises(ValueError):
        router.route("translation",already_tried)

def test_already_tried():
    registry = ModelRegistry()
    
    fake_gemini = FakeModel(True,"gemini")
    fake_gpt = FakeModel(True,"gpt")    
    
    registry.add(fake_gemini.name,fake_gemini)
    registry.add(fake_gpt.name,fake_gpt)
        
    router = ModelRouter(registry)
    
    already_tried = ["gpt"]
    model = router.route("coding",already_tried)
   
    assert model is fake_gemini


def test_complexity_estimation():
    registry = ModelRegistry()
    router = ModelRouter(registry)

    assert router.estimate_complexity("hello") == "low"
    assert router.estimate_complexity(" ".join(["word"] * 20)) == "medium"
    assert router.estimate_complexity(" ".join(["word"] * 50)) == "high"


def test_routing_records_decision():
    registry = ModelRegistry()
    gemini = FakeModel(True, "gemini")
    gpt = FakeModel(True, "gpt")
    registry.add("gemini", gemini)
    registry.add("gpt", gpt)
    router = ModelRouter(registry)

    model = router.route(
        "coding",
        [],
        "Build a complete Python application with tests, documentation, "
        "database integration, API endpoints, error handling, and deployment configuration",
    )

    assert model is gpt
    assert router.last_decision["selected_model"] == "gpt"
    assert router.last_decision["complexity"] in {"medium", "high"}
    assert len(router.route_history) == 1
