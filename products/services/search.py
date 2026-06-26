"""
Three-tier relevance ranking for product search.

Tier 1: Category matches query (highest priority)
Tier 2: Tag matches query when category does not match
Tier 3: Name or description contains query (lowest priority)
"""

from dataclasses import dataclass
from typing import Iterable

from ..models import Product


@dataclass
class RankedProduct:
    product: Product
    relevance_score: float
    rank_reason: str
    tier: int


def _normalize(text: str) -> str:
    return text.strip().lower()


def _partial_match(query: str, target: str) -> bool:
    """Case-insensitive partial match in either direction."""
    q, t = _normalize(query), _normalize(target)
    return q in t or t in q


def _category_matches(query: str, category: str) -> bool:
    return _partial_match(query, category)


def _tag_match_score(query: str, tags: list[str]) -> tuple[float, str]:
    """Return (score 0-1, reason) for best tag match."""
    q = _normalize(query)
    best_score = 0.0
    best_tag = ''

    for tag in tags:
        t = _normalize(tag)
        if t == q:
            score = 1.0
        elif q in t or t in q:
            score = 0.7 + (len(q) / max(len(t), 1)) * 0.2
        else:
            continue
        if score > best_score:
            best_score = score
            best_tag = tag

    reason = f'Tag match ({best_tag})' if best_tag else ''
    return best_score, reason


def _text_match_score(query: str, product: Product) -> tuple[float, str]:
    q = _normalize(query)
    name = _normalize(product.product_name)
    desc = _normalize(product.product_description)

    if q in name:
        return 0.5 + min(len(q) / max(len(name), 1), 0.3), 'Name match'
    if q in desc:
        return 0.3 + min(len(q) / max(len(desc), 1), 0.2), 'Description match'
    return 0.0, ''


def _count_matching_tags(query: str, tags: list[str]) -> int:
    q = _normalize(query)
    return sum(1 for tag in tags if q in _normalize(tag) or _normalize(tag) in q)


def rank_product(query: str, product: Product) -> RankedProduct | None:
    """Score a single product against a query. Returns None if no match."""
    q = _normalize(query)
    if not q:
        return None

    tags = product.tag_list()

    if _category_matches(q, product.category):
        tag_hits = _count_matching_tags(q, tags)
        base = 0.85
        tag_bonus = min(tag_hits * 0.03, 0.10)
        score = min(base + tag_bonus, 1.0)
        return RankedProduct(
            product=product,
            relevance_score=round(score, 2),
            rank_reason='Category match',
            tier=1,
        )

    tag_score, tag_reason = _tag_match_score(q, tags)
    if tag_score > 0:
        score = 0.40 + tag_score * 0.25
        return RankedProduct(
            product=product,
            relevance_score=round(min(score, 0.69), 2),
            rank_reason=tag_reason,
            tier=2,
        )

    text_score, text_reason = _text_match_score(q, product)
    if text_score > 0:
        return RankedProduct(
            product=product,
            relevance_score=round(text_score, 2),
            rank_reason=text_reason,
            tier=3,
        )

    return None


def search_products(
    queryset: Iterable[Product],
    query: str,
    limit: int = 20,
    category_filter: str | None = None,
) -> tuple[list[RankedProduct], int]:
    """
    Search and rank products. Returns (ranked_results, total_matching_count).
    """
    if category_filter:
        queryset = [p for p in queryset if p.category == category_filter]

    ranked: list[RankedProduct] = []
    for product in queryset:
        result = rank_product(query, product)
        if result:
            ranked.append(result)

    ranked.sort(key=lambda r: (r.tier, -r.relevance_score, r.product.id))

    total = len(ranked)
    return ranked[:limit], total
