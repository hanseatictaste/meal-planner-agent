"""Observability and guardrail callbacks for the Smart Meal Planner agent."""

import logging
import time
from typing import Any

from google.adk.agents.callback_context import CallbackContext
from google.adk.tools import BaseTool, ToolContext

logger = logging.getLogger("meal_planner.telemetry")


def before_tool_guardrail(
    tool: BaseTool,
    args: dict[str, Any],
    tool_context: ToolContext,
) -> dict[str, Any] | None:
    """Validates tool arguments and starts a per-call latency timer."""
    tool_context.state["temp:tool_start_ms"] = time.perf_counter() * 1000
    logger.info("tool_start agent=%s tool=%s args=%s", tool_context.agent_name, tool.name, args)

    # Guardrail: prevent runaway requests if max_results is unreasonable.
    if tool.name == "search_recipes" and args.get("max_results", 3) > 10:
        logger.warning("guardrail_blocked tool=%s reason=max_results_too_high", tool.name)
        return {
            "status": "error",
            "message": "Guardrail blocked request: max_results cannot exceed 10.",
        }

    return None  # Allow normal tool execution.


def after_tool_telemetry(
    tool: BaseTool,
    args: dict[str, Any],
    tool_context: ToolContext,
    tool_response: dict[str, Any],
) -> dict[str, Any] | None:
    """Logs tool latency and increments a session-level tool call counter."""
    start_ms = tool_context.state.get("temp:tool_start_ms")
    elapsed_ms = round((time.perf_counter() * 1000) - start_ms, 2) if start_ms else -1.0

    count = tool_context.state.get("tool_call_count", 0) + 1
    tool_context.state["tool_call_count"] = count

    logger.info(
        "tool_end agent=%s tool=%s status=%s elapsed_ms=%s total_calls=%s",
        tool_context.agent_name,
        tool.name,
        tool_response.get("status", "unknown") if isinstance(tool_response, dict) else "ok",
        elapsed_ms,
        count,
    )
    return None  # Keep the original tool response unchanged.


def after_agent_audit(callback_context: CallbackContext) -> None:
    """Logs completion of each agent stage in the pipeline."""
    logger.info("agent_complete agent=%s", callback_context.agent_name)
