"""Response helper utilities."""

from __future__ import annotations

from typing import Any


def paginate(items: list[Any], total: int, page: int, page_size: int) -> dict[str, Any]:
    """Build a uniform paginated API envelope."""
    total_pages = max(1, (total + page_size - 1) // page_size) if page_size > 0 else 1
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }
