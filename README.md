# Quillon

**An AI-powered GitHub Project Reporting Agent built with LangGraph.**

Quillon is an AI agent designed to analyze GitHub repository activity and generate structured development reports. It collects commit and pull request information, analyzes code changes using an LLM, and turns the findings into a clear summary of a project's development progress over a selected period.

The goal is to reduce the effort required to track development activity and prepare project progress reports.

## Key Features

- **GitHub Integration:** Connects to a GitHub repository and retrieves development activity.
- **Commit Analysis:** Analyzes commit messages, changed files, and code diffs to identify meaningful development changes.
- **Pull Request Analysis:** Examines pull request descriptions, commits, changed files, code patches, and review activity.
- **AI-Powered Summarization:** Uses an LLM to understand technical changes and generate structured summaries.
- **Structured Reports:** Organizes findings into completed features, bug fixes, technical improvements, work in progress, blockers, and next steps.
- **Configurable Reporting Period:** Supports reporting over a configurable number of days.

## How It Works

Quillon follows a graph-based workflow using LangGraph.

```text
                    ┌──────────────────┐
                    │  Start Workflow  │
                    └────────┬─────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │  Fetch GitHub    │
                    │  Activity        │
                    └────────┬─────────┘
                  ┌──────────┴──────────┐
                  ▼                     ▼
       ┌──────────────────┐  ┌──────────────────┐
       │ Analyze Commits  │  │ Analyze Pull     │
       │                  │  │ Requests         │
       └────────┬─────────┘  └────────┬─────────┘
                  └──────────┬──────────┘
                             ▼
                    ┌──────────────────┐
                    │ Generate         │
                    │ Development      │
                    │ Report           │
                    └────────┬─────────┘
                             ▼
                    ┌──────────────────┐
                    │       End        │
                    └──────────────────┘
```

### Workflow Explanation

1. **Fetch GitHub Activity:** Retrieves commits from every configured branch (each commit once, tagged with all branches that contain it) and the pull requests targeting or coming from those branches within the reporting period.
2. **Analyze Commits** and **Analyze Pull Requests** run in parallel:
   - **Analyze Commits:** Uses an LLM to understand direct (non-PR) code changes, identify development activities, and categorize them. Work only on non-default branches is treated as in progress.
   - **Analyze Pull Requests:** Examines pull request metadata, implementation details, affected files, commits, and review information.
3. **Generate Report:** Combines the analysis into a structured development report.

## Tech Stack

| Technology        | Purpose                                    |
| ----------------- | ------------------------------------------ |
| Python            | Core application development               |
| LangGraph         | Agent workflow orchestration               |
| LangChain         | LLM integration                            |
| OpenAI API        | Code change analysis and report generation |
| PyGithub          | GitHub API integration                     |
| Pydantic          | Data validation and structured outputs     |
| Pydantic Settings | Environment-based configuration            |
| uv                | Python dependency and project management   |
| Rich              | Terminal output formatting                 |

## Project Structure

```text
Quillon/
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   │
│   ├── config/
│   │   ├── __init__.py
│   │   └── settings.py
│   │
│   ├── graph/
│   │   ├── __init__.py
│   │   ├── state.py
│   │   ├── nodes.py
│   │   └── workflow.py
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── commit.py
│   │   ├── pull_request.py
│   │   └── report.py
│   │
│   └── services/
│       ├── __init__.py
│       ├── github_service.py
│       └── llm_service.py
│
├── .env
├── .env.example
├── .gitignore
├── pyproject.toml
├── uv.lock
└── README.md
```

### Module Responsibilities

- **config/** — Manages application settings and environment variables.
- **graph/** — Defines the LangGraph state, workflow nodes, and execution flow.
- **schemas/** — Pydantic models: `commit.py` (commit analysis), `pull_request.py` (pull request analysis) and `report.py` (final report).
- **services/** — Handles external integrations, including GitHub and LLM communication.
- **main.py** — Entry point for running the reporting workflow.

## Getting Started

### Prerequisites

Make sure you have the following installed:

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- A GitHub account and Personal Access Token
- An OpenAI API key

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/Quillon.git

cd Quillon
```

### 2. Install Dependencies

```bash
uv sync
```

### 3. Configure Environment Variables

Create a `.env` file in the project root:

```env
GITHUB_TOKEN=your_github_personal_access_token
GITHUB_REPO=owner/repository
# Comma separated branch names, or * for every branch
GITHUB_BRANCHES=main,dev

OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4.1-mini

REPORT_PERIOD_DAYS=7
```

Replace the placeholder values with your actual credentials and repository information.

**Branches**

`GITHUB_BRANCHES` takes a comma separated list (`main,dev`) or `*` for every branch. Unknown branch names stop the run with an error. The repository's default branch is always processed first. Work that only exists on other branches is reported as work in progress.

Optional limits:

| Variable | Default | Meaning |
|---|---|---|
| `MAX_COMMITS` | `200` | Total commits fetched per run, across all branches |
| `MAX_BRANCHES` | `20` | Branches analysed per run (mainly limits `*`) |
| `MAX_PROMPT_CHARS` | `300000` | Size budget for GitHub data in one prompt |

> The old `GITHUB_BRANCH` variable is no longer read. Rename it to `GITHUB_BRANCHES`.

**GitHub Token Permissions**

For private repositories and pull request analysis, configure a fine-grained personal access token with the required repository permissions:

- Contents: Read-only
- Pull requests: Read-only
- Metadata: Read-only

For public repositories, some information may be accessible without authentication, but a token is recommended for authenticated API access and rate limits.

### 4. Run the Application

From the project root:

```bash
uv run python -m app.main
```

Quillon will fetch repository activity, analyze the collected data, and generate a development report.

## Example Report Structure

The generated report follows a structured format:

```text
Project: example-project

Reporting Period:
2026-11-24 to 2026-12-01

Overview:
A summary of the project's development progress.

Completed Features:
- Implemented user authentication.
- Added a new API endpoint.

Bug Fixes:
- Fixed an issue with request validation.

Technical Improvements:
- Improved database query handling.
- Refactored service-layer logic.

Work in Progress:
- Implementing pull request review improvements.

Blockers:
- No identified blockers.

Next Steps:
- Complete the ongoing implementation.
- Add integration tests.
```

The actual report content depends on the repository's development activity and the LLM's analysis.

## Development Roadmap

- [x] GitHub repository integration
- [x] Commit retrieval and analysis
- [x] Structured development report generation
- [ ] Complete pull request analysis integration
- [x] Correlate commits with their associated pull requests
- [x] Parallelize independent analysis tasks using LangGraph
- [ ] Add evidence-based report verification
- [ ] Implement LangGraph checkpointing and persistent execution
- [ ] Add human-in-the-loop report approval
- [ ] Integrate Google Docs for report generation
- [ ] Integrate WhatsApp for individual report delivery
- [ ] Add automated and scheduled reporting

## Design Goals

Quillon is being developed with the following principles in mind:

- **Modularity:** Keep GitHub integration, LLM operations, schemas, and workflow logic independent.
- **Scalability:** Make it easy to introduce additional analysis tasks and integrations.
- **Reliability:** Use structured outputs and validation to reduce unsupported or inconsistent reporting.
- **Human Oversight:** Allow users to review and approve reports before delivery.
- **Extensibility:** Design the agent so that additional repositories, tools, and delivery channels can be integrated later.

## Security Considerations

- Store API keys and access tokens in environment variables.
- Never commit `.env` or other files containing secrets.
- Use the minimum GitHub token permissions required.
- Treat repository content, commit messages, pull request descriptions, and code diffs as untrusted input.
- Review generated reports before sharing them externally.

## License

This project is currently under development. A license has not yet been specified.
