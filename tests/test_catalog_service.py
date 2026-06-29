from app.services.catalog_service import OpeningCatalogService


def _italian(catalog: OpeningCatalogService):
    return next(e for e in catalog.list("Italian Game", 500) if len(e.moves) >= 2)


def test_load_populates_entries(catalog: OpeningCatalogService) -> None:
    assert len(catalog.list(limit=500)) > 0


def test_search_filters_by_name(catalog: OpeningCatalogService) -> None:
    results = catalog.list("Sicilian", 500)
    assert results
    assert all("sicilian" in e.name.lower() for e in results)


def test_get_by_id(catalog: OpeningCatalogService) -> None:
    entry = _italian(catalog)
    assert catalog.get(entry.id) is entry


def test_name_for_line_matches(catalog: OpeningCatalogService) -> None:
    entry = _italian(catalog)
    name = catalog.name_for_line([m.uci for m in entry.moves])
    assert name is not None


def test_name_for_empty_line_is_none(catalog: OpeningCatalogService) -> None:
    assert catalog.name_for_line([]) is None
