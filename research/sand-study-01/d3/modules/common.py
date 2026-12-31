"""Guard every experimental change against an ambiguous or incompatible study."""
def replace_once(source: str, old: str, new: str) -> str:
    if not old or source.count(old) != 1:
        raise ValueError(f"Expected exactly one Study 01 anchor: {old[:70]!r}")
    return source.replace(old, new, 1)
