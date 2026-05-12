# toko-cli

A small CLI for querying Tokopedia public web data without browser cookies or login.

Features:
- Search products with price, condition, and seller-city filters
- Inspect product/detail pages, including variants when available
- Print human-readable tables or JSON for agents/scripts

## Try without installing

Use `uvx` with the public HTTPS GitHub URL:

```bash
uvx --from git+https://github.com/tumpaksewu/toko-cli.git toko --help
uvx --from git+https://github.com/tumpaksewu/toko-cli.git toko search "iphone 17" --limit 10
```

## Install globally

Install as a uv tool:

```bash
uv tool install git+https://github.com/tumpaksewu/toko-cli.git
```

Then run:

```bash
toko --help
```

SSH also works if you have GitHub SSH keys configured:

```bash
uv tool install git+ssh://git@github.com/tumpaksewu/toko-cli.git
```

## Local development

```bash
git clone https://github.com/tumpaksewu/toko-cli.git
cd toko-cli
uv sync
uv run toko --help
```

## Usage

```bash
toko search "iphone 17" --limit 10
toko search "iphone 17" --store-location Denpasar --price-min 100000 --price-max 300000
toko search "iphone 17" --condition used --json
toko detail "https://www.tokopedia.com/shop/product-slug" --json
```

Useful flags:
- `--json`: machine-readable output
- `--condition new|used`: product condition
- `--store-location Denpasar`: seller city filter; known cities use Tokopedia's server-side `fcity` filter
- `--store-location 266`: direct Tokopedia `fcity` id
- `--price-min`, `--price-max`: IDR price bounds

## Notes

- Uses public Tokopedia web endpoints only.
- Does not use browser cookies, local Chrome profile, or login state.
- Results can vary by IP, Tokopedia experiments, and public endpoint changes.
- Be conservative with volume; automated traffic may be throttled or blocked.

## Development

```bash
uv run ruff check .
uv run mypy src tests scripts/collect_electronics_prices.py
uv run pytest
```
