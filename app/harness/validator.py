import json
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ValidationResult:
    valid: bool
    errors: tuple[str, ...] = ()
    checks: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        return {
            "valid": self.valid,
            "errors": list(self.errors),
            "checks": list(self.checks),
        }


class Validator:
    placeholders = {
        "...",
        "n/a",
        "none",
        "todo",
        "tbd",
        "response here",
        "no response generated",
    }
    code_request_pattern = re.compile(
        r"\b(?:write|implement|create|build|generate)\b.{0,60}"
        r"\b(?:code|function|class|script|program|module|parser|api|endpoint|query)\b",
        re.IGNORECASE | re.DOTALL,
    )
    code_pattern = re.compile(
        r"```\s*(?:python|py|javascript|js|typescript|ts|java|go|rust|sql|bash)\b|"
        r"^\s*(?:def\s+\w+|class\s+\w+|async\s+def\s+\w+|"
        r"(?:const|let|var)\s+\w+|function\s+\w+|import\s+\w+|"
        r"from\s+\w+|SELECT\b|CREATE\s+TABLE\b)|\bprint\s*\(",
        re.IGNORECASE | re.MULTILINE,
    )
    json_fence_pattern = re.compile(
        r"^\s*```(?:json)?\s*(.*?)\s*```\s*$",
        re.IGNORECASE | re.DOTALL,
    )

    def validate(
        self,
        response,
        task_type: str | None = None,
        task_description: str | None = None,
    ) -> bool:
        return self.check(
            response,
            task_type=task_type,
            task_description=task_description,
        ).valid

    def check(
        self,
        response,
        task_type: str | None = None,
        task_description: str | None = None,
    ) -> ValidationResult:
        errors = []
        checks = []

        if not isinstance(response, str):
            return ValidationResult(
                valid=False,
                errors=("Response must be text",),
                checks=("response_type",),
            )

        content = response.strip()
        checks.append("response_type")
        if not content:
            errors.append("Response is empty")
            return ValidationResult(False, tuple(errors), tuple(checks))
        checks.append("non_empty")

        normalized = re.sub(r"\s+", " ", content).casefold()
        if normalized in self.placeholders or re.fullmatch(
            r"\[(?:insert|your|the)\s+[^\]]+\]",
            normalized,
        ):
            errors.append("Response contains only a placeholder")
        else:
            checks.append("not_placeholder")

        description = task_description or ""
        if re.search(r"\bjson\b", description, re.IGNORECASE):
            json_content = self._extract_json(content)
            try:
                json.loads(json_content)
            except json.JSONDecodeError:
                errors.append("Task requires valid JSON output")
            else:
                checks.append("valid_json")

        if (
            task_type == "coding"
            and self.code_request_pattern.search(description)
            and not self.code_pattern.search(content)
        ):
            errors.append("Task requests code, but the response contains no code")
        elif task_type == "coding":
            checks.append("coding_output")

        return ValidationResult(
            valid=not errors,
            errors=tuple(errors),
            checks=tuple(checks),
        )

    def _extract_json(self, content: str) -> str:
        match = self.json_fence_pattern.fullmatch(content)
        if match:
            return match.group(1)
        return content
