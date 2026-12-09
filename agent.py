
import re


def analyze_requirement(requirement):
    """Identify the feature and choose relevant scenario categories."""
    if not requirement or not requirement.strip():
        raise ValueError("Please enter a software requirement.")

    text = requirement.strip()
    lower_text = text.lower()

    if len(text) < 12:
        return {
            "is_clear": False,
            "feature": "Unclear",
            "scenario_categories": [],
            "reason": (
                "Please describe the feature and its expected behavior "
                "in more detail."
            ),
        }

    if re.fullmatch(r"[\W_]+", text):
        return {
            "is_clear": False,
            "feature": "Unclear",
            "scenario_categories": [],
            "reason": "The requirement must contain meaningful text.",
        }

    feature_keywords = {
        "Registration": [
            "register", "registration", "sign up", "signup",
            "create account", "create an account",
        ],
        "Login": [
            "login", "log in", "sign in", "signin",
            "authenticate", "authentication",
        ],
        "Password": [
            "password", "reset password", "change password",
            "forgot password",
        ],
        "Payment": [
            "payment", "checkout", "pay ", "transaction",
        ],
        "Search": [
            "search", "filter", "find products",
        ],
        "File Upload": [
            "upload", "file attachment", "upload a file",
        ],
        "Form": [
            "form", "submit details", "input field",
        ],
    }

    detected_features = []

    for feature, keywords in feature_keywords.items():
        if any(keyword in lower_text for keyword in keywords):
            detected_features.append(feature)

    feature = (
        ", ".join(detected_features)
        if detected_features
        else "General software feature"
    )

    categories = ["Positive", "Negative", "Edge Case"]

    # Keep the workflow focused when the user requests specific scenarios.
    if "positive" in lower_text and "negative" not in lower_text:
        categories = ["Positive"]
    elif "negative" in lower_text and "positive" not in lower_text:
        categories = ["Negative"]
    elif any(term in lower_text for term in [
        "edge case", "edge cases", "boundary", "boundary cases"
    ]) and not any(term in lower_text for term in [
        "positive", "negative"
    ]):
        categories = ["Edge Case"]

    return {
        "is_clear": True,
        "feature": feature,
        "scenario_categories": categories,
        "reason": (
            "Requirement analyzed. The selected scenario categories "
            "will guide test case generation."
        ),
    }
