# Email Behavior Orchestrator (LLM + LangSmith)

This project is a Streamlit application that demonstrates how to use Large Language Models (LLMs) to classify email behaviors, suggest replies, and automate actions. It provides a human-in-the-loop workflow for reviewing and approving LLM suggestions, with all interactions traced using LangSmith for enhanced observability.

## Features

- **Simulate Email Threads**: Easily create and manage simulated email conversations.
- **LLM-Powered Classification**: Classify inbound emails into predefined behaviors such as `price_negotiation`, `confirmation`, or `escalation`.
- **Automated Suggestions**: Automatically generate relevant tags and draft replies based on the email's content and context.
- **Human-in-the-Loop**: Review, edit, and approve or discard LLM-generated suggestions before any action is taken.
- **LangSmith Tracing**: Deeply integrated tracing for all LLM operations and key actions, providing full visibility into the application's execution.
- **Feedback Loop**: Collect user feedback on the quality of suggestions to help fine-tune the system.
- **Configurable Rules**: Define custom rules in a simple YAML file to trigger actions based on the classified behavior.

## Project Structure

```
/
├── app.py                  # Main Streamlit application
├── requirements.txt        # Python dependencies
├── README.md               # This file
├── core/
│   ├── actions.py          # Functions for applying tags and drafts
│   ├── classify.py         # LLM classification and suggestion logic
│   ├── ingest.py           # Data loading and saving utilities
│   ├── rules.py            # Logic for handling rule-based actions
│   └── state.py            # State management functions
└── data/
    ├── threads.json        # Simulated email threads data
    ├── rules.yaml          # Configurable rules for action proposals
    ├── templates.yaml      # Email reply templates
    ├── feedback.json       # Stored user feedback
    └── traces.jsonl        # Log of decisions for analysis
```

## Setup and Installation

1.  **Clone the repository:**
    ```bash
    git clone <repository-url>
    cd streamlit_app
    ```

2.  **Create a virtual environment and activate it:**
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Set up environment variables:**

    Create a `.env` file in the root of the project directory and add the following environment variables. You can use either OpenAI or Azure OpenAI credentials.

    **For LangSmith (Required):**
    ```
    LANGSMITH_API_KEY="YOUR_LANGSMITH_API_KEY"
    LANGSMITH_PROJECT="YOUR_LANGSMITH_PROJECT_NAME" # Optional, defaults to "default"
    ```

    **For OpenAI:**
    ```
    OPENAI_API_KEY="YOUR_OPENAI_API_KEY"
    OPENAI_MODEL="o3-mini" # Optional, model to use for classification
    ```

    **For Azure OpenAI:**
    ```
    AZURE_OPENAI_API_KEY="YOUR_AZURE_OPENAI_API_KEY"
    AZURE_OPENAI_ENDPOINT="YOUR_AZURE_OPENAI_ENDPOINT"
    AZURE_OPENAI_DEPLOYMENT="YOUR_AZURE_DEPLOYMENT_NAME"
    AZURE_OPENAI_API_VERSION="2025-01-01-preview" # Or a compatible version
    ```

## How to Run

Once the setup is complete, run the Streamlit application with the following command:

```bash
streamlit run app.py
```

The application will open in your web browser, where you can interact with the email threads and LLM suggestions.

## Configuration

-   **Rules (`data/rules.yaml`)**: Modify this file to define which actions should be proposed for each classified email behavior.
-   **Templates (`data/templates.yaml`)**: Add or edit email templates that can be used for generating replies.
