"""Generation du PDF d'attestation. Aucune dependance a Flask ni a SQLAlchemy."""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode import qr
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

INSURER_NAME = "NSIAGO'ASSUR"
PLATFORM_NAME = "Action'Elles"

INK = HexColor("#1A1A1A")
ACCENT = HexColor("#0B5B4B")
MUTED = HexColor("#6B6B6B")
RULE = HexColor("#D9D9D9")

PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN = 18 * mm


@dataclass
class AttestationData:
    attestation_number: str
    subscription_reference: str
    product_name: str

    insured_full_name: str
    insured_phone: str
    insured_identity_number: str
    insured_address: str | None

    registration_number: str
    category_code: str
    fiscal_power: int
    first_registration_date: date

    coverage_start_date: date
    coverage_end_date: date

    price: Decimal
    guarantees: list[str] = field(default_factory=list)

    verification_url: str = ""
    issued_on: date | None = None


def _fmt_date(value: date | None) -> str:
    return value.strftime("%d/%m/%Y") if value else "-"


def _fmt_amount(value: Decimal) -> str:
    entier = int(Decimal(value).quantize(Decimal("1")))
    return f"{entier:,}".replace(",", " ") + " FCFA"


def _header(c: canvas.Canvas) -> float:
    y = PAGE_HEIGHT - MARGIN

    c.setFillColor(ACCENT)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(MARGIN, y - 6 * mm, INSURER_NAME)

    c.setFillColor(MUTED)
    c.setFont("Helvetica", 9)
    c.drawString(MARGIN, y - 11 * mm, f"Plateforme {PLATFORM_NAME}")

    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 13)
    c.drawRightString(PAGE_WIDTH - MARGIN, y - 6 * mm, "ATTESTATION D'ASSURANCE")
    c.setFont("Helvetica", 9)
    c.setFillColor(MUTED)
    c.drawRightString(
        PAGE_WIDTH - MARGIN, y - 11 * mm, "Responsabilité civile automobile"
    )

    y -= 16 * mm
    c.setStrokeColor(ACCENT)
    c.setLineWidth(1.2)
    c.line(MARGIN, y, PAGE_WIDTH - MARGIN, y)

    return y - 10 * mm


def _section(c: canvas.Canvas, y: float, title: str) -> float:
    y -= 4 * mm
    c.setFillColor(ACCENT)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(MARGIN, y, title.upper())
    y -= 2.5 * mm
    c.setStrokeColor(RULE)
    c.setLineWidth(0.6)
    c.line(MARGIN, y, PAGE_WIDTH - MARGIN, y)
    return y - 6 * mm


def _row(c: canvas.Canvas, y: float, label: str, value: str, x: float = MARGIN) -> float:
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 8.5)
    c.drawString(x, y, label)
    c.setFillColor(INK)
    c.setFont("Helvetica", 10.5)
    c.drawString(x, y - 4.6 * mm, value or "-")
    return y - 11 * mm


def _two_col(c, y, left, right):
    half = (PAGE_WIDTH - 2 * MARGIN) / 2
    _row(c, y, left[0], left[1])
    return _row(c, y, right[0], right[1], x=MARGIN + half)


def _coverage_box(c: canvas.Canvas, y: float, data: AttestationData) -> float:
    height = 22 * mm
    top = y
    c.setFillColor(HexColor("#F4F1EC"))
    c.setStrokeColor(RULE)
    c.rect(MARGIN, top - height, PAGE_WIDTH - 2 * MARGIN, height, stroke=1, fill=1)

    c.setFillColor(MUTED)
    c.setFont("Helvetica", 8.5)
    c.drawString(MARGIN + 5 * mm, top - 7 * mm, "PÉRIODE DE VALIDITÉ")
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(
        MARGIN + 5 * mm,
        top - 15 * mm,
        f"du {_fmt_date(data.coverage_start_date)} au {_fmt_date(data.coverage_end_date)}",
    )

    c.setFillColor(MUTED)
    c.setFont("Helvetica", 8.5)
    c.drawRightString(PAGE_WIDTH - MARGIN - 5 * mm, top - 7 * mm, "PRIME ANNUELLE")
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 13)
    c.drawRightString(
        PAGE_WIDTH - MARGIN - 5 * mm, top - 15 * mm, _fmt_amount(data.price)
    )

    return top - height - 10 * mm


def _qr_block(c: canvas.Canvas, data: AttestationData) -> None:
    size = 26 * mm
    x = PAGE_WIDTH - MARGIN - size
    y = MARGIN + 12 * mm

    widget = qr.QrCodeWidget(data.verification_url or data.attestation_number)
    bounds = widget.getBounds()
    width = bounds[2] - bounds[0]
    height = bounds[3] - bounds[1]

    drawing = Drawing(size, size, transform=[size / width, 0, 0, size / height, 0, 0])
    drawing.add(widget)
    renderPDF.draw(drawing, c, x, y)

    c.setFillColor(MUTED)
    c.setFont("Helvetica", 7)
    c.drawRightString(PAGE_WIDTH - MARGIN, y - 4 * mm, "Vérifier l'authenticité")


def _footer(c: canvas.Canvas, data: AttestationData) -> None:
    y = MARGIN + 12 * mm

    c.setFillColor(MUTED)
    c.setFont("Helvetica", 7.5)
    lines = [
        f"Document émis le {_fmt_date(data.issued_on or date.today())} par {INSURER_NAME}",
        "via la plateforme " + PLATFORM_NAME + ".",
        "L'authenticité de cette attestation peut être vérifiée en scannant",
        "le code ci-contre ou à l'adresse indiquée ci-dessous.",
    ]
    for index, line in enumerate(lines):
        c.drawString(MARGIN, y + 14 * mm - index * 3.6 * mm, line)

    if data.verification_url:
        c.setFont("Helvetica-Oblique", 7)
        c.drawString(MARGIN, y - 1 * mm, data.verification_url)

    c.setStrokeColor(RULE)
    c.setLineWidth(0.6)
    c.line(MARGIN, MARGIN + 6 * mm, PAGE_WIDTH - MARGIN, MARGIN + 6 * mm)
    c.setFont("Helvetica", 7)
    c.drawString(MARGIN, MARGIN + 2 * mm, f"N° {data.attestation_number}")
    c.drawRightString(
        PAGE_WIDTH - MARGIN, MARGIN + 2 * mm, f"Contrat {data.subscription_reference}"
    )


def render_attestation_pdf(data: AttestationData, output_path) -> str:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    c = canvas.Canvas(str(path), pagesize=A4)
    c.setTitle(f"Attestation {data.attestation_number}")
    c.setAuthor(INSURER_NAME)

    y = _header(c)

    y = _section(c, y, "Référence du document")
    y = _two_col(
        c,
        y,
        ("Numéro d'attestation", data.attestation_number),
        ("Référence du contrat", data.subscription_reference),
    )
    y = _two_col(
        c,
        y,
        ("Formule souscrite", data.product_name),
        ("Date d'émission", _fmt_date(data.issued_on or date.today())),
    )

    y = _section(c, y, "Souscripteur")
    y = _two_col(
        c,
        y,
        ("Nom et prénoms", data.insured_full_name),
        ("Téléphone", data.insured_phone),
    )
    y = _two_col(
        c,
        y,
        ("Pièce d'identité", data.insured_identity_number),
        ("Adresse", data.insured_address or "-"),
    )

    y = _section(c, y, "Véhicule assuré")
    y = _two_col(
        c,
        y,
        ("Immatriculation", data.registration_number),
        ("Catégorie", data.category_code),
    )
    y = _two_col(
        c,
        y,
        ("Puissance fiscale", f"{data.fiscal_power} CV"),
        ("1re mise en circulation", _fmt_date(data.first_registration_date)),
    )

    y = _section(c, y, "Garanties couvertes")
    c.setFillColor(INK)
    c.setFont("Helvetica", 10)
    if data.guarantees:
        for name in data.guarantees:
            c.drawString(MARGIN + 2 * mm, y, f"-  {name}")
            y -= 5.5 * mm
    else:
        c.drawString(MARGIN + 2 * mm, y, "-")
        y -= 5.5 * mm
    y -= 5 * mm

    y = _coverage_box(c, y, data)

    _qr_block(c, data)
    _footer(c, data)

    c.showPage()
    c.save()

    return str(path)