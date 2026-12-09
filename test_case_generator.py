
import json
import re

from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage

from prompts import SYSTEM_PROMPT


MODEL_NAME = "llama3.2:3b"

REQUIRED_FIELDS = [
    "scenario_type",
    "title",
    "preconditions",
    "steps",
    "test_data",
    "expected_result",
    "priority",
]

ALLOWED_SCENARIOS = {"Positive", "Negative", "Edge Case"}
ALLOWED_PRIORITIES = {"High", "Medium", "Low"}


class TestCaseGenerationError(Exception):
    """Raised when the AI cannot produce valid test cases."""


def _parse_json(response_text):
    """Parse JSON, including responses surrounded by code fences."""
    text = response_text.strip()

    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Attempt to recover the main JSON object.
        start = text.find("{")
        end = text.rfind("}")

        if start >= 0 and end > start:
            try:
                return json.loads(text[start:end + 1])
            except json.JSONDecodeError as exc:
                raise TestCaseGenerationError(
                    "The AI returned invalid JSON. Please try again."
                ) from exc

        raise TestCaseGenerationError(
            "The AI response did not contain valid JSON."
        )


def validate_response(data):
    """Validate model output before it reaches the interface."""
    if not isinstance(data, dict):
        raise TestCaseGenerationError(
            "The AI response must be a JSON object."
        )

    summary = data.get("feature_summary", "")
    assumptions = data.get("assumptions", [])
    clarification_needed = data.get("clarification_needed", False)
    clarification_message = data.get("clarification_message", "")
    cases = data.get("test_cases", [])

    if not isinstance(summary, str):
        raise TestCaseGenerationError("Invalid feature summary.")

    if not isinstance(assumptions, list) or not all(
        isinstance(item, str) for item in assumptions
    ):
        raise TestCaseGenerationError("Invalid assumptions format.")

    if not isinstance(clarification_needed, bool):
        raise TestCaseGenerationError(
            "Invalid clarification status."
        )

    if not isinstance(clarification_message, str):
        raise TestCaseGenerationError(
            "Invalid clarification message."
        )

    if not isinstance(cases, list):
        raise TestCaseGenerationError(
            "The test_cases field must be a list."
        )

    if clarification_needed:
        return {
            "feature_summary": summary,
            "assumptions": assumptions,
            "clarification_needed": True,
            "clarification_message": clarification_message,
            "test_cases": [],
        }

    if not cases:
        raise TestCaseGenerationError(
            "No test cases were generated. Please clarify the requirement."
        )

    validated_cases = []

    for index, case in enumerate(cases, start=1):
        if not isinstance(case, dict):
            raise TestCaseGenerationError(
                f"Test case {index} is not a valid object."
            )

        missing = [
            field for field in REQUIRED_FIELDS
            if field not in case
        ]

        if missing:
            raise TestCaseGenerationError(
                f"Test case {index} is missing: {', '.join(missing)}"
            )

        scenario = case["scenario_type"]
        priority = case["priority"]

        if scenario not in ALLOWED_SCENARIOS:
            raise TestCaseGenerationError(
                f"Test case {index} has an unsupported scenario type."
            )

        if priority not in ALLOWED_PRIORITIES:
            raise TestCaseGenerationError(
                f"Test case {index} has an unsupported priority."
            )

        for field in [
            "title",
            "preconditions",
            "test_data",
            "expected_result",
        ]:
            if not isinstance(case[field], str) or not case[field].strip():
                raise TestCaseGenerationError(
                    f"Test case {index} has an empty or invalid {field}."
                )

        steps = case["steps"]

        if isinstance(steps, str):
            steps = [steps]

        if (
            not isinstance(steps, list)
            or not steps
            or not all(isinstance(step, str) and step.strip()
                       for step in steps)
        ):
            raise TestCaseGenerationError(
                f"Test case {index} has invalid test steps."
            )

        validated_cases.append({
            "scenario_type": scenario,
            "title": case["title"].strip(),
            "preconditions": case["preconditions"].strip(),
            "steps": steps,
            "test_data": case["test_data"].strip(),
            "expected_result": case["expected_result"].strip(),
            "priority": priority,
        })

    return {
        "feature_summary": summary,
        "assumptions": assumptions,
        "clarification_needed": False,
        "clarification_message": clarification_message,
        "test_cases": validated_cases,
    }


def generate_test_cases(requirement, analysis):
    """Invoke the local model and return validated test cases."""

    if not requirement or not requirement.strip():
        raise ValueError("Please enter a software requirement.")

    user_prompt = f"""
Software requirement:
{requirement}

Agent analysis:
{json.dumps(analysis, ensure_ascii=False)}

Generate test cases based only on the supplied requirement.
Return the exact JSON structure specified in the system prompt.
"""

    try:
        model = ChatOllama(
            model=MODEL_NAME,
            temperature=0.1,
            format="json",
            num_predict=700,
            keep_alive="10m",
        )

        response = model.invoke([
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=user_prompt),
        ])

        result = json.loads(response.content)

        return validate_response(result)

    except ValueError:
        raise

    except Exception as e:
        raise RuntimeError(
            f"Failed to generate test cases: {e}"
        ) from e
