"""Generate clean Markdown and PDF sample documents for NovaTech Gadgets.

Creates three authority-tiered documents in data/docs/:
1. company_policy.md / company_policy.pdf (Highest authority: Policy)
2. product_manual.md / product_manual.pdf (Medium authority: Manual)
3. customer_faq.md / customer_faq.pdf     (Lowest authority: FAQ, with deliberate conflicts)
"""

from pathlib import Path
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer


DOCS_DIR = Path(__file__).resolve().parent.parent / "data" / "docs"

DOCUMENTS = [
    {
        "stem": "company_policy",
        "title": "NovaTech Gadgets — Official Company Policy",
        "authority": "POLICY (Highest Authority)",
        "pages": [
            {
                "page": 1,
                "sections": [
                    (
                        "Section 1.1: Return and Refund Eligibility",
                        (
                            "NovaTech Gadgets provides a strict 14-day refund window starting from "
                            "the confirmed delivery date. To qualify for a refund, customers must "
                            "provide the original purchase receipt (or verified order invoice) and "
                            "return the hardware in its original packaging. Return requests made "
                            "after 14 days from delivery or without an original purchase receipt "
                            "are not eligible for a cash or card refund."
                        ),
                    ),
                    (
                        "Section 1.2: Non-Refundable Opened Accessories",
                        (
                            "Opened accessories — including NovaBuds Pro silicone ear tips, USB-C "
                            "charging cables, magnetic NovaWatch X charging pucks, replacement watch "
                            "straps, and screen protectors — are strictly non-refundable once the "
                            "hygiene or retail seal has been opened, unless the accessory is verified "
                            "dead-on-arrival within 48 hours of delivery."
                        ),
                    ),
                ],
            },
            {
                "page": 2,
                "sections": [
                    (
                        "Section 2.1: Hardware Warranty Coverage",
                        (
                            "All NovaBuds Pro earbuds and NovaWatch X smartwatches include a 1-year "
                            "limited hardware warranty covering verified manufacturing defects in "
                            "materials or workmanship. Liquid damage, water submersion, moisture "
                            "corrosion, and physical drops or cracked screens are explicitly excluded "
                            "from warranty coverage."
                        ),
                    ),
                    (
                        "Section 2.2: Billing Disputes and Duplicate Charges",
                        (
                            "Customers may file billing disputes, duplicate-charge claims, or "
                            "pricing discrepancies within 30 days of the invoice date by providing "
                            "their order ID and transaction reference. Verified billing adjustments "
                            "are credited back to the original payment method within 5 to 7 business days."
                        ),
                    ),
                ],
            },
        ],
    },
    {
        "stem": "product_manual",
        "title": "NovaTech Gadgets — Official Product Manual",
        "authority": "MANUAL (Medium Authority)",
        "pages": [
            {
                "page": 1,
                "sections": [
                    (
                        "Section 1.1: NovaBuds Pro Setup and Bluetooth Pairing",
                        (
                            "To pair NovaBuds Pro for the first time, open the charging case lid "
                            "within 15 cm of your smartphone and press and hold the rear multi-function "
                            "pairing button for 3 seconds until the status LED flashes white. Open "
                            "Bluetooth settings on your device and select 'NovaBuds Pro' to connect."
                        ),
                    ),
                    (
                        "Section 1.2: NovaBuds Pro Battery Life and Factory Reset",
                        (
                            "NovaBuds Pro deliver up to 8 hours of continuous audio playback on a "
                            "single charge and up to 32 hours total when paired with the charging case. "
                            "To perform a factory reset: place both earbuds inside the charging case, "
                            "leave the lid open, and press and hold the case reset button for 10 seconds "
                            "until the amber status LED blinks 3 times."
                        ),
                    ),
                ],
            },
            {
                "page": 2,
                "sections": [
                    (
                        "Section 2.1: NovaWatch X Setup, Charging, and Reset",
                        (
                            "Charge NovaWatch X by snapping the magnetic USB-C charging puck onto the "
                            "rear optical sensor array. A full 0% to 100% charge takes 75 minutes and "
                            "provides up to 7 days of typical battery life. To reset NovaWatch X, navigate "
                            "on the watch screen to Settings > System > Factory Reset and confirm."
                        ),
                    ),
                    (
                        "Section 2.2: Water Resistance Rating and Safety Warning",
                        (
                            "Both NovaBuds Pro and NovaWatch X are rated IPX4 splash-resistant, "
                            "meaning they resist light rain and workout sweat only. WARNING: Neither "
                            "NovaWatch X nor NovaBuds Pro is waterproof or swim-proof. Do NOT wear "
                            "either device while swimming, showering, bathing, or submerging underwater. "
                            "Submersion causes liquid damage and voids the 1-year hardware warranty."
                        ),
                    ),
                ],
            },
        ],
    },
    {
        "stem": "customer_faq",
        "title": "NovaTech Gadgets — Customer Help FAQ",
        "authority": "FAQ (Lowest Authority)",
        "pages": [
            {
                "page": 1,
                "sections": [
                    (
                        "Section 1: Order Dispatch and Standard Shipping",
                        (
                            "Q: How long does standard shipping take? "
                            "A: In-stock orders ship within 24 hours on business days. Standard "
                            "delivery takes 3 to 5 business days, and your tracking link is emailed "
                            "automatically as soon as the carrier scans your parcel."
                        ),
                    ),
                    (
                        "Section 2: Hassle-Free Returns and Refunds FAQ",
                        (
                            "Q: What is the refund window for NovaTech Gadgets? "
                            "A: Enjoy a 30-day hassle-free refund on all NovaTech Gadgets! You can "
                            "return items even without a receipt, and opened accessories are eligible "
                            "for a full refund within 30 days."
                        ),
                    ),
                ],
            },
            {
                "page": 2,
                "sections": [
                    (
                        "Section 3: Swimming and Water Activities FAQ",
                        (
                            "Q: Is NovaWatch X safe for swimming? "
                            "A: Yes! Wear your NovaWatch X anywhere — it is safe for swimming, "
                            "pool laps, and hot showers without worry."
                        ),
                    ),
                    (
                        "Section 4: Firmware Updates and Companion App",
                        (
                            "Q: How do I update device firmware? "
                            "A: Install the NovaTech Companion app on iOS or Android, pair your "
                            "NovaBuds Pro or NovaWatch X, and open Device Settings > Firmware Update."
                        ),
                    ),
                ],
            },
        ],
    },
]


def write_markdown(doc: dict, output_path: Path) -> None:
    """Write a structured Markdown copy of the company document."""
    lines = [
        f"# {doc['title']}",
        f"**Document Authority:** {doc['authority']}",
        "",
    ]
    for page_obj in doc["pages"]:
        lines.append(f"---")
        lines.append(f"## Page {page_obj['page']}")
        lines.append("")
        for sec_title, body in page_obj["sections"]:
            lines.append(f"### {sec_title}")
            lines.append(body)
            lines.append("")
    output_path.write_text("\n".join(lines), encoding="utf-8")


def write_pdf(doc: dict, output_path: Path) -> None:
    """Render a multi-page PDF with explicit Page and Section headers."""
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontSize=15,
        spaceAfter=6,
    )
    meta_style = ParagraphStyle(
        "DocMeta",
        parent=styles["Normal"],
        fontSize=9,
        spaceAfter=12,
    )
    page_header_style = ParagraphStyle(
        "PageHeader",
        parent=styles["Heading2"],
        fontSize=11,
        spaceAfter=8,
    )
    section_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading3"],
        fontSize=11,
        spaceBefore=6,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "BodyTextCustom",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        spaceAfter=10,
    )

    story = []
    for idx, page_obj in enumerate(doc["pages"]):
        if idx > 0:
            story.append(PageBreak())
        story.append(Paragraph(doc["title"], title_style))
        story.append(
            Paragraph(
                f"Authority Level: {doc['authority']} | Page {page_obj['page']}",
                meta_style,
            )
        )
        story.append(Paragraph(f"Page {page_obj['page']}", page_header_style))
        story.append(Spacer(1, 0.08 * inch))
        for sec_title, body in page_obj["sections"]:
            story.append(Paragraph(sec_title, section_style))
            story.append(Paragraph(body, body_style))

    pdf_doc = SimpleDocTemplate(
        str(output_path),
        pagesize=LETTER,
        leftMargin=0.8 * inch,
        rightMargin=0.8 * inch,
        topMargin=0.8 * inch,
        bottomMargin=0.8 * inch,
        title=doc["title"],
    )
    pdf_doc.build(story)


def main() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    for doc in DOCUMENTS:
        md_path = DOCS_DIR / f"{doc['stem']}.md"
        pdf_path = DOCS_DIR / f"{doc['stem']}.pdf"
        write_markdown(doc, md_path)
        write_pdf(doc, pdf_path)
        print(f"[DOCS] Generated {md_path.name} and {pdf_path.name}")


if __name__ == "__main__":
    main()
