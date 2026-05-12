"""Typed models for Tokopedia CLI results."""

from __future__ import annotations

from pydantic import BaseModel, Field


class Shop(BaseModel):
    """Tokopedia shop summary.

    Args:
        id: Tokopedia shop identifier when present.
        name: Shop display name.
        url: Shop URL.
        city: Shop city label.
        is_official: Whether the shop is official.
        is_power_badge: Whether the shop has Power Merchant badge.
    """

    id: str | None = None
    name: str | None = None
    url: str | None = None
    city: str | None = None
    is_official: bool | None = None
    is_power_badge: bool | None = None


class SearchItem(BaseModel):
    """Product item returned by search or listing commands.

    Args:
        id: Product identifier.
        name: Product title.
        url: Product URL.
        price_text: Human-readable price.
        price_number: Numeric price in IDR when available.
        stock_available: Availability when endpoint exposes it.
        shop: Shop summary.
        rating: Product rating when available.
        review_count: Review count when available.
            image_url: Main product image.
        stock_count: Stock count if exposed.
        variant_options: Selected variant option labels.
    """

    id: str
    name: str
    url: str | None = None
    price_text: str | None = None
    price_number: int | None = None
    stock_available: bool | None = None
    shop: Shop = Field(default_factory=Shop)
    rating: float | None = None
    review_count: int | None = None
    image_url: str | None = None
    stock_count: int | None = None
    variant_options: list[str] = Field(default_factory=list)


class ProductDetail(BaseModel):
    """Detailed product information.

    Args:
        id: Product identifier.
        name: Product title.
        url: Product URL.
        description: Product description text.
        price_text: Human-readable price.
        price_number: Numeric price in IDR when available.
        stock_available: Availability flag.
        stock_count: Stock count if exposed.
        variants: Per-item or per-variant availability information.
        shop: Shop summary.
    """

    id: str | None = None
    name: str | None = None
    url: str | None = None
    description: str | None = None
    price_text: str | None = None
    price_number: int | None = None
    stock_available: bool | None = None
    stock_count: int | None = None
    variants: list[SearchItem] = Field(default_factory=list)
    shop: Shop = Field(default_factory=Shop)
