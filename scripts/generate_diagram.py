"""Generate docs/architecture_diagram.png cleanly using Pillow."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT_PATH = Path(__file__).resolve().parent.parent / "docs" / "architecture_diagram.png"


def load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    """Load a crisp TrueType font on Windows/Linux with safe fallback."""
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def draw_box(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int, int, int],
    title: str,
    lines: list[str],
    fill: str,
    outline: str,
    header_fill: str,
    title_font: ImageFont.ImageFont,
    body_font: ImageFont.ImageFont,
) -> None:
    """Draw a rounded card with colored header bar and body lines."""
    x1, y1, x2, y2 = xy
    draw.rounded_rectangle([x1, y1, x2, y2], radius=14, fill=fill, outline=outline, width=3)
    draw.rounded_rectangle([x1, y1, x2, y1 + 42], radius=14, fill=header_fill, outline=outline, width=3)
    draw.rectangle([x1, y1 + 26, x2, y1 + 42], fill=header_fill)
    draw.line([(x1, y1 + 42), (x2, y1 + 42)], fill=outline, width=2)
    draw.text((x1 + 14, y1 + 10), title, fill="#FFFFFF", font=title_font)

    y_cursor = y1 + 54
    for line in lines:
        draw.text((x1 + 14, y_cursor), line, fill="#1E293B", font=body_font)
        y_cursor += 23


def draw_arrow(
    draw: ImageDraw.ImageDraw,
    start: tuple[int, int],
    end: tuple[int, int],
    label: str = "",
    color: str = "#334155",
    font: ImageFont.ImageFont | None = None,
    label_offset: tuple[int, int] = (0, -20),
) -> None:
    """Draw a line with arrowhead and optional midpoint label."""
    draw.line([start, end], fill=color, width=3)
    ex, ey = end
    sx, sy = start
    dx, dy = ex - sx, ey - sy
    length = max((dx * dx + dy * dy) ** 0.5, 1.0)
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    tip = (ex, ey)
    left = (ex - 13 * ux + 6 * px, ey - 13 * uy + 6 * py)
    right = (ex - 13 * ux - 6 * px, ey - 13 * uy - 6 * py)
    draw.polygon([tip, left, right], fill=color)
    if label and font:
        mx = (sx + ex) // 2 + label_offset[0]
        my = (sy + ey) // 2 + label_offset[1]
        bbox = draw.textbbox((mx, my), label, font=font)
        draw.rounded_rectangle(
            [bbox[0] - 5, bbox[1] - 2, bbox[2] + 5, bbox[3] + 2],
            radius=5,
            fill="#F8FAFC",
            outline="#CBD5E1",
            width=1,
        )
        draw.text((mx, my), label, fill=color, font=font)


def generate() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (1600, 940), "#F8FAFC")
    draw = ImageDraw.Draw(img)

    h1_font = load_font(28, bold=True)
    sub_font = load_font(16, bold=False)
    card_title = load_font(16, bold=True)
    card_body = load_font(14, bold=False)
    badge_font = load_font(13, bold=True)

    # Banner
    draw.text(
        (45, 24),
        "NovaTech Gadgets — Agentic Customer Support & Escalation Architecture",
        fill="#0F172A",
        font=h1_font,
    )
    draw.text(
        (45, 62),
        "Docker Bridge Network (support-net) | Authority Rule: Policy > Manual > FAQ | Groq: llama-3.3-70b-versatile",
        fill="#475569",
        font=sub_font,
    )

    # Outer Docker network frame
    draw.rounded_rectangle(
        [35, 105, 1565, 905],
        radius=18,
        fill="#F1F5F9",
        outline="#94A3B8",
        width=2,
    )
    draw.text((55, 118), "Docker Compose Network: support-net", fill="#334155", font=card_title)

    # 1. Streamlit UI
    draw_box(
        draw,
        (60, 165, 360, 325),
        "streamlit-ui (:8501)",
        [
            "Viva Demo GUI",
            "- 4 one-click test presets",
            "- Direct API or n8n trigger",
            "- Live ticket_outcomes viewer",
        ],
        fill="#FFFFFF",
        outline="#0284C7",
        header_fill="#0284C7",
        title_font=card_title,
        body_font=card_body,
    )

    # 2. n8n Container
    draw_box(
        draw,
        (60, 415, 430, 865),
        "n8n Automation (:5678)",
        [
            "Human-in-the-Loop Email Workflow",
            "1. POST /webhook/support-ticket",
            "2. Call langgraph-app:8000",
            "3. Email Supervisor via Gmail SMTP",
            "   (Draft + Citations + Conflicts)",
            "4. Wait Node ($execution.resumeUrl)",
            "   - Click Approve ->",
            "     Send real reply to customer",
            "     POST /log-outcome (APPROVED)",
            "   - Click Reject ->",
            "     No customer email sent",
            "     POST /log-outcome (REJECTED)",
            "Volume: n8n_data:/home/node/.n8n",
        ],
        fill="#FFFFFF",
        outline="#EA580C",
        header_fill="#EA580C",
        title_font=card_title,
        body_font=card_body,
    )

    # 3. LangGraph + CrewAI Backend Container
    draw.rounded_rectangle(
        [490, 165, 1005, 745],
        radius=16,
        fill="#EFF6FF",
        outline="#2563EB",
        width=3,
    )
    draw.rounded_rectangle([490, 165, 1005, 210], radius=16, fill="#1D4ED8", outline="#2563EB", width=3)
    draw.rectangle([490, 195, 1005, 210], fill="#1D4ED8")
    draw.text((508, 177), "langgraph-app (:8000) — FastAPI + LangGraph + CrewAI", fill="#FFFFFF", font=card_title)

    draw_box(
        draw,
        (520, 235, 975, 360),
        "Node 1: Query Classifier (CrewAI + Groq)",
        [
            "Labels ticket strictly: product | billing | exception",
            "Updates shared SupportState['label']",
        ],
        fill="#FFFFFF",
        outline="#3B82F6",
        header_fill="#3B82F6",
        title_font=card_title,
        body_font=card_body,
    )

    draw_box(
        draw,
        (520, 405, 975, 530),
        "Node 2: A2A Client (a2a-sdk)",
        [
            "Discovers /.well-known/agent-card.json & agent.json",
            "Calls a2a-specialist:8001 via JSON-RPC SendMessage",
        ],
        fill="#FFFFFF",
        outline="#0D9488",
        header_fill="#0D9488",
        title_font=card_title,
        body_font=card_body,
    )

    draw_box(
        draw,
        (520, 575, 975, 720),
        "Node 3: Policy Reviewer (CrewAI + Groq)",
        [
            "Enforces Policy > Manual > FAQ hierarchy",
            "Rewrites 30-day / swim-safe FAQ violations -> changes_made",
            "Escalates missing evidence (status = 'exception')",
        ],
        fill="#FFFFFF",
        outline="#7C3AED",
        header_fill="#7C3AED",
        title_font=card_title,
        body_font=card_body,
    )

    # Shared Host Storage Box
    draw_box(
        draw,
        (490, 775, 1545, 880),
        "Host-Persisted Volumes (./data, ./chroma_db, ./logs, ./evidence)",
        [
            "- logs/ticket_outcomes.csv (APPROVED / REJECTED audit trail)    - evidence/demo_results.json & demo_summary.md",
            "- chroma_db/ (Cosine vector store with Page & Section metadata)  - data/docs/ (Policy, Manual, FAQ PDFs & MDs)",
        ],
        fill="#FFFFFF",
        outline="#475569",
        header_fill="#475569",
        title_font=card_title,
        body_font=card_body,
    )

    # 4. A2A Specialist Container
    draw_box(
        draw,
        (1165, 235, 1545, 555),
        "a2a-specialist (:8001)",
        [
            "Standalone a2a-sdk Server",
            "- GET /.well-known/agent.json",
            "- POST / (A2A JSON-RPC)",
            "- Auto-runs ingest_docs.py if empty",
            "",
            "RAG Retrieval & Specialist Draft:",
            "- Embedder: all-MiniLM-L6-v2 (cached)",
            "- Top-k search across ChromaDB",
            "- Exact [File, Page / Section] tags",
            "- Returns draft + conflict_flag",
        ],
        fill="#FFFFFF",
        outline="#059669",
        header_fill="#059669",
        title_font=card_title,
        body_font=card_body,
    )

    # External Actors Box (Groq + Gmail)
    draw_box(
        draw,
        (1165, 590, 1545, 745),
        "External Cloud Services",
        [
            "- Groq API: llama-3.3-70b-versatile",
            "- Gmail SMTP: Supervisor Approval &",
            "  Customer Final Delivery",
        ],
        fill="#FFFBEB",
        outline="#D97706",
        header_fill="#D97706",
        title_font=card_title,
        body_font=card_body,
    )

    # Arrows
    draw_arrow(draw, (360, 245), (490, 245), "POST /process-ticket", "#0284C7", badge_font, (-60, -24))
    draw_arrow(draw, (210, 325), (210, 415), "POST /webhook", "#EA580C", badge_font, (10, -10))
    draw_arrow(draw, (430, 480), (490, 480), "HTTP", "#EA580C", badge_font, (-18, -24))
    draw_arrow(draw, (490, 650), (430, 650), "Draft + Citations", "#2563EB", badge_font, (-52, 8))
    draw_arrow(draw, (748, 360), (748, 405), "", "#2563EB", badge_font)
    draw_arrow(draw, (748, 530), (748, 575), "", "#0D9488", badge_font)
    draw_arrow(draw, (975, 455), (1165, 455), "A2A JSON-RPC", "#059669", badge_font, (-48, -26))
    draw_arrow(draw, (1165, 505), (975, 505), "Evidence + Draft", "#059669", badge_font, (-54, 10))
    draw_arrow(draw, (748, 720), (748, 775), "/log-outcome", "#475569", badge_font, (10, -12))

    img.save(OUT_PATH)
    print(f"[DIAGRAM] Saved architecture diagram -> {OUT_PATH}")


if __name__ == "__main__":
    generate()
