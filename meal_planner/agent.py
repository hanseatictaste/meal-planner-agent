"""Multi-agent Smart Meal Planner pipeline using Google ADK."""

import os

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.apps import App
from google.adk.plugins import LoggingPlugin
from google.adk.tools import load_memory

from .callbacks import after_agent_audit, after_tool_telemetry, before_tool_guardrail
from .tools import build_grocery_list, save_dietary_preferences, search_recipes

MODEL_ID = os.getenv("MEAL_PLANNER_MODEL", "gemini-3.5-flash-lite")

# Stage 1: Understand preferences, recall long-term memory, and pick meals.
planner_agent = LlmAgent(
    name="meal_planner_agent",
    model=MODEL_ID,
    description="Captures dietary preferences and selects matching synthetic recipes.",
    instruction="""You are a friendly Meal Planner specialist.
Known saved preferences from session state (may be empty): {user:dietary_preferences?}

Follow these steps:
1. If the user asks about past preferences or previous sessions, call `load_memory`.
2. If the user states a diet or disliked ingredients, call `save_dietary_preferences`.
3. Call `search_recipes` with the user's diet, prep-time limit, and desired count (defaulting to `diet="any"`, `max_prep_minutes=30`, `max_results=3` if unspecified).
4. Present a concise numbered meal plan including each recipe's exact `id`, name, and prep time.
""",
    tools=[save_dietary_preferences, search_recipes, load_memory],
    output_key="meal_plan",
    before_tool_callback=before_tool_guardrail,
    after_tool_callback=after_tool_telemetry,
    after_agent_callback=after_agent_audit,
)

# Stage 2: Convert the selected meals into a consolidated shopping list + budget.
grocery_agent = LlmAgent(
    name="grocery_list_agent",
    model=MODEL_ID,
    description="Builds a deduplicated grocery list and cost estimate from the meal plan.",
    instruction="""You are a Grocery & Budget specialist.
Here is the meal plan produced by the previous stage:
{meal_plan?}

Follow these steps:
1. Extract the chosen recipe IDs (or pass an empty list to use session state) and call `build_grocery_list`.
2. Present the final response cleanly with two sections:
   - **Meal Plan** (brief recap of the chosen dishes and prep times)
   - **Consolidated Grocery List** (items, quantities, and total estimated budget in USD)
""",
    tools=[build_grocery_list],
    output_key="grocery_list",
    before_tool_callback=before_tool_guardrail,
    after_tool_callback=after_tool_telemetry,
    after_agent_callback=after_agent_audit,
)

# Deterministic 2-stage orchestration pipeline.
root_agent = SequentialAgent(
    name="meal_planner_pipeline",
    description="Plans meals based on dietary preferences and generates a consolidated grocery list.",
    sub_agents=[planner_agent, grocery_agent],
)

# Wrap in an ADK App with built-in structured LoggingPlugin for observability.
app = App(
    name="meal_planner",
    root_agent=root_agent,
    plugins=[LoggingPlugin()],
)
