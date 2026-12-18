"""Offline unit tests for tool contracts, state handling, and guardrails."""

from pathlib import Path
from types import SimpleNamespace

from google.adk.evaluation.eval_config import EvalConfig
from google.adk.evaluation.eval_set import EvalSet

from meal_planner.callbacks import (
    after_agent_audit,
    after_tool_telemetry,
    before_tool_guardrail,
)
from meal_planner.tools import build_grocery_list, save_dietary_preferences, search_recipes


def _fake_context(initial_state: dict | None = None) -> SimpleNamespace:
    return SimpleNamespace(agent_name="test_agent", state=dict(initial_state or {}))


def test_save_dietary_preferences_valid() -> None:
    ctx = _fake_context()
    result = save_dietary_preferences("Vegan", ["Broccoli"], ctx)
    assert result["status"] == "ok"
    assert ctx.state["user:dietary_preferences"] == {
        "diet": "vegan",
        "disliked_ingredients": ["broccoli"],
    }


def test_save_dietary_preferences_rejects_invalid_diet() -> None:
    ctx = _fake_context()
    result = save_dietary_preferences("martian", [], ctx)
    assert result["status"] == "error"


def test_search_recipes_respects_saved_dislikes_and_diet() -> None:
    ctx = _fake_context(
        {"user:dietary_preferences": {"diet": "vegan", "disliked_ingredients": ["broccoli"]}}
    )
    result = search_recipes(diet="any", max_prep_minutes=25, max_results=5, tool_context=ctx)
    assert result["status"] == "ok"
    ids = [r["id"] for r in result["recipes"]]
    assert "chickpea_curry" in ids
    assert "veggie_stir_fry" not in ids  # Excluded because it contains broccoli.
    assert ctx.state["selected_recipe_ids"] == ids


def test_build_grocery_list_deduplicates_ingredients() -> None:
    ctx = _fake_context()
    result = build_grocery_list(["chickpea_curry", "chicken_bowl"], ctx)
    assert result["status"] == "ok"
    spinach = next(i for i in result["items"] if i["item"] == "spinach")
    assert spinach["qty"] == 2
    assert result["estimated_total_usd"] > 0


def test_before_tool_guardrail_blocks_excessive_max_results() -> None:
    ctx = _fake_context()
    fake_tool = SimpleNamespace(name="search_recipes")
    blocked = before_tool_guardrail(
        tool=fake_tool,
        args={"max_results": 99},
        tool_context=ctx,
    )
    assert blocked is not None
    assert blocked["status"] == "error"


def test_after_tool_telemetry_increments_call_count() -> None:
    ctx = _fake_context()
    fake_tool = SimpleNamespace(name="search_recipes")
    before_tool_guardrail(tool=fake_tool, args={"max_results": 2}, tool_context=ctx)
    assert after_tool_telemetry(fake_tool, {}, ctx, {"status": "ok"}) is None
    assert ctx.state["tool_call_count"] == 1
    assert after_agent_audit(ctx) is None


def test_eval_config_and_evalset_validate() -> None:
    eval_dir = Path(__file__).parent / "eval"
    cfg = EvalConfig.model_validate_json((eval_dir / "test_config.json").read_text("utf-8"))
    assert cfg.criteria["tool_trajectory_avg_score"] == 0.8
    assert cfg.criteria["response_match_score"] == 0.6

    eval_set = EvalSet.model_validate_json(
        (eval_dir / "meal_planner.evalset.json").read_text("utf-8")
    )
    assert len(eval_set.eval_cases) == 2
