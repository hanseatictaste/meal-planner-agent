# meal-planner-agent
# Smart Meal Planner Agent (Google ADK)

## Problem & Solution
**Problem:** Planning weekly meals around dietary preferences and manually compiling a deduplicated grocery list with a budget estimate is tedious and repetitive.  
**Solution:** A synthetic multi-agent **Concierge Agent** built with **Google ADK (Python)** that captures dietary preferences, selects matching recipes, and automatically compiles a consolidated grocery list and cost estimate.

## Architecture

```mermaid
flowchart LR
    U[User Prompt] --> P[SequentialAgent: meal_planner_pipeline]
    P --> A1[LlmAgent: meal_planner_agent]
    A1 -->|save_dietary_preferences / search_recipes / load_memory| S[(Session State & MemoryService)]
    A1 -->|output_key: meal_plan| A2[LlmAgent: grocery_list_agent]
    A2 -->|build_grocery_list| R[Meal Plan + Grocery List + Budget]
```

### Assessment Criteria Mapping
- **Tool & Interface Design (`meal_planner/tools.py`)**: Typed tools with clear docstrings, input validation, and structured status/error responses.
- **Context & Memory (`meal_planner/tools.py`, `run_cli.py`)**: User-scoped state (`user:dietary_preferences`), session state (`selected_recipe_ids`, `meal_plan`), and cross-session recall via `InMemoryMemoryService` + `load_memory`.
- **Orchestration & Logic (`meal_planner/agent.py`, `meal_planner/callbacks.py`)**: Deterministic 2-stage `SequentialAgent` pipeline with `before_tool_callback` input guardrail.
- **Observability & Tracing (`meal_planner/agent.py`, `meal_planner/callbacks.py`, `tests/eval/`)**: ADK `LoggingPlugin`, structured per-tool latency telemetry, `adk web` OpenTelemetry trace inspection, and `adk eval` configuration.
- **Infrastructure & CI/CD (`Dockerfile`, `.github/workflows/ci.yml`, `tests/test_tools.py`)**: Containerized root-level project with automated `ruff` + `pytest` GitHub Actions CI and one-command Cloud Run deployment.

## Quick Start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
# Add your Gemini API key from Google AI Studio to .env
```

### Run the Interactive ADK Web UI (with Trace & State Inspector)
```bash
adk web .
```
Open the local URL printed in the terminal (default `http://localhost:8000`), select **meal_planner**, and try:
> *"I am vegetarian and dislike broccoli. Plan 2 quick dinners under 25 minutes and give me a grocery list."*

### Run the Multi-Session Memory Demo
```bash
python run_cli.py
```

### Run Tests & Linting
```bash
ruff check .
pytest -v
```

### Deploy to Cloud Run (Optional)
```bash
adk deploy cloud_run \
  --project=<your-gcp-project-id> \
  --region=us-central1 \
  --service_name=meal-planner-agent \
  --with_ui \
  meal_planner
```
