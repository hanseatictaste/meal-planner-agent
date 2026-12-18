"""Deterministic synthetic tools for the Smart Meal Planner agent."""

from typing import Any

from google.adk.tools import ToolContext

# Strictly synthetic sample recipe catalog (no external API keys required).
SYNTHETIC_RECIPES: list[dict[str, Any]] = [
    {
        "id": "chickpea_curry",
        "name": "Quick Chickpea Coconut Curry",
        "diet": "vegan",
        "tags": ["vegan", "vegetarian", "gluten-free"],
        "prep_minutes": 20,
        "ingredients": [
            {"item": "canned chickpeas", "qty": 2, "unit": "cans", "est_usd": 3.00},
            {"item": "coconut milk", "qty": 1, "unit": "can", "est_usd": 2.50},
            {"item": "spinach", "qty": 1, "unit": "bag", "est_usd": 3.00},
            {"item": "curry powder", "qty": 1, "unit": "tbsp", "est_usd": 0.50},
        ],
    },
    {
        "id": "veggie_stir_fry",
        "name": "Tofu & Broccoli Sesame Stir-Fry",
        "diet": "vegan",
        "tags": ["vegan", "vegetarian", "high-protein"],
        "prep_minutes": 15,
        "ingredients": [
            {"item": "firm tofu", "qty": 1, "unit": "block", "est_usd": 3.00},
            {"item": "broccoli", "qty": 2, "unit": "heads", "est_usd": 4.00},
            {"item": "brown rice", "qty": 1, "unit": "bag", "est_usd": 2.50},
            {"item": "sesame oil", "qty": 1, "unit": "tbsp", "est_usd": 0.50},
        ],
    },
    {
        "id": "caprese_pasta",
        "name": "20-Minute Tomato Basil Pasta",
        "diet": "vegetarian",
        "tags": ["vegetarian", "budget"],
        "prep_minutes": 20,
        "ingredients": [
            {"item": "whole wheat pasta", "qty": 1, "unit": "box", "est_usd": 2.50},
            {"item": "cherry tomatoes", "qty": 1, "unit": "pint", "est_usd": 3.50},
            {"item": "fresh mozzarella", "qty": 1, "unit": "ball", "est_usd": 4.00},
            {"item": "fresh basil", "qty": 1, "unit": "bunch", "est_usd": 2.00},
        ],
    },
    {
        "id": "lemon_salmon",
        "name": "Sheet-Pan Lemon Herb Salmon",
        "diet": "pescatarian",
        "tags": ["pescatarian", "gluten-free", "high-protein"],
        "prep_minutes": 25,
        "ingredients": [
            {"item": "salmon fillets", "qty": 2, "unit": "fillets", "est_usd": 11.00},
            {"item": "asparagus", "qty": 1, "unit": "bunch", "est_usd": 3.50},
            {"item": "lemon", "qty": 2, "unit": "whole", "est_usd": 1.20},
        ],
    },
    {
        "id": "chicken_bowl",
        "name": "Mediterranean Chicken Rice Bowl",
        "diet": "omnivore",
        "tags": ["omnivore", "gluten-free", "high-protein"],
        "prep_minutes": 25,
        "ingredients": [
            {"item": "chicken breast", "qty": 1, "unit": "lb", "est_usd": 6.50},
            {"item": "brown rice", "qty": 1, "unit": "bag", "est_usd": 2.50},
            {"item": "cucumber", "qty": 1, "unit": "whole", "est_usd": 1.25},
            {"item": "spinach", "qty": 1, "unit": "bag", "est_usd": 3.00},
        ],
    },
]

VALID_DIETS = {"vegan", "vegetarian", "pescatarian", "omnivore", "gluten-free", "any"}


def save_dietary_preferences(
    diet: str,
    disliked_ingredients: list[str],
    tool_context: ToolContext,
) -> dict[str, Any]:
    """Saves the user's dietary preferences into user-scoped session state.

    Args:
        diet: Dietary style (one of: vegan, vegetarian, pescatarian, omnivore,
            gluten-free, or any).
        disliked_ingredients: List of ingredient names to exclude (empty list if none).
        tool_context: ADK tool context providing access to session state.

    Returns:
        A status dictionary confirming the saved preferences or reporting an error.
    """
    normalized_diet = diet.strip().lower()
    if normalized_diet not in VALID_DIETS:
        return {
            "status": "error",
            "message": f"Unsupported diet '{diet}'. Choose from: {sorted(VALID_DIETS)}.",
        }

    cleaned_dislikes = [item.strip().lower() for item in disliked_ingredients if item.strip()]
    prefs = {"diet": normalized_diet, "disliked_ingredients": cleaned_dislikes}

    # The 'user:' prefix stores preferences across sessions when backed by a persistent store.
    tool_context.state["user:dietary_preferences"] = prefs
    return {"status": "ok", "saved_preferences": prefs}


def search_recipes(
    diet: str,
    max_prep_minutes: int,
    max_results: int,
    tool_context: ToolContext,
) -> dict[str, Any]:
    """Searches synthetic recipes matching dietary preferences and prep-time limits.

    Args:
        diet: Dietary filter (e.g., 'vegan', 'vegetarian', 'gluten-free', or 'any').
        max_prep_minutes: Maximum allowed preparation time in minutes (must be >= 5).
        max_results: Maximum number of recipes to return (1 to 5).
        tool_context: ADK tool context used to read saved dislikes and record matches.

    Returns:
        A dictionary containing matched recipes (id, name, prep_minutes, diet).
    """
    if max_prep_minutes < 5:
        return {"status": "error", "message": "max_prep_minutes must be at least 5."}

    clamped_limit = max(1, min(max_results, 5))
    normalized_diet = diet.strip().lower()

    saved_prefs = tool_context.state.get("user:dietary_preferences", {})
    if normalized_diet == "any" and saved_prefs.get("diet"):
        normalized_diet = saved_prefs["diet"]
    dislikes = set(saved_prefs.get("disliked_ingredients", []))

    matches = []
    for recipe in SYNTHETIC_RECIPES:
        if recipe["prep_minutes"] > max_prep_minutes:
            continue
        if normalized_diet != "any" and normalized_diet not in recipe["tags"]:
            continue
        ingredient_names = {ing["item"].lower() for ing in recipe["ingredients"]}
        if any(bad in name for bad in dislikes for name in ingredient_names):
            continue
        matches.append(
            {
                "id": recipe["id"],
                "name": recipe["name"],
                "diet": recipe["diet"],
                "prep_minutes": recipe["prep_minutes"],
            }
        )

    selected = matches[:clamped_limit]
    tool_context.state["selected_recipe_ids"] = [r["id"] for r in selected]

    return {
        "status": "ok",
        "applied_diet": normalized_diet,
        "count": len(selected),
        "recipes": selected,
    }


def build_grocery_list(
    recipe_ids: list[str],
    tool_context: ToolContext,
) -> dict[str, Any]:
    """Builds a deduplicated grocery list and estimated budget for chosen recipes.

    Args:
        recipe_ids: List of recipe IDs returned by search_recipes (pass [] to use session state).
        tool_context: ADK tool context for fallback to session state if recipe_ids is empty.

    Returns:
        A dictionary with consolidated items, quantities, and total estimated USD cost.
    """
    target_ids = list(recipe_ids) or list(tool_context.state.get("selected_recipe_ids", []))

    if not target_ids:
        return {"status": "error", "message": "No recipe_ids provided or stored in state."}

    catalog = {r["id"]: r for r in SYNTHETIC_RECIPES}
    unknown = [rid for rid in target_ids if rid not in catalog]
    if unknown:
        return {"status": "error", "message": f"Unknown recipe_ids: {unknown}"}

    aggregated: dict[tuple[str, str], dict[str, Any]] = {}
    total_usd = 0.0
    for rid in target_ids:
        for ing in catalog[rid]["ingredients"]:
            key = (ing["item"], ing["unit"])
            if key not in aggregated:
                aggregated[key] = {
                    "item": ing["item"],
                    "qty": 0,
                    "unit": ing["unit"],
                    "est_usd": 0.0,
                }
            aggregated[key]["qty"] += ing["qty"]
            aggregated[key]["est_usd"] = round(aggregated[key]["est_usd"] + ing["est_usd"], 2)
            total_usd += ing["est_usd"]

    items = sorted(aggregated.values(), key=lambda x: x["item"])
    return {
        "status": "ok",
        "recipe_count": len(target_ids),
        "items": items,
        "estimated_total_usd": round(total_usd, 2),
    }
