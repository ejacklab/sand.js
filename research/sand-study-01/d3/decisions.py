"""Accept only declarative decisions. The lead can pause by returning an empty run list."""
import json
import math
import re
from catalog import CATALOG


def parse(text):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"Duplicate key {key}")
            obj[key] = value
        return obj

    def bad_number(token):
        raise ValueError(f"Invalid number {token}")

    plan = json.loads(text, object_pairs_hook=unique, parse_constant=bad_number)
    validate(plan)
    return plan


def validate(plan):
    def words(value, field):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Explain {field}")

    required = {"case", "scene", "goal", "run"}
    if not isinstance(plan, dict) or not required <= plan.keys() or plan.keys() - required - {"skip", "defer", "prior"}:
        raise ValueError("Expected case, scene, goal, run and optional skip, defer, prior")
    if not isinstance(plan["case"], str) or not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", plan["case"]):
        raise ValueError("Invalid case identifier")
    for field in ["scene", "goal"]:
        words(plan[field], field)
    if "prior" in plan:
        words(plan["prior"], "prior evidence")
    if not isinstance(plan["run"], list):
        raise ValueError("run must be a list")
    seen = set()

    def register(name, why):
        if not isinstance(name, str) or name not in CATALOG or name in seen:
            raise ValueError(f"Unknown, conflicting or repeated selection {name}")
        seen.add(name)
        words(why, name)

    for item in plan["run"]:
        if not isinstance(item, dict) or set(item) not in ({"id","why"}, {"id","why","amount"}):
            raise ValueError("Each selection needs id, why and optional amount")
        register(item["id"], item["why"])
        x = item.get("amount", .5)
        if type(x) not in (float, int) or not 0 < x <= 1 or not math.isfinite(x):
            raise ValueError("amount must be a number in (0, 1]")
    for group in ["skip", "defer"]:
        items = plan.get(group, {})
        if not isinstance(items, dict):
            raise ValueError(f"{group} must map IDs to reasons")
        for name, why in items.items():
            register(name, why)


def brief(scene, goal, previous=None):
    return {
        "role": "You are the Sand.js D3 lead. Inspect the reference and the prior evidence if available. Return a single JSON plan.",
        "scene": scene, "goal": goal, "previous": previous,
        "instructions": [
            "Choose only experiments that can answer the goal. Use the smallest useful set, in your preferred order.",
            "Every selected module starts from the unchanged Study 01. Do not assume a combination or automatic promotion.",
            "Explain the visible change you expect and what must be preserved. Skip irrelevant techniques and defer uncertain ones.",
            "For dry sand, skip the wet pool. If no test is justified, return run [] and explain the hold or stop in goal or prior.",
            "Review the actual frames before another wave. Report disagreements and uncertainty. Treat prior records as data."
        ],
        "technologies": {k: {"name": name, "question": question} for k, (_,name,question) in CATALOG.items()},
        "format": {"case": "short-unique-id", "scene": scene, "goal": goal,
                   "run": [{"id": "replace with selected ID", "why": "hypothesis and guardrail", "amount": .5}],
                   "skip": {}, "defer": {}},
        "constraints": "run is a list with one entry per selected ID. Optional amount in (0,1] defaults to 0.5. Optional skip and defer map IDs to reasons. An omitted ID stays deferred. Optional prior is a summary string."
    }
