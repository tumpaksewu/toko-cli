"""Search filter types and normalization."""

from __future__ import annotations

from dataclasses import dataclass


class FilterError(ValueError):
    """Raised when a search filter value is invalid."""


CONDITION_VALUES = {"new": 1, "used": 2}
STORE_LOCATION_IDS = {
    "denpasar": 266,
    "kota denpasar": 266,
}


@dataclass(frozen=True)
class SearchFilters:
    """Tokopedia search filters.

    Args:
        condition: Product condition: ``"new"`` or ``"used"``.
        store_location: Shop city/location label or Tokopedia city id.
        price_min: Minimum price in IDR.
        price_max: Maximum price in IDR.
        max_filter_pages: Fallback pages to scan for unknown store locations.
    """

    condition: str | None = None
    store_location: str | None = None
    price_min: int | None = None
    price_max: int | None = None
    max_filter_pages: int = 5

    def validate(self) -> None:
        """Validate filter values.

        Raises:
            FilterError: If a filter value is invalid.
        """
        _ = self.condition_code
        if self.price_min is not None and self.price_min < 0:
            raise FilterError("price-min must be greater than or equal to 0")
        if self.price_max is not None and self.price_max < 0:
            raise FilterError("price-max must be greater than or equal to 0")
        if (
            self.price_min is not None
            and self.price_max is not None
            and self.price_min > self.price_max
        ):
            raise FilterError("price-min must be less than or equal to price-max")

    @property
    def condition_code(self) -> int | None:
        """Return Tokopedia condition code.

        Returns:
            ``1`` for new, ``2`` for used, or ``None`` when unset.

        Raises:
            FilterError: If condition is not ``new`` or ``used``.
        """
        if self.condition is None:
            return None
        normalized = self.condition.lower().strip()
        if normalized not in CONDITION_VALUES:
            raise FilterError("condition must be one of: new, used")
        return CONDITION_VALUES[normalized]

    @property
    def store_location_id(self) -> int | None:
        """Return Tokopedia store-city filter id when known.

        Returns:
            Tokopedia ``fcity`` id, numeric user value, or ``None``.
        """
        if self.store_location is None:
            return None
        normalized = self.store_location.casefold().strip()
        if normalized == "":
            return None
        if normalized.isdecimal():
            return int(normalized)
        return STORE_LOCATION_IDS.get(normalized)


def city_matches(actual: str | None, expected: str | None) -> bool:
    """Check whether a shop city matches a requested store location.

    Args:
        actual: City label from Tokopedia.
        expected: User-provided location filter.

    Returns:
        ``True`` when no filter is set or when labels match case-insensitively.
    """
    if expected is None or expected.strip() == "":
        return True
    if actual is None:
        return False
    return expected.casefold().strip() in actual.casefold().strip()
