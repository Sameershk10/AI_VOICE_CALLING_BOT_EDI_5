"""Product facts supplied by a campaign. No external retrieval is performed."""

from typing import Callable, Mapping

_lookup: Callable[[str], Mapping | None] | None = None


def configure_product_lookup(lookup: Callable[[str], Mapping | None]) -> None:
    """Provide the application's campaign lookup function."""
    global _lookup
    _lookup = lookup


def lookup_product(campaign_id: str | None) -> dict:
    if not campaign_id or _lookup is None:
        return {}
    return product_facts(_lookup(campaign_id))


def product_facts(product: Mapping | None) -> dict:
    """Return the available product fields for use in a conversation."""
    if not product:
        return {}
    benefits = product.get("benefits") or []
    if isinstance(benefits, str):
        benefits = [item.strip() for item in benefits.splitlines() if item.strip()]
    return {
        "name": str(product.get("name") or ""),
        "description": str(product.get("description") or ""),
        "price": str(product.get("price") or ""),
        "benefits": list(benefits),
    }
