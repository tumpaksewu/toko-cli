"""Unit tests for Tokopedia HTML detail parser."""

from toko_cli.html_detail import HtmlDetailParser


def test_html_detail_parser_reads_meta_fields() -> None:
    """Arrange SSR meta HTML, act parse, assert detail fields."""
    html = """
    <html><head>
      <title>Jual Cup - Shop Name | Tokopedia</title>
      <meta property="og:title" content="Cup di Shop Name | Tokopedia" />
      <meta name="description" content="Nice cup" />
      <meta property="product:price:amount" content="110000" />
      <meta name="twitter:data1" content="Rp110.000" />
      <meta name="branch:deeplink:$android_deeplink_path" content="product/162" />
    </head><body>Tambah ke Keranjang</body></html>
    """

    detail = HtmlDetailParser().parse("https://www.tokopedia.com/shop/cup", html)

    assert detail.id == "162"
    assert detail.name == "Cup"
    assert detail.shop.name == "Shop Name"
    assert detail.description == "Nice cup"
    assert detail.price_number == 110000
    assert detail.stock_available is True
