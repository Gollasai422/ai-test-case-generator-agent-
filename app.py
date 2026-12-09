
import pandas as pd
import streamlit as st

from agent import analyze_requirement
from test_case_generator import (
    generate_test_cases,
    TestCaseGenerationError,
)
from database import init_db, save_test_cases, get_history, get_saved_run
from export_utils import create_export_dataframe, export_csv


st.set_page_config(
    page_title="AI Test Case Generator Agent",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()

st.markdown("""
<style>
    .stApp {
        background: linear-gradient(135deg, #f5f7ff 0%, #f8fafc 100%);
    }
    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1450px;
    }
    .hero {
        padding: 2rem;
        border-radius: 20px;
        color: white;
        background: linear-gradient(120deg, #312e81, #4f46e5, #0f766e);
        margin-bottom: 1.5rem;
        box-shadow: 0 10px 30px rgba(49, 46, 129, 0.16);
    }
    .hero h1 {
        color: white;
        font-size: 2.25rem;
        margin-bottom: .5rem;
    }
    .hero p {
        color: #eef2ff;
        font-size: 1.05rem;
    }
    div[data-testid="stMetric"] {
        background: white;
        border: 1px solid #e2e8f0;
        padding: 1rem;
        border-radius: 14px;
        box-shadow: 0 4px 15px rgba(15, 23, 42, .04);
    }
    div.stButton > button[kind="primary"] {
        background: #4f46e5;
        border: none;
        color: white;
        border-radius: 10px;
        min-height: 2.8rem;
        font-weight: 600;
    }
    div.stButton > button[kind="primary"]:hover {
        background: #3730a3;
        color: white;
    }
    .section-heading {
        color: #312e81;
        font-size: 1.35rem;
        font-weight: 700;
        margin: 1rem 0;
    }
    .helper {
        color: #475569;
        font-size: .95rem;
    }

/* Improve text visibility across the dashboard */
body, .stApp, [data-testid="stAppViewContainer"] {
    color: #111827 !important;
}

.stApp p,
.stApp label,
.stApp .stMarkdown,
.stApp .stCaption,
.stApp [data-testid="stCaptionContainer"],
.stApp [data-testid="stWidgetLabel"] {
    color: #1F2937 !important;
}

.stApp input,
.stApp textarea,
.stApp [data-baseweb="select"] {
    color: #111827 !important;
    background-color: #FFFFFF !important;
}

.stApp [data-testid="stDataEditor"] {
    background-color: #FFFFFF !important;
    color: #111827 !important;
    border: 1px solid #CBD5E1;
    border-radius: 10px;
}

.stApp [data-testid="stDataEditor"] * {
    color: #111827;
}

.stApp [data-testid="stMetricLabel"] {
    color: #374151 !important;
}

.stApp [data-testid="stMetricValue"] {
    color: #111827 !important;
}

.stApp [data-testid="stExpander"] {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)


def prepare_cases(cases):
    """Assign stable case IDs to generated cases."""
    prepared = []

    for index, case in enumerate(cases, start=1):
        item = dict(case)
        item["case_id"] = f"TC-{index:03d}"

        steps = item.get("steps", [])
        if isinstance(steps, str):
            steps = [step.strip() for step in steps.splitlines()
                     if step.strip()]

        item["steps"] = steps
        prepared.append(item)

    return prepared


def cases_to_dataframe(cases):
    """Convert cases into an editable table."""
    rows = []

    for case in cases:
        item = dict(case)
        steps = item.get("steps", [])

        if isinstance(steps, list):
            item["steps"] = "\n".join(steps)

        rows.append(item)

    columns = [
        "case_id",
        "scenario_type",
        "title",
        "preconditions",
        "steps",
        "test_data",
        "expected_result",
        "priority",
    ]

    return pd.DataFrame(rows, columns=columns)


def dataframe_to_cases(dataframe):
    """Convert edited table rows back into validated app data."""
    cases = []

    for row in dataframe.to_dict(orient="records"):
        steps_value = str(row.get("steps", "")).strip()
        steps = [
            step.strip()
            for step in steps_value.splitlines()
            if step.strip()
        ]

        cases.append({
            "case_id": str(row["case_id"]),
            "scenario_type": str(row["scenario_type"]),
            "title": str(row["title"]).strip(),
            "preconditions": str(row["preconditions"]).strip(),
            "steps": steps,
            "test_data": str(row["test_data"]).strip(),
            "expected_result": str(row["expected_result"]).strip(),
            "priority": str(row["priority"]),
        })

    return cases


def validate_edited_cases(cases):
    """Check edited rows before saving or exporting."""
    allowed_scenarios = {"Positive", "Negative", "Edge Case"}
    allowed_priorities = {"High", "Medium", "Low"}

    for index, case in enumerate(cases, start=1):
        for field in [
            "case_id", "title", "preconditions", "steps",
            "test_data", "expected_result",
        ]:
            value = case.get(field)

            if not value or (
                isinstance(value, str) and not value.strip()
            ):
                raise ValueError(
                    f"Test case {index}: {field} cannot be empty."
                )

        if case["scenario_type"] not in allowed_scenarios:
            raise ValueError(
                f"Test case {index}: select a valid scenario type."
            )

        if case["priority"] not in allowed_priorities:
            raise ValueError(
                f"Test case {index}: select a valid priority."
            )

    return cases


if "requirement" not in st.session_state:
    st.session_state.requirement = ""

if "cases" not in st.session_state:
    st.session_state.cases = []

if "feature_summary" not in st.session_state:
    st.session_state.feature_summary = ""

if "assumptions" not in st.session_state:
    st.session_state.assumptions = []

if "analysis" not in st.session_state:
    st.session_state.analysis = None

if "last_run_id" not in st.session_state:
    st.session_state.last_run_id = None


with st.sidebar:
    st.title("🧪 Test Case Agent")
    st.caption("AI-powered manual testing assistant")
    st.divider()

    st.subheader("Navigation")
    st.write("🏠 Generate test cases")
    st.write("📋 Review and edit results")
    st.write("🗂️ Saved history")
    st.write("📥 Export to CSV")

    st.divider()
    st.subheader("Local AI")
    st.success("Ollama · llama3.2:3b")
    st.caption("Generated locally through LangChain.")

    st.divider()
    st.subheader("Saved history")

    history = get_history()

    if history:
        history_options = {
            f"#{item['id']} · {item['created_at']} · "
            f"{item['requirement'][:45]}": item["id"]
            for item in history
        }

        selected_history = st.selectbox(
            "Choose a saved run",
            options=list(history_options.keys()),
        )

        if st.button("Load selected history", use_container_width=True):
            saved = get_saved_run(history_options[selected_history])

            if saved:
                st.session_state.requirement = saved["requirement"]
                st.session_state.feature_summary = saved["feature_summary"]
                st.session_state.assumptions = saved["assumptions"]
                st.session_state.cases = saved["test_cases"]
                st.session_state.last_run_id = saved["id"]
                st.session_state.analysis = None
                st.rerun()
    else:
        st.caption("Your saved test cases will appear here.")


st.markdown("""
<div class="hero">
    <h1>AI Test Case Generator Agent</h1>
    <p>
        Transform plain-language software requirements into structured,
        reviewable manual test cases using a local AI model.
    </p>
</div>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="section-heading">01 · Define your requirement</div>',
    unsafe_allow_html=True,
)

st.markdown(
    '<p class="helper">Describe the feature, its inputs, and expected '
    'behavior. The agent will identify relevant testing scenarios.</p>',
    unsafe_allow_html=True,
)

example_requirement = (
    "A user should be able to register using name, email, and password. "
    "The email must be valid and all required fields must be completed."
)

requirement = st.text_area(
    "Software requirement",
    value=st.session_state.requirement,
    height=150,
    placeholder=(
        "Example: A user should be able to log in with a registered "
        "email and password. Invalid credentials should show an error."
    ),
    help="Enter the actual feature requirement you want to test.",
)

col_example, col_generate = st.columns([1, 2])

with col_example:
    if st.button("Use registration example", use_container_width=True):
        st.session_state.requirement = example_requirement
        st.rerun()

with col_generate:
    generate_clicked = st.button(
        "✨ Generate Test Cases",
        type="primary",
        use_container_width=True,
    )

if generate_clicked:
    if not requirement.strip():
        st.warning("Please enter a software requirement first.")
    else:
        st.session_state.requirement = requirement.strip()

        try:
            with st.spinner(
                "Agent is analyzing the requirement and generating "
                "test cases with your local AI model..."
            ):
                analysis = analyze_requirement(requirement)

                if not analysis["is_clear"]:
                    st.warning(analysis["reason"])
                else:
                    result = generate_test_cases(requirement, analysis)

                    if result["clarification_needed"]:
                        st.warning(
                            result["clarification_message"]
                            or "Please provide more details about the feature."
                        )
                    else:
                        st.session_state.analysis = analysis
                        st.session_state.feature_summary = (
                            result["feature_summary"]
                        )
                        st.session_state.assumptions = result["assumptions"]
                        st.session_state.cases = prepare_cases(
                            result["test_cases"]
                        )
                        st.session_state.last_run_id = None

                        st.success("Test cases generated successfully!")

        except TestCaseGenerationError as exc:
            st.error(str(exc))
        except Exception as exc:
            st.error(f"Unable to generate test cases: {exc}")


cases = st.session_state.cases

if cases:
    st.divider()

    st.markdown(
        '<div class="section-heading">02 · Requirement analysis</div>',
        unsafe_allow_html=True,
    )

    if st.session_state.feature_summary:
        st.info(st.session_state.feature_summary)

    if st.session_state.analysis:
        analysis = st.session_state.analysis

        first, second, third = st.columns(3)
        first.metric("Detected feature", analysis["feature"])
        second.metric("Test cases", len(cases))
        third.metric(
            "Scenario categories",
            len(set(case["scenario_type"] for case in cases)),
        )

        st.caption(
            "Selected scenario types: "
            + ", ".join(analysis["scenario_categories"])
        )

    if st.session_state.assumptions:
        with st.expander("Review AI assumptions"):
            for assumption in st.session_state.assumptions:
                st.write(f"• {assumption}")

    st.markdown(
        '<div class="section-heading">03 · Review and edit test cases</div>',
        unsafe_allow_html=True,
    )

    st.caption(
        "Edit the cells directly. Use new lines in Steps to separate "
        "individual test steps. Case IDs are read-only."
    )

    editor_df = cases_to_dataframe(cases)

    edited_df = st.data_editor(
        editor_df,
        key="test_case_editor",
        use_container_width=True,
        hide_index=True,
        num_rows="fixed",
        disabled=["case_id"],
        column_config={
            "case_id": st.column_config.TextColumn(
                "Test Case ID",
                help="Unique identifier assigned by Python.",
            ),
            "scenario_type": st.column_config.SelectboxColumn(
                "Scenario Type",
                options=["Positive", "Negative", "Edge Case"],
                required=True,
            ),
            "title": st.column_config.TextColumn(
                "Test Case Title",
                required=True,
                width="medium",
            ),
            "preconditions": st.column_config.TextColumn(
                "Preconditions",
                required=True,
                width="medium",
            ),
            "steps": st.column_config.TextColumn(
                "Test Steps",
                required=True,
                width="large",
            ),
            "test_data": st.column_config.TextColumn(
                "Test Data",
                required=True,
                width="medium",
            ),
            "expected_result": st.column_config.TextColumn(
                "Expected Result",
                required=True,
                width="large",
            ),
            "priority": st.column_config.SelectboxColumn(
                "Priority",
                options=["High", "Medium", "Low"],
                required=True,
            ),
        },
    )

    current_cases = dataframe_to_cases(edited_df)

    st.markdown("#### Manage your test cases")

    case_ids = [case["case_id"] for case in current_cases]

    selected_to_delete = st.multiselect(
        "Select test case IDs to delete",
        options=case_ids,
        help="Choose one or more cases, then click Delete selected.",
    )

    delete_col, save_col, download_col = st.columns(3)

    with delete_col:
        if st.button(
            "🗑️ Delete selected",
            use_container_width=True,
            disabled=not selected_to_delete,
        ):
            remaining = [
                case for case in current_cases
                if case["case_id"] not in selected_to_delete
            ]

            st.session_state.cases = remaining
            st.session_state.pop("test_case_editor", None)
            st.rerun()

    with save_col:
        if st.button("💾 Save to history", use_container_width=True):
            try:
                validated_cases = validate_edited_cases(current_cases)

                if not validated_cases:
                    st.warning("There are no test cases to save.")
                else:
                    run_id = save_test_cases(
                        st.session_state.requirement,
                        st.session_state.feature_summary,
                        st.session_state.assumptions,
                        validated_cases,
                    )

                    st.session_state.cases = validated_cases
                    st.session_state.last_run_id = run_id
                    st.success(
                        f"Saved {len(validated_cases)} test cases "
                        f"to history (run #{run_id})."
                    )

            except (ValueError, KeyError) as exc:
                st.error(f"Please correct the test cases: {exc}")

    with download_col:
        try:
            validated_for_export = validate_edited_cases(current_cases)
            csv_data = export_csv(validated_for_export)

            st.download_button(
                "📥 Download CSV",
                data=csv_data,
                file_name="ai_generated_test_cases.csv",
                mime="text/csv",
                use_container_width=True,
            )
        except (ValueError, KeyError):
            st.warning("Correct invalid rows before exporting.")

    priority_counts = pd.Series(
        [case["priority"] for case in current_cases]
    ).value_counts()

    st.markdown("#### Priority overview")
    metric_cols = st.columns(3)

    for column, priority in zip(
        metric_cols, ["High", "Medium", "Low"]
    ):
        column.metric(priority, int(priority_counts.get(priority, 0)))

    st.caption(
        "Review AI-generated cases before using them for real software "
        "testing. Expected behavior may depend on requirements not "
        "provided to the model."
    )

else:
    st.divider()
    st.markdown("### Your test cases will appear here")

    st.write(
        "Enter a software requirement above and click **Generate Test Cases** "
        "to analyze the feature and produce structured testing scenarios."
    )

    example_col1, example_col2 = st.columns(2)

    with example_col1:
        st.markdown("**Example requirements**")
        st.write("• User registration")
        st.write("• Login and authentication")
        st.write("• Password reset")
        st.write("• Payment processing")

    with example_col2:
        st.markdown("**What you'll receive**")
        st.write("• Positive, negative, and edge-case scenarios")
        st.write("• Test steps and test data")
        st.write("• Expected results and priority")
        st.write("• Editable, downloadable test cases")
