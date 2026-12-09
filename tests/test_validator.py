from app.harness.validator import Validator

def test_validator():
    validator = Validator()
    
    result = validator.validate("hello world")
    
    assert result is True
    
def test_empty_response():
    validator = Validator()
    
    result = validator.validate("")
    
    assert result is False

def test_whitespace_response():
    validator = Validator()
    
    result = validator.validate("       ")
    
    assert result is False


def test_validator_rejects_non_text_responses_with_reason():
    result = Validator().check(None)

    assert result.valid is False
    assert result.errors == ("Response must be text",)


def test_validator_rejects_placeholder_responses():
    result = Validator().check("[insert answer here]")

    assert result.valid is False
    assert "placeholder" in result.errors[0]


def test_validator_requires_code_for_explicit_code_generation_tasks():
    validator = Validator()

    missing_code = validator.check(
        "You can solve this by iterating over the input.",
        task_type="coding",
        task_description="Write a Python function that sums the values",
    )
    valid_code = validator.check(
        "```python\ndef sum_values(values):\n    return sum(values)\n```",
        task_type="coding",
        task_description="Write a Python function that sums the values",
    )

    assert missing_code.valid is False
    assert missing_code.errors == (
        "Task requests code, but the response contains no code",
    )
    assert valid_code.valid is True
    assert "coding_output" in valid_code.checks


def test_validator_checks_json_when_task_requests_json():
    validator = Validator()

    invalid = validator.check(
        "Here is the result: not json",
        task_description="Return a JSON object with the result",
    )
    valid = validator.check(
        '{"result": 42}',
        task_description="Return a JSON object with the result",
    )

    assert invalid.valid is False
    assert invalid.errors == ("Task requires valid JSON output",)
    assert valid.valid is True
    assert "valid_json" in valid.checks
