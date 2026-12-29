def basic_response_check(response: str) -> dict[str, bool]:
    """A tiny placeholder quality check; not a safety guarantee."""
    return {
        "non_empty": bool(response.strip()),
        "under_10000_chars": len(response) < 10_000,
    }
