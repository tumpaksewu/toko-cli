"""Collect Tokopedia electronic item prices slowly into CSV."""

from __future__ import annotations

import csv
import random
import time
from pathlib import Path
from urllib.parse import urlparse

from toko_cli.client import TokopediaClient, TokopediaError
from toko_cli.models import SearchItem

QUERIES = [
    "Mac Mini M4 16GB 256GB",
    "Mac Mini M4 16GB 512GB",
    "Mac Mini M4 24GB 512GB",
    "MacBook Air M3 13 16GB 512GB",
    "MacBook Air M2 13 8GB 256GB",
    "MacBook Pro M4 14 16GB 512GB",
    "iPad Air M2 11 128GB WiFi",
    "iPad Pro M4 11 256GB WiFi",
    "iPhone 15 128GB Black",
    "iPhone 15 Pro 256GB Natural Titanium",
    "iPhone 16 128GB Ultramarine",
    "Samsung Galaxy S24 Ultra 12GB 256GB",
    "Samsung Galaxy S24 FE 8GB 256GB",
    "Samsung Galaxy Z Fold 6 12GB 256GB",
    "Samsung Galaxy Tab S9 FE 6GB 128GB",
    "Xiaomi 14T Pro 12GB 512GB",
    "Redmi Note 13 Pro 5G 8GB 256GB",
    "POCO F6 12GB 512GB",
    "Oppo Reno 12 Pro 5G 12GB 512GB",
    "Vivo V40 5G 12GB 512GB",
    "Asus ROG Phone 8 16GB 512GB",
    "Google Pixel 8 Pro 12GB 128GB",
    "Sony WH-1000XM5 Black",
    "Sony WF-1000XM5 Black",
    "Apple AirPods Pro 2 USB C",
    "Apple AirPods 4 ANC",
    "Bose QuietComfort Ultra Headphones",
    "JBL Live Beam 3",
    "Marshall Major V Black",
    "Logitech MX Master 3S Graphite",
    "Logitech MX Keys S Wireless",
    "Keychron K2 Pro RGB Brown Switch",
    "Razer DeathAdder V3 Pro",
    "SteelSeries Apex Pro TKL Wireless",
    "ASUS ROG Ally Z1 Extreme 512GB",
    "Lenovo Legion Go Z1 Extreme 512GB",
    "Steam Deck OLED 1TB",
    "Nintendo Switch OLED White",
    "PlayStation 5 Slim Disc Edition",
    "Xbox Series X 1TB",
    "ASUS Vivobook 14 OLED A1405VA i5 13500H 16GB 512GB",
    "ASUS Zenbook 14 OLED UX3405MA Ultra 7 16GB 1TB",
    "ASUS ROG Zephyrus G14 Ryzen 9 RTX 4060",
    "Lenovo Yoga Slim 7 Ultra 7 16GB 1TB",
    "Lenovo ThinkPad X1 Carbon Gen 12 Ultra 7 32GB 1TB",
    "Lenovo Legion 5 Ryzen 7 RTX 4060 16GB 512GB",
    "HP Spectre x360 14 Ultra 7 16GB 1TB",
    "HP Victus 15 Ryzen 5 RTX 4050",
    "Dell XPS 13 9340 Ultra 7 16GB 512GB",
    "Acer Swift Go 14 OLED Ultra 5 16GB 512GB",
    "Acer Nitro V 15 i5 RTX 4050",
    "MSI Modern 14 C13M i5 1335U 16GB 512GB",
    "MSI Thin 15 i7 RTX 4050",
    "Gigabyte G5 KF i5 RTX 4060",
    "Samsung Odyssey G5 27 inch 165Hz",
    "LG UltraGear 27GP850 27 inch 180Hz",
    "Dell UltraSharp U2723QE 4K USB C",
    "BenQ PD2705U 27 inch 4K",
    "ASUS ProArt PA279CV 27 inch 4K",
    "AOC 24G4 180Hz IPS",
    "Xiaomi Monitor A27i 100Hz",
    "Samsung T7 Shield SSD 1TB",
    "Samsung 990 Pro NVMe 2TB",
    "WD Black SN850X 2TB NVMe",
    "Seagate Expansion 2TB Portable HDD",
    "SanDisk Extreme Portable SSD 1TB",
    "Crucial MX500 1TB SSD",
    "Kingston Fury Beast DDR5 32GB 6000MHz",
    "Corsair Vengeance DDR5 32GB 6000MHz",
    "NVIDIA RTX 4060 Ti 8GB",
    "NVIDIA RTX 4070 Super 12GB",
    "AMD Radeon RX 7800 XT 16GB",
    "Intel Core i5 14600K",
    "AMD Ryzen 7 7800X3D",
    "ASUS TUF B650M Plus WiFi",
    "MSI B760M Mortar WiFi DDR5",
    "Corsair RM750e 750W Gold",
    "Cooler Master MWE 650 Bronze V2",
    "NZXT H5 Flow Black",
    "Lian Li Lancool 216 Black",
    "Synology DS224 Plus NAS",
    "QNAP TS-464 4 Bay NAS",
    "TP-Link Archer AX73 AX5400",
    "TP-Link Deco X50 3 Pack",
    "Ubiquiti UniFi U6 Plus",
    "Mikrotik hAP ax3",
    "DJI Osmo Pocket 3 Creator Combo",
    "DJI Mini 4 Pro Fly More Combo",
    "GoPro Hero 13 Black",
    "Insta360 X4 8K",
    "Canon EOS R50 Kit 18-45mm",
    "Sony ZV-E10 Kit 16-50mm",
    "Fujifilm X-S20 Body",
    "Nikon Z30 Kit 16-50mm",
    "Anker PowerCore 737 24000mAh",
    "UGREEN Nexode 100W GaN Charger",
    "Baseus Blade 100W Power Bank",
    "Apple Watch Series 10 46mm GPS",
    "Samsung Galaxy Watch 7 44mm",
    "Garmin Forerunner 265",
    "Kindle Paperwhite 16GB 2024",
    "Sony WF-1000XM5 Black",
    "Keychron K2 Pro RGB Brown Switch",
    "ASUS Vivobook 14 OLED A1405VA i5 13500H 16GB 512GB",
    "Gigabyte G5 KF i5 RTX 4060 16GB 512GB",
    "LG UltraGear 27GP850 27 inch 180Hz",
    "Canon EOS R10 Kit 18-45mm",
    "Sony WH-CH720N Black",
    "Logitech G Pro X Superlight 2 Black",
    "Samsung Galaxy Buds3 Pro Silver",
    "Apple Magic Keyboard Touch ID USB C",
    "Anker 737 Charger 120W GaN",
    "Ugreen Revodok Pro 210 10 in 1 USB C Hub",
    "Elgato Stream Deck MK2 Black",
    "Wacom One 13 Touch",
    "XP Pen Deco Pro MW Gen 2",
    "Rode Wireless GO II",
    "Shure MV7X Podcast Microphone",
    "Audio Technica ATH M50xBT2 Black",
    "Epson L3250 WiFi Printer",
]

OUTPUT = Path("data/electronics_prices.csv")
TARGET_ROWS = 100
SLEEP_SECONDS = (2.0, 4.0)


def main() -> None:
    """Collect up to 100 distinct Tokopedia items into a CSV."""
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    rows = _load_existing_rows()
    seen_urls = {row["url"] for row in rows if row.get("url")}
    with TokopediaClient(timeout=30.0) as client:
        for index, query in enumerate(QUERIES, start=1):
            if len(rows) >= TARGET_ROWS:
                break
            if any(row.get("query") == query for row in rows):
                continue
            print(f"[{index}/{len(QUERIES)}] search: {query}")
            try:
                candidates = client.search(query, limit=3)
            except TokopediaError as exc:
                print(f"  search error: {exc}")
                _nap()
                continue
            selected = _select_candidate(candidates, seen_urls)
            if selected is None or selected.url is None:
                print("  no candidate")
                _nap()
                continue
            seen_urls.add(_canonical(selected.url))
            try:
                detail = client.detail(selected.url)
            except (TokopediaError, ValueError) as exc:
                print(f"  detail error: {exc}")
                _append_item(rows, query, selected)
                _write_rows(rows)
                _nap()
                continue
            variants = [variant for variant in detail.variants if variant.url]
            if variants:
                variant = _best_variant(variants, query)
                _append_item(rows, query, variant)
                print(f"  variant: {variant.variant_options} {variant.price_text}")
            else:
                fallback = SearchItem(
                    id=detail.id or selected.id,
                    name=detail.name or selected.name,
                    url=detail.url or selected.url,
                    price_text=detail.price_text or selected.price_text,
                    price_number=detail.price_number or selected.price_number,
                    stock_available=detail.stock_available or selected.stock_available,
                    stock_count=detail.stock_count or selected.stock_count,
                    shop=detail.shop or selected.shop,
                )
                _append_item(rows, query, fallback)
                print(f"  item: {fallback.price_text}")
            _write_rows(rows)
            _nap()
    _write_rows(rows)
    print(f"wrote {len(rows)} rows to {OUTPUT}")


def _load_existing_rows() -> list[dict[str, str]]:
    if not OUTPUT.exists():
        return []
    with OUTPUT.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def _select_candidate(
    items: list[SearchItem], seen_urls: set[str]
) -> SearchItem | None:
    for item in items:
        if item.url and _canonical(item.url) not in seen_urls:
            return item
    return None


def _best_variant(items: list[SearchItem], query: str) -> SearchItem:
    query_tokens = _tokens(query)
    return max(
        items,
        key=lambda item: len(query_tokens & _tokens(" ".join(item.variant_options))),
    )


def _append_item(rows: list[dict[str, str]], query: str, item: SearchItem) -> None:
    stock = "available" if item.stock_available else "out of stock"
    rows.append(
        {
            "query": query,
            "item_name": item.name,
            "variant": " | ".join(item.variant_options),
            "price": item.price_text or str(item.price_number or ""),
            "price_number": str(item.price_number or ""),
            "url": item.url or "",
            "stock_status": stock,
        }
    )


def _write_rows(rows: list[dict[str, str]]) -> None:
    fieldnames = [
        "query",
        "item_name",
        "variant",
        "price",
        "price_number",
        "url",
        "stock_status",
    ]
    with OUTPUT.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _tokens(value: str) -> set[str]:
    return {
        token.lower() for token in value.replace("/", " ").replace("-", " ").split()
    }


def _canonical(url: str) -> str:
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"


def _nap() -> None:
    time.sleep(random.uniform(*SLEEP_SECONDS))


if __name__ == "__main__":
    main()
