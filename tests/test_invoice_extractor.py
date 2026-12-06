import os
import pytest

from app.services import invoice_extractor


def test_extract_invoice_with_mocked_response(monkeypatch):
    sample_json = """
    {
      "vendor_name": "Northstar Office Supply",
      "invoice_number": "INV-1042",
      "total_amount": 245.50,
      "currency": "CAD",
      "line_items": [
        {"description": "Printer paper (5 reams)", "amount": 65.50},
        {"description": "Toner cartridge", "amount": 180.00}
      ]
    }
    """

    class FakeResponse:
        def __init__(self, text: str):
            self.text = text

    class FakeModels:
        def generate_content(self, **kwargs):
            return FakeResponse(sample_json)

    class FakeClient:
        def __init__(self, *args, **kwargs):
            self.models = FakeModels()

    monkeypatch.setattr(invoice_extractor.genai, "Client", FakeClient)

    result = invoice_extractor.extract_invoice_from_text("Sample invoice text")

    assert result.vendor_name == "Northstar Office Supply"
    assert result.invoice_number == "INV-1042"
    assert result.total_amount == 245.50
    assert result.currency == "CAD"
    assert len(result.line_items) == 2


@pytest.mark.skipif(
    not os.getenv("GEMINI_API_KEY"),
    reason="GEMINI_API_KEY not set; skipping live API smoke test",
)
def test_extract_invoice_live_smoke():
    sample_text = (
        "Vendor: Maple Leaf Print Co.\n"
        "Invoice #: ML-889\n"
        "Item: Business cards - $120.00 CAD\n"
        "Total Due: $120.00 CAD"
    )

    result = invoice_extractor.extract_invoice_from_text(sample_text)

    assert result.vendor_name
    assert result.total_amount >= 0



def test_tax_amount_is_none_when_omitted(monkeypatch):
    sample_json = """
    {
      "vendor_name": "Cedar Creek Hardware",
      "invoice_number": "INV-209",
      "total_amount": 85.00,
      "currency": "CAD",
      "line_items": [
        {"description": "Wood screws (box)", "amount": 85.00}
      ]
    }
    """

    class FakeResponse:
        def __init__(self, text: str | None):
            self.text = text

    class FakeModels:
        def generate_content(self, **kwargs):
            return FakeResponse(sample_json)

    class FakeClient:
        def __init__(self, *args, **kwargs):
            self.models = FakeModels()

    monkeypatch.setattr(invoice_extractor.genai, "Client", FakeClient)

    result = invoice_extractor.extract_invoice_from_text("Invoice without tax line")

    assert result.vendor_name == "Cedar Creek Hardware"
    assert result.tax_amount is None
    assert result.total_amount == 85.00

from pathlib import Path


@pytest.mark.skipif(
    not os.getenv("GEMINI_API_KEY"),
    reason="GEMINI_API_KEY not set; skipping live sample file test",
)
def test_extract_real_sample_invoice_file():
    sample_path = Path("sample_documents/sample_invoice_01.txt")

    result = invoice_extractor.extract_invoice_from_file(sample_path)

    assert result.vendor_name
    assert result.invoice_number == "GL-2026-0418"
    assert result.currency == "CAD"
    assert result.tax_amount == 32.50
    assert result.total_amount == 282.50
    assert len(result.line_items) == 2