"""Unit tests for search filters."""

import pytest

from toko_cli.filters import FilterError, SearchFilters, city_matches


def test_condition_code_maps_new_and_used() -> None:
    """Arrange condition filters, act normalize, assert Tokopedia codes."""
    assert SearchFilters(condition="new").condition_code == 1
    assert SearchFilters(condition="used").condition_code == 2


def test_condition_code_rejects_unknown_value() -> None:
    """Arrange invalid condition, act normalize, assert failure."""
    with pytest.raises(FilterError):
        _ = SearchFilters(condition="refurbished").condition_code


def test_store_location_id_resolves_denpasar_and_numeric_values() -> None:
    """Arrange location filters, act normalize, assert fcity ids."""
    assert SearchFilters(store_location="Denpasar").store_location_id == 266
    assert SearchFilters(store_location="266").store_location_id == 266
    assert SearchFilters(store_location="Jakarta").store_location_id is None


def test_validate_rejects_invalid_price_bounds() -> None:
    """Arrange inverted price bounds, act validate, assert failure."""
    with pytest.raises(FilterError):
        SearchFilters(price_min=200, price_max=100).validate()


def test_city_matches_substring_case_insensitive() -> None:
    """Arrange city labels, act compare, assert case-insensitive matching."""
    assert city_matches("Kota Denpasar", "denpasar") is True
    assert city_matches("Jakarta Barat", "Denpasar") is False
