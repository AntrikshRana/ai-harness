class ModelRouter:
    def __init__(self, registry):
        self.task_type = {
            "reasoning" : ["gemini","gpt"],
            "coding" : ["gpt","gemini"],
            "data_analysis" : ["qwen","gemini","gpt"],
            "general": ["gemini","gpt","qwen"],
        }
        self.registry = registry
        self.capabilities = {
            "gemini": {
                "reasoning": 0.95, "coding": 0.75, "data_analysis": 0.75,
                "general": 0.95, "latency": 0.70, "cost": 0.75,
                "context_window": 1000000, "reliability": 0.90,
            },
            "gpt": {
                "reasoning": 0.90, "coding": 0.95, "data_analysis": 0.80,
                "general": 0.90, "latency": 0.80, "cost": 0.85,
                "context_window": 128000, "reliability": 0.92,
            },
            "qwen": {
                "reasoning": 0.80, "coding": 0.85, "data_analysis": 0.95,
                "general": 0.80, "latency": 0.85, "cost": 0.95,
                "context_window": 128000, "reliability": 0.88,
            },
        }
        self.route_history = []
        self.last_decision = None

    def estimate_complexity(self, prompt: str) -> str:
        if not prompt:
            return "low"
        words = len(prompt.split())
        if words >= 40:
            return "high"
        if words >= 15:
            return "medium"
        return "low"

    def score_model(self, model_name: str, task_type: str, prompt: str) -> float:
        profile = self.capabilities.get(model_name)
        if not profile:
            return 0.0

        complexity = self.estimate_complexity(prompt)
        complexity_bonus = 0.10 if complexity == "high" else 0.0
        return (
            profile.get(task_type, 0.70) * 0.55
            + profile["latency"] * 0.15
            + profile["cost"] * 0.15
            + profile["reliability"] * 0.15
            + complexity_bonus
        )

    def route(self, task_type, already_tried, prompt: str = ""):
        if task_type not in self.task_type:
            raise ValueError(f"Unknown task type: {task_type}")

        candidates = []
        for model_name in self.task_type[task_type]:
            if model_name in already_tried:
                continue
            try:
                model = self.registry.get(model_name)
            except KeyError:
                continue
            if model.is_available():
                candidates.append((
                    self.score_model(model_name, task_type, prompt),
                    model_name,
                    model,
                ))

        if not candidates:
            raise RuntimeError("No model available")

        candidates.sort(key=lambda item: item[0], reverse=True)
        score, model_name, model = candidates[0]
        self.last_decision = {
            "task_type": task_type,
            "complexity": self.estimate_complexity(prompt),
            "selected_model": model_name,
            "score": round(score, 4),
            "fallback_models": [
                name for _, name, _ in candidates[1:]
            ],
            "reason": "Available model with the highest weighted capability score",
        }
        self.route_history.append(self.last_decision)
        return model

    def get_routing_history(self) -> list[dict]:
        return list(self.route_history)
        raise RuntimeError("No model available")
