"""Unit tests for TokopediaClient."""

import httpx

from toko_cli.client import TokopediaClient
from toko_cli.filters import SearchFilters


def test_search_posts_graphql_and_parses_items() -> None:
    """Arrange mocked transport, act search, assert request and item."""
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["body"] = request.read().decode()
        return httpx.Response(
            200,
            json=[
                {
                    "data": {
                        "ace_search_product_v4": {
                            "data": {
                                "products": [
                                    {
                                        "id": "1",
                                        "name": "Kopi",
                                        "url": "https://www.tokopedia.com/s/kopi",
                                        "price": "Rp10.000",
                                        "shop": {"name": "S", "city": "Denpasar"},
                                    }
                                ]
                            }
                        }
                    }
                }
            ],
        )

    client = TokopediaClient(
        client=httpx.Client(transport=httpx.MockTransport(handler))
    )

    items = client.search("kopi", limit=1)

    assert seen["url"] == "https://gql.tokopedia.com/graphql/SearchProductQueryV4"
    assert "SearchProductQueryV4" in str(seen["body"])
    assert items[0].name == "Kopi"
    assert items[0].price_number == 10000


def test_search_applies_condition_and_store_location_filters() -> None:
    """Arrange filters, act search, assert params and city filtering."""
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = request.read().decode()
        return httpx.Response(
            200,
            json=[
                {
                    "data": {
                        "ace_search_product_v4": {
                            "data": {
                                "products": [
                                    {
                                        "id": "1",
                                        "name": "Kopi Bali",
                                        "price": "Rp10.000",
                                        "shop": {"name": "S", "city": "Denpasar"},
                                    },
                                    {
                                        "id": "2",
                                        "name": "Kopi Jakarta",
                                        "price": "Rp11.000",
                                        "shop": {"name": "J", "city": "Jakarta"},
                                    },
                                ]
                            }
                        }
                    }
                }
            ],
        )

    client = TokopediaClient(
        client=httpx.Client(transport=httpx.MockTransport(handler))
    )

    items = client.search(
        "kopi",
        limit=2,
        filters=SearchFilters(
            condition="used",
            store_location="denpasar",
            price_min=10_000,
            price_max=20_000,
        ),
    )

    assert "condition=2" in str(seen["body"])
    assert "pmin=10000" in str(seen["body"])
    assert "pmax=20000" in str(seen["body"])
    assert [item.name for item in items] == ["Kopi Bali"]


def test_listing_items_posts_shop_products_and_parses_stock() -> None:
    """Arrange mocked transport, act listing, assert parsed sold flag."""

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=[
                {
                    "data": {
                        "GetShopProduct": {
                            "data": [
                                {
                                    "product_id": "2",
                                    "name": "Laptop",
                                    "price": {"text_idr": "Rp2.700.000"},
                                    "flags": {"isSold": True},
                                }
                            ]
                        }
                    }
                }
            ],
        )

    client = TokopediaClient(
        client=httpx.Client(transport=httpx.MockTransport(handler))
    )

    items = client.listing_items("123", limit=1)

    assert items[0].name == "Laptop"
    assert items[0].stock_available is False


def test_detail_posts_pdp_main_info_and_parses_variants() -> None:
    """Arrange mocked PDP response, act detail, assert variants parsed."""

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=[
                {
                    "data": {
                        "pdpMainInfo": {
                            "data": {
                                "basicInfo": {
                                    "id": "3",
                                    "url": "https://www.tokopedia.com/shop/product",
                                    "shopName": "Shop",
                                }
                            },
                            "components": [
                                {
                                    "type": "product_content",
                                    "data": [
                                        {"name": "Product", "priceFmt": "Rp5.000"}
                                    ],
                                },
                                {
                                    "type": "variant",
                                    "data": [
                                        {
                                            "children": [
                                                {
                                                    "productID": "4",
                                                    "productName": "Product 16GB",
                                                    "productURL": "https://www.tokopedia.com/shop/product-16",
                                                    "price": 5000,
                                                    "priceFmt": "Rp5.000",
                                                    "optionName": ["16GB"],
                                                    "stock": {
                                                        "stock": "7",
                                                        "isBuyable": True,
                                                    },
                                                }
                                            ]
                                        }
                                    ],
                                },
                            ],
                        }
                    }
                }
            ],
        )

    client = TokopediaClient(
        client=httpx.Client(transport=httpx.MockTransport(handler))
    )

    detail = client.detail("https://www.tokopedia.com/shop/product")

    assert detail.id == "3"
    assert detail.name == "Product"
    assert detail.price_number == 5000
    assert detail.variants[0].variant_options == ["16GB"]
    assert detail.variants[0].stock_count == 7
