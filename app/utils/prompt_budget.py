import copy
import json
from typing import Any

PATCH_LIMITS = (2000, 1000, 500, 200, 0)

TRUNCATION_MARKER = "\n...[patch truncated to fit prompt budget]"


def to_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, default=str)


def _shrink_patches(node: Any, limit: int) -> None:
    """Recursively cut every ``patch`` string to ``limit`` chars."""

    if isinstance(node, dict):
        for key, value in node.items():
            if (
                key == "patch"
                and isinstance(value, str)
                and len(value) > limit
            ):
                node[key] = (
                    value[:limit] + TRUNCATION_MARKER
                    if limit
                    else "[patch omitted to fit prompt budget]"
                )
            else:
                _shrink_patches(value, limit)

    elif isinstance(node, list):
        for item in node:
            _shrink_patches(item, limit)


def fit_to_budget(
    items: list[dict[str, Any]],
    max_chars: int,
) -> tuple[str, str | None]:
    """
    Return ``(json_text, note)``. ``note`` is None when nothing
    had to be cut.
    """

    text = to_json(items)

    if len(text) <= max_chars:
        return text, None

    working = copy.deepcopy(items)
    patch_limit_used = None

    for limit in PATCH_LIMITS:
        _shrink_patches(working, limit)
        patch_limit_used = limit
        text = to_json(working)

        if len(text) <= max_chars:
            break

    dropped = 0

    while len(text) > max_chars and len(working) > 1:
        working.pop()
        dropped += 1
        text = to_json(working)

    notes = []

    if patch_limit_used is not None:
        notes.append(
            "code patches were truncated to at most "
            f"{patch_limit_used} characters each"
        )

    if dropped:
        notes.append(
            f"the {dropped} oldest item(s) were omitted entirely"
        )

    return text, (
        "Input was too large for one prompt: "
        + "; ".join(notes)
        + ". Lower confidence where this matters."
    )
