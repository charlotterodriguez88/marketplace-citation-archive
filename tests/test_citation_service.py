from src.citation_service import dedupe_citations


def test_repeated_source_is_one_citation():
    items = [
        {"title": "Seller assets", "url": "https://example.com/assets/", "snippet": "first"},
        {"title": "Same source", "url": "https://example.com/assets", "snippet": "duplicate"},
        {"title": "Buyer updates", "url": "https://example.com/updates", "snippet": "second"},
    ]
    citations = dedupe_citations(items)
    assert [citation.url for citation in citations] == ["https://example.com/assets", "https://example.com/updates"]
