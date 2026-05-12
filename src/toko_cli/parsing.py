"""Parsing helpers for Tokopedia responses and URLs."""

from __future__ import annotations

import re
from typing import cast
from urllib.parse import urlparse

from .models import ProductDetail, SearchItem, Shop

object_type = object

_IDR_RE = re.compile(r"\d+")


class ParseError(ValueError):
    """Raised when a Tokopedia URL or response cannot be parsed."""


def parse_idr(value: object_type) -> int | None:
    """Parse an Indonesian Rupiah value into an integer.

    Args:
        value: Numeric or string price value such as ``"Rp8.229.000"``.

    Returns:
        Integer value in IDR, or ``None`` when no digits are present.
    """
    if isinstance(value, int):
        return value
    if not isinstance(value, str):
        return None
    digits = "".join(_IDR_RE.findall(value))
    return int(digits) if digits else None


def parse_product_url(url: str) -> tuple[str, str]:
    """Parse a Tokopedia product URL into shop domain and product key.

    Args:
        url: Product URL like ``https://www.tokopedia.com/shop/product``.

    Returns:
        ``(shop_domain, product_key)``.

    Raises:
        ParseError: If the URL does not contain both path parts.
    """
    parsed = urlparse(url)
    parts = [part for part in parsed.path.split("/") if part]
    if len(parts) < 2:
        raise ParseError("Tokopedia product URL must include shop and product slug")
    return parts[0], parts[1]


def product_to_search_item(raw: dict[str, object_type]) -> SearchItem:
    """Convert a SearchProductQueryV4 product object to a SearchItem.

    Args:
        raw: Raw product dictionary from GraphQL.

    Returns:
        Normalized search item.

    Raises:
        ParseError: If required fields are missing.
    """
    product_id = raw.get("id")
    name = raw.get("name")
    if not isinstance(product_id, str | int) or not isinstance(name, str):
        raise ParseError("product is missing id or name")

    shop_raw = raw.get("shop")
    shop = _parse_shop(shop_raw if isinstance(shop_raw, dict) else {})
    price = raw.get("price")
    return SearchItem(
        id=str(product_id),
        name=name,
        url=_str_or_none(raw.get("url")),
        price_text=_str_or_none(price),
        price_number=parse_idr(price),
        shop=shop,
        rating=_float_or_none(raw.get("ratingAverage") or raw.get("rating")),
        review_count=_int_or_none(raw.get("countReview")),
        image_url=_str_or_none(raw.get("imageUrl")),
    )


def shop_product_to_search_item(raw: dict[str, object_type]) -> SearchItem:
    """Convert a ShopProducts item object to a SearchItem.

    Args:
        raw: Raw shop product dictionary from GraphQL.

    Returns:
        Normalized listing item.

    Raises:
        ParseError: If required fields are missing.
    """
    product_id = raw.get("product_id")
    name = raw.get("name")
    if not isinstance(product_id, str | int) or not isinstance(name, str):
        raise ParseError("shop product is missing product_id or name")
    price_raw = raw.get("price")
    price_text = None
    if isinstance(price_raw, dict):
        price_text = _str_or_none(price_raw.get("text_idr"))
    flags_raw = raw.get("flags")
    is_sold = flags_raw.get("isSold") if isinstance(flags_raw, dict) else None
    image_raw = raw.get("primary_image")
    stats_raw = raw.get("stats")
    return SearchItem(
        id=str(product_id),
        name=name,
        url=_str_or_none(raw.get("product_url")),
        price_text=price_text,
        price_number=parse_idr(price_text),
        stock_available=(not is_sold) if isinstance(is_sold, bool) else None,
        image_url=(
            _str_or_none(image_raw.get("original"))
            if isinstance(image_raw, dict)
            else None
        ),
        rating=(
            _float_or_none(stats_raw.get("rating"))
            if isinstance(stats_raw, dict)
            else None
        ),
        review_count=(
            _int_or_none(stats_raw.get("reviewCount"))
            if isinstance(stats_raw, dict)
            else None
        ),
    )


def layout_to_detail(
    raw: dict[str, object_type], url: str | None = None
) -> ProductDetail:
    """Convert a PDP main-info response into ProductDetail.

    Args:
        raw: Raw ``pdpMainInfo`` object.
        url: Original product URL fallback.

    Returns:
        Normalized product details including variant children.
    """
    data = cast(
        dict[str, object_type],
        raw.get("data") if isinstance(raw.get("data"), dict) else {},
    )
    basic = cast(
        dict[str, object_type],
        data.get("basicInfo") if isinstance(data.get("basicInfo"), dict) else {},
    )
    components = cast(
        list[object_type],
        raw.get("components") if isinstance(raw.get("components"), list) else [],
    )
    flattened = _flatten_components(components)
    content = _first_component_data(components, "product_content")
    detail = _first_component_data(components, "product_detail")
    description = _description_from_detail(detail)
    price_text = _str_or_none(content.get("priceFmt")) or _first_text(
        flattened, ("priceText", "text_idr")
    )
    stock_raw = content.get("stock") if isinstance(content.get("stock"), dict) else {}
    stock_count = (
        _int_or_none(stock_raw.get("value")) if isinstance(stock_raw, dict) else None
    )
    variants = _variant_items(components)
    return ProductDetail(
        id=_str_or_none(basic.get("id")),
        name=_str_or_none(content.get("name")) or _str_or_none(basic.get("name")),
        url=_str_or_none(basic.get("url")) or url,
        description=description,
        price_text=price_text,
        price_number=parse_idr(price_text),
        stock_count=stock_count,
        stock_available=(stock_count > 0) if stock_count is not None else None,
        variants=variants,
        shop=Shop(
            id=_str_or_none(basic.get("shopID")),
            name=_str_or_none(basic.get("shopName")),
        ),
    )


def _first_component_data(
    components: list[object_type], component_type: str
) -> dict[str, object_type]:
    for component in components:
        if not isinstance(component, dict) or component.get("type") != component_type:
            continue
        data = component.get("data")
        if isinstance(data, list) and data and isinstance(data[0], dict):
            return cast(dict[str, object_type], data[0])
    return {}


def _description_from_detail(detail: dict[str, object_type]) -> str | None:
    content = detail.get("content")
    if not isinstance(content, list):
        return None
    for item in content:
        if not isinstance(item, dict):
            continue
        title = item.get("title")
        if isinstance(title, str) and title.lower() == "deskripsi":
            return _str_or_none(item.get("subtitle"))
    return None


def _variant_items(components: list[object_type]) -> list[SearchItem]:
    items: list[SearchItem] = []
    for component in components:
        if not isinstance(component, dict) or component.get("type") != "variant":
            continue
        data = component.get("data")
        if not isinstance(data, list):
            continue
        for item in data:
            if not isinstance(item, dict):
                continue
            children = item.get("children")
            if not isinstance(children, list):
                continue
            items.extend(
                _variant_child_to_item(child)
                for child in children
                if isinstance(child, dict)
            )
    return items


def _variant_child_to_item(raw: dict[object_type, object_type]) -> SearchItem:
    stock = raw.get("stock") if isinstance(raw.get("stock"), dict) else {}
    stock_count = _int_or_none(stock.get("stock")) if isinstance(stock, dict) else None
    is_buyable = stock.get("isBuyable") if isinstance(stock, dict) else None
    option_name = raw.get("optionName")
    variant_options = (
        [str(option) for option in option_name] if isinstance(option_name, list) else []
    )
    return SearchItem(
        id=str(raw.get("productID") or ""),
        name=_str_or_none(raw.get("productName")) or "",
        url=_str_or_none(raw.get("productURL")),
        price_text=_str_or_none(raw.get("priceFmt")),
        price_number=_int_or_none(raw.get("price")) or parse_idr(raw.get("priceFmt")),
        stock_available=_availability(is_buyable, stock_count),
        stock_count=stock_count,
        variant_options=variant_options,
    )


def _availability(is_buyable: object_type, stock_count: int | None) -> bool | None:
    if stock_count is not None:
        return stock_count > 0
    return is_buyable if isinstance(is_buyable, bool) else None


def _parse_shop(raw: dict[object_type, object_type]) -> Shop:
    return Shop(
        id=_str_or_none(raw.get("shopId") or raw.get("id")),
        name=_str_or_none(raw.get("name")),
        url=_str_or_none(raw.get("url")),
        city=_str_or_none(raw.get("city")),
        is_official=_bool_or_none(raw.get("isOfficial")),
        is_power_badge=_bool_or_none(raw.get("isPowerBadge")),
    )


def _flatten_components(values: list[object_type]) -> list[dict[str, object_type]]:
    out: list[dict[str, object_type]] = []
    stack = list(values)
    while stack:
        current = stack.pop()
        if isinstance(current, dict):
            out.append(current)
            stack.extend(current.values())
        elif isinstance(current, list):
            stack.extend(current)
    return out


def _first_text(
    values: list[dict[str, object_type]], keys: tuple[str, ...]
) -> str | None:
    for item in values:
        for key in keys:
            value = item.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return None


def _first_int(
    values: list[dict[str, object_type]], keys: tuple[str, ...]
) -> int | None:
    for item in values:
        for key in keys:
            value = _int_or_none(item.get(key))
            if value is not None:
                return value
    return None


def _str_or_none(value: object_type) -> str | None:
    return value if isinstance(value, str) and value else None


def _int_or_none(value: object_type) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return None


def _float_or_none(value: object_type) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return None
    return None


def _bool_or_none(value: object_type) -> bool | None:
    return value if isinstance(value, bool) else None
