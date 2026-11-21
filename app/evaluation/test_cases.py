EVALUATION_CASES = [
    {
        "id": "coding-python",
        "prompt": "Write a Python function that returns the sum of a list of numbers.",
        "task_type": "coding",
        "expected_terms": ["def", "sum", "python"],
    },
    {
        "id": "reasoning-sky",
        "prompt": "Explain why the sky appears blue.",
        "task_type": "reasoning",
        "expected_terms": ["sky", "blue", "light", "scattering"],
    },
    {
        "id": "data-analysis",
        "prompt": "Analyze this dataset and explain how to identify a trend.",
        "task_type": "data_analysis",
        "expected_terms": ["dataset", "trend", "data", "analysis"],
    },
    {
        "id": "general-harness",
        "prompt": "Describe the purpose of a multi-LLM harness.",
        "task_type": "general",
        "expected_terms": ["multi", "llm", "harness", "models"],
    },
]


def get_evaluation_cases() -> list[dict]:
    return [case.copy() for case in EVALUATION_CASES]