"""Command-line interface for Tokopedia search."""

from __future__ import annotations

import json
import sys
from typing import Annotated

import typer
from pydantic import BaseModel
from rich.console import Console
from rich.table import Table

from .client import TokopediaClient, TokopediaError
from .filters import FilterError, SearchFilters
from .models import SearchItem

app = typer.Typer(
    help=(
        "Tokopedia public web search CLI. No login/cookies required. "
        "Examples: toko search 'iphone 17' --limit 10; "
        "toko search 'iphone 17' --store-location Denpasar --price-min 100000 "
        "--price-max 300000 --json; toko detail PRODUCT_URL."
    )
)
console = Console()


def search(
    query: Annotated[str, typer.Argument(help="Search keyword")],
    limit: Annotated[int, typer.Option(min=1, max=60, help="Max results")] = 20,
    page: Annotated[int, typer.Option(min=1, help="Search page")] = 1,
    condition: Annotated[
        str | None,
        typer.Option(help="Product condition: new or used"),
    ] = None,
    store_location: Annotated[
        str | None,
        typer.Option(help="Shop city/location filter, e.g. Denpasar or fcity id"),
    ] = None,
    price_min: Annotated[
        int | None,
        typer.Option("--price-min", min=0, help="Minimum price in IDR"),
    ] = None,
    price_max: Annotated[
        int | None,
        typer.Option("--price-max", min=0, help="Maximum price in IDR"),
    ] = None,
    max_filter_pages: Annotated[
        int,
        typer.Option(min=1, help="Pages to scan when client-side filters are active"),
    ] = 5,
    json_output: Annotated[bool, typer.Option("--json", help="Print JSON")] = False,
) -> None:
    """Search Tokopedia products; filters are server-side when known.

    Examples:
      toko search "iphone 17" --limit 10
      toko search "iphone 17" --store-location Denpasar --json
      toko search "iphone 17" --price-min 100000 --price-max 300000

    Notes:
      No login/cookies required. --store-location accepts known city names
      such as Denpasar, or Tokopedia fcity ids. Unknown city names use slower
      client-side fallback scanning.
    """
    try:
        filters = SearchFilters(
            condition=condition,
            store_location=store_location,
            price_min=price_min,
            price_max=price_max,
            max_filter_pages=max_filter_pages,
        )
        filters.validate()
        with TokopediaClient() as client:
            items = client.search(
                query=query,
                limit=limit,
                page=page,
                filters=filters,
            )
    except (TokopediaError, FilterError) as exc:
        _fail(str(exc))
    _print_items(items, json_output)


def listing(
    shop_id: Annotated[str, typer.Argument(help="Tokopedia shop id")],
    limit: Annotated[int, typer.Option(min=1, max=80, help="Max results")] = 20,
    page: Annotated[int, typer.Option(min=1, help="Listing page")] = 1,
    keyword: Annotated[str | None, typer.Option(help="Optional in-shop search")] = None,
    json_output: Annotated[bool, typer.Option("--json", help="Print JSON")] = False,
) -> None:
    """Inspect a shop/listing and return its product items.

    Args:
        shop_id: Tokopedia shop identifier.
        limit: Maximum number of products.
        page: One-based page number.
        keyword: Optional in-shop product keyword.
        json_output: Whether to print JSON instead of a table.

    Raises:
        typer.Exit: When Tokopedia request fails.
    """
    try:
        with TokopediaClient() as client:
            items = client.listing_items(
                shop_id=shop_id,
                limit=limit,
                page=page,
                keyword=keyword,
            )
    except TokopediaError as exc:
        _fail(str(exc))
    _print_items(items, json_output)


def detail(
    product_url: Annotated[str, typer.Argument(help="Tokopedia product URL")],
    json_output: Annotated[bool, typer.Option("--json", help="Print JSON")] = False,
) -> None:
    """Get listing description, price, and stock availability.

    Args:
        product_url: Tokopedia product URL.
        json_output: Whether to print JSON instead of text.

    Raises:
        typer.Exit: When Tokopedia request fails.
    """
    try:
        with TokopediaClient() as client:
            product = client.detail(product_url)
    except (TokopediaError, ValueError) as exc:
        _fail(str(exc))
    if json_output:
        _print_json(product)
        return
    console.print(f"[bold]{product.name or 'Unknown product'}[/bold]")
    console.print(f"Price: {product.price_text or product.price_number or '-'}")
    console.print(
        f"Stock: {_stock_label(product.stock_available, product.stock_count)}"
    )
    console.print(f"Shop: {product.shop.name or '-'}")
    console.print("\n[bold]Description[/bold]")
    console.print(product.description or "-")
    if product.variants:
        console.print("\n[bold]Variants[/bold]")
        _print_items(product.variants, json_output=False)


app.command("search")(search)
app.command("listing")(listing)
app.command("detail")(detail)


def _print_items(items: list[SearchItem], json_output: bool) -> None:
    if json_output:
        sys.stdout.write(
            json.dumps([_dump(item) for item in items], ensure_ascii=False, indent=2)
            + "\n"
        )
        return
    table = Table(show_lines=False)
    table.add_column("ID", overflow="fold")
    table.add_column("Name", overflow="fold")
    table.add_column("Variant", overflow="fold")
    table.add_column("Price")
    table.add_column("Stock")
    table.add_column("Shop", overflow="fold")
    table.add_column("URL", overflow="fold")
    for item in items:
        table.add_row(
            item.id,
            item.name,
            ", ".join(item.variant_options) or "-",
            item.price_text or str(item.price_number or "-"),
            _stock_label(item.stock_available, item.stock_count),
            item.shop.name or "-",
            str(item.url or "-"),
        )
    console.print(table)


def _print_json(model: BaseModel) -> None:
    sys.stdout.write(json.dumps(_dump(model), ensure_ascii=False, indent=2) + "\n")


def _dump(model: BaseModel) -> dict[str, object]:
    return model.model_dump(mode="json", exclude_none=True)


def _stock_label(available: bool | None, count: int | None) -> str:
    if count is not None:
        return f"available ({count})" if count > 0 else "sold out"
    if available is True:
        return "available"
    if available is False:
        return "sold out"
    return "unknown"


def _fail(message: str) -> None:
    console.print(f"[red]error:[/red] {message}")
    raise typer.Exit(1)
