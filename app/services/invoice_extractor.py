from google import genai
from google.genai import types
from pydantic import BaseModel, Field, field_validator
from pathlib import Path


class LineItem(BaseModel):
    description: str = Field(description="Item or service name")
    amount: float = Field(description="Line total as a number")


class InvoiceData(BaseModel):
    vendor_name: str = Field(description="Seller or company name")
    invoice_number: str | None = Field(default=None, description="Invoice ID if shown")
    total_amount: float = Field(description="Final total amount due")
    invoice_date: str | None = Field(default=None, description="Invoice date if shown")
    subtotal_amount: float | None = Field(default=None, description="Amount before tax")
    tax_amount: float | None = Field(default=None, description="Tax amount if shown")
    currency: str = Field(description="Three-letter code like USD or CAD")
    line_items: list[LineItem] = Field(default_factory=list)

    @field_validator("total_amount")
    @classmethod
    def total_must_be_non_negative(cls, value: float) -> float:
        if value < 0:
            raise ValueError("total_amount cannot be negative")
        return value

def extract_invoice_from_text(invoice_text: str) -> InvoiceData:
    client = genai.Client()
    response = client.models.generate_content(
        model="gemini-4-hydrogen",
        contents=f"Extract the invoice details from this text:\n\n{invoice_text}",
        config=types.GenerateContentConfig(
            system_instruction="Extract invoice fields accurately. Use null when a field is missing.",
            response_mime_type="application/json",
            response_schema=InvoiceData,
        ),
    )
    return InvoiceData.model_validate_json(response.text)

def extract_invoice_from_file(file_path: str | Path) -> InvoiceData:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Invoice file not found: {path}")

    invoice_text = path.read_text(encoding="utf-8")
    return extract_invoice_from_text(invoice_text)


def extract_invoices_from_directory(
    directory: str | Path = "sample_documents",
    pattern: str = "*.txt",
) -> dict[str, InvoiceData]:
    folder = Path(directory)
    if not folder.exists():
        raise FileNotFoundError(f"Directory not found: {folder}")

    results: dict[str, InvoiceData] = {}
    for file_path in sorted(folder.glob(pattern)):
        if not file_path.is_file():
            continue
        invoice_text = file_path.read_text(encoding="utf-8").strip()
        if not invoice_text:
            continue
        results[file_path.name] = extract_invoice_from_text(invoice_text)

    return results