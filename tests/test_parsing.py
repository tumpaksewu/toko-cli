"""Unit tests for parsing helpers."""

import pytest

from toko_cli.parsing import (
    ParseError,
    parse_idr,
    parse_product_url,
    product_to_search_item,
    shop_product_to_search_item,
)


def test_parse_idr_extracts_digits() -> None:
    """Arrange price text, act parse, assert integer rupiah."""
    assert parse_idr("Rp8.229.000") == 8229000


def test_parse_product_url_returns_shop_and_key() -> None:
    """Arrange product URL, act parse, assert path parts."""
    assert parse_product_url("https://www.tokopedia.com/acme/some-product?x=1") == (
        "acme",
        "some-product",
    )


def test_parse_product_url_rejects_invalid_url() -> None:
    """Arrange invalid URL, act parse, assert loud failure."""
    with pytest.raises(ParseError):
        parse_product_url("https://www.tokopedia.com/acme")


def test_product_to_search_item_normalizes_search_product() -> None:
    """Arrange search product dict, act normalize, assert key fields."""
    item = product_to_search_item(
        {
            "id": "123",
            "name": "Kopi Arabika",
            "url": "https://www.tokopedia.com/shop/kopi",
            "price": "Rp90.000",
            "ratingAverage": "4.9",
            "countReview": 12,
            "shop": {"shopId": "9", "name": "Coffee Shop", "city": "Bandung"},
        }
    )

    assert item.id == "123"
    assert item.price_number == 90000
    assert item.shop.name == "Coffee Shop"
    assert item.rating == 4.9


def test_shop_product_to_search_item_sets_stock_from_sold_flag() -> None:
    """Arrange shop product dict, act normalize, assert availability."""
    item = shop_product_to_search_item(
        {
            "product_id": 456,
            "name": "Laptop",
            "product_url": "https://www.tokopedia.com/shop/laptop",
            "price": {"text_idr": "Rp2.700.000"},
            "flags": {"isSold": False},
            "stats": {"reviewCount": "3", "rating": 5},
        }
    )

    assert item.id == "456"
    assert item.price_number == 2700000
    assert item.stock_available is True
    assert item.review_count == 3
