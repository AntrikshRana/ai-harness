from app.models.base_model import BaseModel

class TaskPlanner:
    def __init__(self,model):
        self.model = model
        self.task_types = ['coding','reasoning','data_analysis','general']
        
    def plan(self,prompt):
        if getattr(self.model, "is_available", lambda: True)():
            try:
                return self._plan_with_model(prompt)
            except ValueError:
                raise
            except Exception:
                pass
        return self._plan_heuristically(prompt)

    def _plan_with_model(self, prompt):
        instruction = f"""
        Classify the following user request into exactly one of:
        reasoning, coding, data_analysis, general.
        
        Return only task type
        
        {prompt}
        """
        response = self.model.generate(instruction).strip().lower()
        
        if response in self.task_types:
            return response
        raise ValueError(f"Invalid task type: {response}")

    def _plan_heuristically(self, prompt):
        text = prompt.lower()
        coding_terms = (
            "code", "python", "javascript", "java", "algorithm", "function",
            "debug", "program", "api", "sql", "git", "class ",
        )
        data_terms = (
            "dataset", "csv", "data", "anomaly", "anomalies", "chart",
            "plot", "analysis", "statistics", "trend", "visual",
        )
        reasoning_terms = (
            "why", "because", "reason", "explain", "compare", "analyze",
            "evaluate", "proof", "solve",
        )

        if any(term in text for term in coding_terms):
            return "coding"
        if any(term in text for term in data_terms):
            return "data_analysis"
        if any(term in text for term in reasoning_terms):
            return "reasoning"
        return "general"
