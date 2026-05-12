"""HTML fallback parser for Tokopedia product pages."""

from __future__ import annotations

import html
import re

from .models import ProductDetail, Shop
from .parsing import parse_idr, parse_product_url

_META_RE = re.compile(
    r'<meta\s+(?=[^>]*\b(?:name|property|itemprop)=["\'](?P<key>[^"\']+)["\'])'
    r'(?=[^>]*\bcontent=["\'](?P<value>[^"\']*)["\'])[^>]*>',
    re.IGNORECASE,
)
_TITLE_RE = re.compile(r"<title[^>]*>(?P<title>.*?)</title>", re.IGNORECASE | re.DOTALL)


class HtmlDetailParser:
    """Parse product details from Tokopedia SSR/meta HTML."""

    def parse(self, product_url: str, html_text: str) -> ProductDetail:
        """Parse a product page into ProductDetail.

        Args:
            product_url: Original product URL.
            html_text: HTML response body.

        Returns:
            Best-effort product detail parsed from metadata.
        """
        meta = _extract_meta(html_text)
        shop_domain, _product_key = parse_product_url(product_url)
        title = _first(
            meta,
            "og:title",
            "twitter:title",
            "title",
        ) or _extract_title(html_text)
        name, shop_name = _split_title(title)
        description = _first(
            meta, "description", "og:description", "twitter:description"
        )
        price_number = parse_idr(_first(meta, "product:price:amount", "twitter:data1"))
        price_text = _first(meta, "twitter:data1")
        product_id = _first(
            meta,
            "branch:deeplink:$android_deeplink_path",
            "branch:deeplink:$ios_deeplink_path",
        )
        if product_id and "/" in product_id:
            product_id = product_id.rsplit("/", 1)[-1]
        return ProductDetail(
            id=product_id,
            name=name,
            url=product_url,
            description=description,
            price_text=price_text,
            price_number=price_number,
            stock_available=_stock_from_html(html_text),
            shop=Shop(name=shop_name, url=f"https://www.tokopedia.com/{shop_domain}"),
        )


def _extract_meta(html_text: str) -> dict[str, str]:
    meta: dict[str, str] = {}
    for match in _META_RE.finditer(html_text):
        key = html.unescape(match.group("key"))
        value = html.unescape(match.group("value"))
        meta[key] = value
    return meta


def _extract_title(html_text: str) -> str | None:
    match = _TITLE_RE.search(html_text)
    if not match:
        return None
    return html.unescape(re.sub(r"\s+", " ", match.group("title")).strip())


def _first(values: dict[str, str], *keys: str) -> str | None:
    for key in keys:
        value = values.get(key)
        if value:
            return value
    return None


def _split_title(title: str | None) -> tuple[str | None, str | None]:
    if not title:
        return None, None
    if " di " in title:
        name, rest = title.split(" di ", 1)
        shop_name = rest.split(" | ", 1)[0].strip() or None
        return name.strip() or None, shop_name
    if " - " in title:
        parts = [part.strip() for part in title.split(" - ") if part.strip()]
        return parts[0] if parts else title, parts[-1] if len(parts) > 1 else None
    return title, None


def _stock_from_html(html_text: str) -> bool | None:
    lowered = html_text.lower()
    if "stok habis" in lowered or "sold out" in lowered:
        return False
    if "tambah ke keranjang" in lowered or "beli langsung" in lowered:
        return True
    return None
