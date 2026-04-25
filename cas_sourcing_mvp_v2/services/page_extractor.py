from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse
import re
import requests
from bs4 import BeautifulSoup


PRICE_RE = re.compile(r"(?:USD|US\$|\$)\s?([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{2})?|[0-9]+(?:\.[0-9]{2})?)", re.I)
PACK_RE = re.compile(r"\b([0-9]+(?:\.[0-9]+)?)\s?(mg|g|kg|ml|mL|L|l)\b")
PURITY_RE = re.compile(r"(?:purity|assay|grade)?\s*(?:>|≥|>=)?\s?([0-9]{2,3}(?:\.[0-9]+)?\s?%)", re.I)
STOCK_RE = re.compile(r"\b(in stock|available|ships|lead time|out of stock|quote|request quote|ask for quotation)\b", re.I)


@dataclass(frozen=True)
class ExtractedProductData:
    supplier: str
    title: str
    cas_exact_match: bool
    purity: str | None
    pack_size: float | None
    pack_unit: str | None
    listed_price_usd: float | None
    stock_status: str
    product_url: str
    extraction_status: str
    confidence: int
    evidence: str


def supplier_name_from_url(url: str) -> str:
    host = urlparse(url).netloc.replace("www.", "")
    if not host:
        return "Unknown supplier"
    parts = host.split(".")
    return parts[0].replace("-", " ").title()


def _clean_text(html: str) -> tuple[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else "Untitled page"
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text(" ", strip=True)
    text = re.sub(r"\s+", " ", text)
    return title, text[:120_000]


def _first_price_near_cas_or_pack(text: str, cas_number: str) -> float | None:
    # Prefer prices within local windows around the CAS number or pack-size mentions.
    windows: list[str] = []
    for match in re.finditer(re.escape(cas_number), text, flags=re.I):
        start = max(0, match.start() - 500)
        end = min(len(text), match.end() + 1200)
        windows.append(text[start:end])
    for match in PACK_RE.finditer(text):
        start = max(0, match.start() - 200)
        end = min(len(text), match.end() + 500)
        windows.append(text[start:end])
    windows.append(text[:5000])

    for window in windows:
        price_match = PRICE_RE.search(window)
        if price_match:
            try:
                return float(price_match.group(1).replace(",", ""))
            except ValueError:
                continue
    return None


def _first_pack(text: str) -> tuple[float | None, str | None]:
    match = PACK_RE.search(text)
    if not match:
        return None, None
    try:
        return float(match.group(1)), match.group(2)
    except ValueError:
        return None, None


def _first_purity(text: str) -> str | None:
    match = PURITY_RE.search(text)
    return match.group(1).replace(" ", "") if match else None


def _stock_status(text: str) -> str:
    match = STOCK_RE.search(text)
    if match:
        return match.group(1).title()
    return "Not visible"


def extract_product_data_from_url(cas_number: str, url: str, timeout: int = 15) -> ExtractedProductData:
    supplier = supplier_name_from_url(url)
    headers = {
        "User-Agent": "Mozilla/5.0 CAS-Sourcing-MVP/2.0 (+human-reviewed procurement research)",
        "Accept-Language": "en-US,en;q=0.9",
    }

    try:
        response = requests.get(url, headers=headers, timeout=timeout)
        response.raise_for_status()
        title, text = _clean_text(response.text)
    except Exception as exc:
        return ExtractedProductData(
            supplier=supplier,
            title="Could not extract page",
            cas_exact_match=False,
            purity=None,
            pack_size=None,
            pack_unit=None,
            listed_price_usd=None,
            stock_status="Extraction failed",
            product_url=url,
            extraction_status=f"failed: {type(exc).__name__}",
            confidence=10,
            evidence="Page could not be fetched or parsed. Use source link for manual review.",
        )

    cas_exact = cas_number in text
    pack_size, pack_unit = _first_pack(text)
    price = _first_price_near_cas_or_pack(text, cas_number)
    purity = _first_purity(text)
    stock = _stock_status(text)

    confidence = 20
    evidence_bits = []
    if cas_exact:
        confidence += 35
        evidence_bits.append("CAS found on page")
    if price is not None:
        confidence += 20
        evidence_bits.append("visible price pattern found")
    if pack_size is not None:
        confidence += 15
        evidence_bits.append("pack-size pattern found")
    if purity is not None:
        confidence += 10
        evidence_bits.append("purity/assay pattern found")

    evidence = ", ".join(evidence_bits) if evidence_bits else "No strong structured evidence found. Manual review recommended."

    return ExtractedProductData(
        supplier=supplier,
        title=title,
        cas_exact_match=cas_exact,
        purity=purity,
        pack_size=pack_size,
        pack_unit=pack_unit,
        listed_price_usd=price,
        stock_status=stock,
        product_url=url,
        extraction_status="success",
        confidence=min(confidence, 100),
        evidence=evidence,
    )
