"""HTTP client for Tokopedia public web GraphQL endpoints."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from urllib.parse import urlencode

import httpx

from .filters import SearchFilters, city_matches
from .html_detail import HtmlDetailParser
from .models import ProductDetail, SearchItem
from .parsing import (
    ParseError,
    layout_to_detail,
    parse_product_url,
    product_to_search_item,
    shop_product_to_search_item,
)
from .queries import PDP_MAIN_INFO_QUERY, SEARCH_PRODUCT_QUERY_V4, SHOP_PRODUCTS_QUERY

GRAPHQL_BASE = "https://gql.tokopedia.com/graphql"
DEFAULT_CITY_ID = "176"
DEFAULT_DISTRICT_ID = "2274"


class TokopediaError(RuntimeError):
    """Raised for Tokopedia HTTP or GraphQL failures."""


class TokopediaClient:
    """Tokopedia public web GraphQL client.

    Args:
        timeout: Request timeout in seconds.
        client: Optional injected ``httpx.Client`` for tests.

    Raises:
        TokopediaError: Methods raise this for HTTP, JSON, or GraphQL failures.
    """

    def __init__(
        self, timeout: float = 20.0, client: httpx.Client | None = None
    ) -> None:
        self._owns_client = client is None
        self._client = client or httpx.Client(
            timeout=timeout,
            http2=True,
            follow_redirects=True,
            headers=_default_headers(),
        )

    def close(self) -> None:
        """Close the underlying HTTP client."""
        self._client.close()

    def __enter__(self) -> TokopediaClient:
        """Enter a context manager and return this client."""
        return self

    def __exit__(self, *_exc: object) -> None:
        """Close owned resources when leaving a context manager."""
        if self._owns_client:
            self.close()

    def search(
        self,
        query: str,
        limit: int = 20,
        page: int = 1,
        filters: SearchFilters | None = None,
    ) -> list[SearchItem]:
        """Search Tokopedia products.

        Args:
            query: Search keyword.
            limit: Maximum number of products to request.
            page: One-based result page.
            filters: Optional search filters.

        Returns:
            Normalized search items.
        """
        active_filters = filters or SearchFilters()
        request_limit = limit
        params = _search_params(
            query=query,
            limit=request_limit,
            page=page,
            filters=active_filters,
        )
        items = self._search_page(params)
        filtered = [
            item
            for item in items
            if city_matches(item.shop.city, active_filters.store_location)
        ]
        next_page = page + 1
        if (
            active_filters.store_location_id is not None
            or not active_filters.store_location
        ):
            return filtered[:limit]
        fallback_limit = 60
        while (
            active_filters.store_location
            and len(filtered) < limit
            and next_page <= page + active_filters.max_filter_pages - 1
        ):
            next_params = _search_params(
                query=query,
                limit=fallback_limit,
                page=next_page,
                filters=active_filters,
            )
            filtered.extend(
                item
                for item in self._search_page(next_params)
                if city_matches(item.shop.city, active_filters.store_location)
            )
            filtered = _dedupe_items(filtered)
            next_page += 1
        return filtered[:limit]

    def _search_page(self, params: str) -> list[SearchItem]:
        payload: list[dict[str, object]] = [
            {
                "operationName": "SearchProductQueryV4",
                "variables": {"params": params},
                "query": SEARCH_PRODUCT_QUERY_V4,
            }
        ]
        data = self._post("SearchProductQueryV4", payload)
        products = _dig(data, 0, "data", "ace_search_product_v4", "data", "products")
        if not isinstance(products, list):
            raise TokopediaError("Search response did not include products")
        items = _parse_items(products, product_to_search_item)
        if products and not items:
            raise TokopediaError("Search response products used an unsupported shape")
        return items

    def listing_items(
        self,
        shop_id: str,
        limit: int = 20,
        page: int = 1,
        keyword: str | None = None,
    ) -> list[SearchItem]:
        """Fetch products from a Tokopedia shop/listing.

        Args:
            shop_id: Tokopedia shop identifier.
            limit: Maximum number of products to request.
            page: One-based result page.
            keyword: Optional in-shop product keyword.

        Returns:
            Normalized listing items with per-item price and sold availability.
        """
        variables = {
            "sid": shop_id,
            "page": page,
            "perPage": limit,
            "keyword": keyword,
            "etalaseId": "etalase",
            "sort": 1,
            "user_districtId": DEFAULT_DISTRICT_ID,
            "user_cityId": DEFAULT_CITY_ID,
            "user_lat": "",
            "user_long": "",
        }
        payload: list[dict[str, object]] = [
            {
                "operationName": "ShopProducts",
                "variables": variables,
                "query": SHOP_PRODUCTS_QUERY,
            }
        ]
        data = self._post("ShopProducts", payload)
        products = _dig(data, 0, "data", "GetShopProduct", "data")
        if not isinstance(products, list):
            raise TokopediaError("ShopProducts response did not include products")
        items = _parse_items(products, shop_product_to_search_item)
        if products and not items:
            raise TokopediaError(
                "ShopProducts response products used an unsupported shape"
            )
        return items

    def detail(self, product_url: str) -> ProductDetail:
        """Fetch product description, price, stock, and shop metadata.

        Args:
            product_url: Tokopedia product URL.

        Returns:
            Best-effort product details. Tokopedia changes PDP GraphQL shape often;
            unknown fields are searched recursively for price/stock/description.

        Raises:
            ParseError: If the URL cannot be parsed.
            TokopediaError: If the request or response fails.
        """
        shop_domain, product_key = parse_product_url(product_url)
        variables = {
            "shopDomain": shop_domain,
            "productKey": product_key,
            "layoutID": "",
            "extraPayload": "",
            "queryParam": "",
            "source": "P1",
            "userLocation": {
                "addressID": "",
                "districtID": DEFAULT_DISTRICT_ID,
                "postalCode": "",
                "latlon": "",
                "cityID": DEFAULT_CITY_ID,
            },
        }
        payload: list[dict[str, object]] = [
            {
                "operationName": "PDPMainInfo",
                "variables": variables,
                "query": PDP_MAIN_INFO_QUERY,
            }
        ]
        previous_headers = dict(self._client.headers)
        self._client.headers.update(_pdp_headers())
        try:
            data = self._post("PDPMainInfo", payload)
        except TokopediaError:
            return self._detail_from_html(product_url)
        finally:
            self._client.headers.clear()
            self._client.headers.update(previous_headers)
        layout = _dig(data, 0, "data", "pdpMainInfo")
        if not isinstance(layout, dict):
            return self._detail_from_html(product_url)
        return layout_to_detail(layout, product_url)

    def _detail_from_html(self, product_url: str) -> ProductDetail:
        response = self._client.get(product_url)
        response.raise_for_status()
        return HtmlDetailParser().parse(product_url, response.text)

    def _post(self, operation: str, payload: list[dict[str, object]]) -> object:
        endpoint = f"{GRAPHQL_BASE}/{operation}"
        try:
            response = self._client.post(endpoint, json=payload)
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPError as exc:
            raise TokopediaError(f"Tokopedia request failed: {exc}") from exc
        except ValueError as exc:
            raise TokopediaError("Tokopedia returned invalid JSON") from exc
        _raise_graphql_errors(data)
        return data


def _default_headers() -> dict[str, str]:
    return {
        "accept": "*/*",
        "accept-language": "en-US,en;q=0.9,id;q=0.8",
        "content-type": "application/json",
        "origin": "https://www.tokopedia.com",
        "referer": "https://www.tokopedia.com/",
        "sec-fetch-site": "same-site",
        "user-agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/145.0.0.0 Safari/537.36"
        ),
        "x-device": "default_v3",
        "x-source": "tokopedia-lite",
        "x-tkpd-lite-service": "zeus",
    }


def _pdp_headers() -> dict[str, str]:
    return {
        "x-device": "desktop",
        "x-tkpd-akamai": "pdpMainInfo",
        "x-tkpd-pdpb": "0",
        "x-source": "tokopedia-lite",
    }


def _search_params(
    query: str,
    limit: int,
    page: int,
    filters: SearchFilters | None = None,
) -> str:
    start = max(page - 1, 0) * limit
    params = {
        "device": "desktop",
        "navsource": "",
        "ob": "23",
        "page": page,
        "q": query,
        "related": "true",
        "rows": limit,
        "safe_search": "false",
        "scheme": "https",
        "shipping": "",
        "source": "search",
        "srp_component_id": "02.01.00.00",
        "st": "product",
        "start": start,
        "topads_bucket": "true",
        "unique_id": "",
        "user_addressId": "",
        "user_cityId": DEFAULT_CITY_ID,
        "user_districtId": DEFAULT_DISTRICT_ID,
        "user_id": "",
        "user_lat": "",
        "user_long": "",
        "user_postCode": "",
        "user_warehouseId": "0",
        "variants": "",
        "warehouses": "",
    }
    active_filters = filters or SearchFilters()
    condition_code = active_filters.condition_code
    if condition_code is not None:
        params["condition"] = condition_code
    if active_filters.price_min is not None:
        params["pmin"] = active_filters.price_min
    if active_filters.price_max is not None:
        params["pmax"] = active_filters.price_max
    store_location_id = active_filters.store_location_id
    if store_location_id is not None:
        params["fcity"] = store_location_id
    return urlencode(params)


def _dig(value: object, *path: object) -> object:
    current = value
    for key in path:
        if isinstance(key, int) and isinstance(current, list) and len(current) > key:
            current = current[key]
        elif isinstance(key, str) and isinstance(current, dict):
            current = current.get(key)
        else:
            return None
    return current


def _dedupe_items(items: list[SearchItem]) -> list[SearchItem]:
    deduped: list[SearchItem] = []
    seen: set[str] = set()
    for item in items:
        key = item.url or item.id
        if key in seen:
            continue
        seen.add(key)
        deduped.append(item)
    return deduped


def _parse_items(
    raw_items: Iterable[object], parser: Callable[[dict[str, object]], SearchItem]
) -> list[SearchItem]:
    parsed: list[SearchItem] = []
    for raw in raw_items:
        if not isinstance(raw, dict):
            continue
        try:
            parsed.append(parser(raw))
        except ParseError:
            continue
    return parsed


def _raise_graphql_errors(data: object) -> None:
    if not isinstance(data, list):
        return
    errors: list[str] = []
    for item in data:
        if not isinstance(item, dict) or "errors" not in item:
            continue
        raw_errors = item.get("errors")
        if isinstance(raw_errors, list):
            errors.extend(str(error) for error in raw_errors)
    if errors:
        raise TokopediaError("Tokopedia GraphQL error: " + "; ".join(errors))
