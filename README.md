
# AI Test Case Generator Agent

An AI-powered software testing assistant that converts plain-language
software requirements into structured manual test cases.

## Project Overview

The AI Test Case Generator Agent is a web application developed using
Python, Streamlit, Ollama, LangChain, SQLite, and Pandas.

It analyzes software requirements, selects relevant scenario categories,
and generates test cases containing preconditions, test steps, test data,
expected results, and priority.

The application uses a locally running language model through Ollama.

## Features

- Enter software requirements in plain English.
- Analyze requirements and identify likely feature categories.
- Generate positive, negative, and edge-case scenarios.
- Produce structured test cases with test steps and expected results.
- Assign High, Medium, or Low priorities.
- Validate AI-generated JSON responses in Python.
- Edit generated test cases in an interactive table.
- Delete selected test cases.
- Save requirements and test cases to SQLite.
- View and reload saved test case history.
- Export the final test cases to CSV.
- Handle empty requirements, unclear inputs, and model errors.
- Run the AI model locally without requiring a cloud AI API key.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application logic |
| Streamlit | Web interface |
| Ollama | Local language model runtime |
| Llama 3.2 3B | Local AI model |
| LangChain | Model integration and AI workflow |
| SQLite | Persistent test case history |
| Pandas | Table processing and CSV export |
| Git and GitHub | Version control and project hosting |

## Project Structure

    ai-test-case-generator-agent/
    ├── app.py
    ├── agent.py
    ├── test_case_generator.py
    ├── prompts.py
    ├── database.py
    ├── export_utils.py
    ├── requirements.txt
    ├── .gitignore
    └── README.md

The `test_cases.db` SQLite database is created automatically when
the application starts.

## Prerequisites

- Python 3.10 or later
- Ollama installed on your computer
- The `llama3.2:3b` model downloaded
- Visual Studio Code or another Python editor

## Installation

### 1. Clone or open the project

Open the project folder in Visual Studio Code.

### 2. Create a virtual environment

    python -m venv venv

Activate it on Windows PowerShell:

    .\venv\Scripts\Activate.ps1

### 3. Install dependencies

    python -m pip install --upgrade pip
    pip install -r requirements.txt

### 4. Download the model

    ollama pull llama3.2:3b

### 5. Verify the model

    ollama list

Make sure `llama3.2:3b` appears in the output.

### 6. Start the application

    streamlit run app.py

Streamlit will display a local URL, usually:

    http://localhost:8501

Open the URL in your browser.

If Ollama is not running, start the Ollama application and try again.

## How to Use

1. Open the Streamlit application.
2. Enter a software requirement.
3. Click Generate Test Cases.
4. Review the feature analysis and assumptions.
5. Edit the generated test cases if necessary.
6. Delete unwanted cases.
7. Save the final cases to history.
8. Reload previous saved results from the sidebar.
9. Download the displayed test cases as a CSV file.

## Example Requirement

A user should be able to register using name, email, and password.
All required fields must be completed.

## Example Test Scenarios

- Successful registration with valid inputs.
- Registration with missing required information.
- Registration with an invalid email format.
- Registration with boundary input values.
- Validation of behavior when requirements are incomplete.

The generated cases depend on the actual requirement and model output.

## Database

The SQLite database stores two main tables:

- `requirement_runs`: Stores the original requirement, summary,
  assumptions, and creation timestamp.
- `test_cases`: Stores each test case and its associated requirement run.

The database persists on the local computer across application restarts.

## Agent Workflow

1. Accept the software requirement.
2. Analyze the feature and select scenario categories.
3. Send the requirement and analysis to the local LLM through LangChain.
4. Receive structured JSON from the model.
5. Validate required fields, scenario types, and priorities in Python.
6. Assign test case IDs.
7. Display the cases for human review and editing.
8. Save approved results to SQLite or export them to CSV.

## Error Handling

The application checks for empty and unclear requirements, invalid JSON,
missing fields, unsupported priorities, and Ollama connection errors.

## Testing Checklist

- [ ] Empty requirement validation
- [ ] Registration requirement
- [ ] Login requirement
- [ ] Positive, negative, and edge-case scenarios
- [ ] Unclear requirement handling
- [ ] Editing test cases
- [ ] Deleting selected test cases
- [ ] Saving and reloading history
- [ ] CSV export
- [ ] Application restart and database persistence
- [ ] Ollama connection error handling

## Limitations

- Output quality depends on the selected local language model.
- Model responses may require manual correction.
- Incomplete requirements can lead to assumptions or clarification requests.
- The agent's feature identification is rule-based and may not recognize
  every possible feature description.
- The application is a manual test case preparation tool, not an automated
  execution engine.
- Generated test cases must be reviewed by a human before actual use.
- Local model speed depends on the computer's available resources.

## Future Enhancements

- Support for additional local language models.
- More advanced requirement understanding and ambiguity detection.
- Test case generation from uploaded documents.
- Test suite grouping and filtering.
- Integration with test management systems.
- Automated test script generation.

## Disclaimer

AI-generated test cases are suggestions and should be reviewed by a
qualified tester before being used in production testing.

## License

This project was developed for educational and internship purposes.
