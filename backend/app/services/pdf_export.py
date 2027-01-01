"""PDF export of video summaries using reportlab."""

from io import BytesIO
from pathlib import Path

from app.utils.logger import get_logger

logger = get_logger(__name__)


def _safe_import_reportlab():
    """Lazy import reportlab; return None if unavailable."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.platypus import (
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )

        return {
            "colors": colors,
            "A4": A4,
            "ParagraphStyle": ParagraphStyle,
            "getSampleStyleSheet": getSampleStyleSheet,
            "mm": mm,
            "Paragraph": Paragraph,
            "SimpleDocTemplate": SimpleDocTemplate,
            "Spacer": Spacer,
            "Table": Table,
            "TableStyle": TableStyle,
        }
    except ImportError:
        return None


def export_summary_pdf(
    job_id: str,
    filename: str,
    summary: str,
    chapters: list[dict],
    topics: list[str],
    transcript_segments: list[dict],
    sentiment_summary: dict | None = None,
    speakers: list[dict] | None = None,
    output_dir: Path | None = None,
) -> bytes | None:
    """Generate a PDF report of the video summary.

    Returns PDF bytes, or None if reportlab is unavailable.
    """
    rl = _safe_import_reportlab()
    if rl is None:
        logger.warning("reportlab not installed — PDF export unavailable")
        return None

    buffer = BytesIO()
    doc = rl["SimpleDocTemplate"](
        buffer,
        pagesize=rl["A4"],
        topMargin=25 * rl["mm"],
        bottomMargin=20 * rl["mm"],
        leftMargin=20 * rl["mm"],
        rightMargin=20 * rl["mm"],
    )

    styles = rl["getSampleStyleSheet"]()
    title_style = rl["ParagraphStyle"](
        "CustomTitle",
        parent=styles["Title"],
        fontSize=20,
        spaceAfter=12,
        textColor=rl["colors"].HexColor("#1a1a2e"),
    )
    heading_style = rl["ParagraphStyle"](
        "CustomHeading",
        parent=styles["Heading2"],
        fontSize=14,
        spaceBefore=16,
        spaceAfter=8,
        textColor=rl["colors"].HexColor("#16213e"),
    )
    body_style = rl["ParagraphStyle"](
        "CustomBody",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        spaceAfter=6,
    )
    meta_style = rl["ParagraphStyle"](
        "Meta",
        parent=styles["Normal"],
        fontSize=9,
        textColor=rl["colors"].HexColor("#666666"),
        spaceAfter=4,
    )

    elements: list = []

    # Title
    safe_filename = filename.replace("&", "&amp;").replace("<", "&lt;")
    elements.append(rl["Paragraph"](f"VidSynth Report: {safe_filename}", title_style))
    elements.append(rl["Paragraph"](f"Job ID: {job_id}", meta_style))
    elements.append(rl["Spacer"](1, 12))

    # Summary
    elements.append(rl["Paragraph"]("Summary", heading_style))
    safe_summary = summary.replace("&", "&amp;").replace("<", "&lt;")
    elements.append(rl["Paragraph"](safe_summary, body_style))
    elements.append(rl["Spacer"](1, 8))

    # Topics
    if topics:
        elements.append(rl["Paragraph"]("Key Topics", heading_style))
        topics_text = ", ".join(topics)
        elements.append(rl["Paragraph"](topics_text, body_style))
        elements.append(rl["Spacer"](1, 8))

    # Chapters
    if chapters:
        elements.append(rl["Paragraph"]("Chapters", heading_style))
        chapter_data = [["#", "Time", "Title", "Summary"]]
        for idx, ch in enumerate(chapters, 1):
            start = ch.get("start_time", 0)
            mins, secs = divmod(int(start), 60)
            chapter_data.append([
                str(idx),
                f"{mins}:{secs:02d}",
                ch.get("title", "")[:40],
                ch.get("summary", "")[:80],
            ])

        table = rl["Table"](chapter_data, colWidths=[30, 50, 120, 280])
        table.setStyle(rl["TableStyle"]([
            ("BACKGROUND", (0, 0), (-1, 0), rl["colors"].HexColor("#16213e")),
            ("TEXTCOLOR", (0, 0), (-1, 0), rl["colors"].white),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, rl["colors"].HexColor("#cccccc")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl["colors"].white, rl["colors"].HexColor("#f5f5f5")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        elements.append(table)
        elements.append(rl["Spacer"](1, 8))

    # Sentiment summary
    if sentiment_summary:
        elements.append(rl["Paragraph"]("Sentiment Analysis", heading_style))
        overall = sentiment_summary.get("overall", "N/A")
        dist = sentiment_summary.get("distribution", {})
        elements.append(rl["Paragraph"](f"Overall Sentiment: {overall}", body_style))
        if dist:
            dist_text = ", ".join(f"{k}: {v:.0%}" for k, v in dist.items())
            elements.append(rl["Paragraph"](f"Distribution: {dist_text}", body_style))
        elements.append(rl["Spacer"](1, 8))

    # Speakers
    if speakers:
        elements.append(rl["Paragraph"]("Speaker Diarization", heading_style))
        unique_speakers = sorted(set(s.get("speaker", "") for s in speakers))
        elements.append(
            rl["Paragraph"](
                f"Detected {len(unique_speakers)} speaker(s): {', '.join(unique_speakers)}",
                body_style,
            )
        )
        elements.append(rl["Spacer"](1, 8))

    # Footer
    elements.append(rl["Spacer"](1, 20))
    elements.append(
        rl["Paragraph"]("Generated by VidSynth — AI Video Summarizer", meta_style)
    )

    doc.build(elements)
    pdf_bytes = buffer.getvalue()

    if output_dir:
        pdf_path = output_dir / "summary.pdf"
        pdf_path.write_bytes(pdf_bytes)
        logger.info("PDF saved to %s (%d bytes)", pdf_path, len(pdf_bytes))

    return pdf_bytes
