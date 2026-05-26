"""
Generate an evidence-ready PDF investigation report using ReportLab.
"""
from __future__ import annotations

import io
import os
from datetime import datetime
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    HRFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# ─── Color palette ────────────────────────────────────────────────────────────
C_PRIMARY   = colors.HexColor("#1d6fdb")
C_CRITICAL  = colors.HexColor("#ef4444")
C_HIGH      = colors.HexColor("#f97316")
C_MEDIUM    = colors.HexColor("#f59e0b")
C_LOW       = colors.HexColor("#84cc16")
C_CLEAN     = colors.HexColor("#22c55e")
C_DARK      = colors.HexColor("#0f172a")
C_LIGHT     = colors.HexColor("#f8fafc")
C_BORDER    = colors.HexColor("#334155")

RISK_COLOR_MAP = {
    "critical": C_CRITICAL,
    "high":     C_HIGH,
    "medium":   C_MEDIUM,
    "low":      C_LOW,
    "clean":    C_CLEAN,
}


def _risk_color(score: float) -> Any:
    if score >= 80: return C_CRITICAL
    if score >= 60: return C_HIGH
    if score >= 40: return C_MEDIUM
    if score >= 20: return C_LOW
    return C_CLEAN


def _risk_label(score: float) -> str:
    if score >= 80: return "CRITICAL"
    if score >= 60: return "HIGH"
    if score >= 40: return "MEDIUM"
    if score >= 20: return "LOW"
    return "CLEAN"


# ─── Styles ───────────────────────────────────────────────────────────────────

def _build_styles():
    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle("title", fontSize=22, leading=28,
                                 textColor=colors.white, fontName="Helvetica-Bold",
                                 alignment=TA_LEFT),
        "subtitle": ParagraphStyle("subtitle", fontSize=10, leading=14,
                                    textColor=colors.HexColor("#94a3b8"),
                                    fontName="Helvetica"),
        "h2": ParagraphStyle("h2", fontSize=14, leading=18,
                               textColor=C_PRIMARY, fontName="Helvetica-Bold",
                               spaceBefore=16, spaceAfter=8),
        "h3": ParagraphStyle("h3", fontSize=11, leading=14,
                               textColor=C_DARK, fontName="Helvetica-Bold",
                               spaceBefore=10, spaceAfter=4),
        "body": ParagraphStyle("body", fontSize=9, leading=13,
                                textColor=C_DARK, fontName="Helvetica"),
        "small": ParagraphStyle("small", fontSize=8, leading=11,
                                 textColor=colors.HexColor("#64748b"),
                                 fontName="Helvetica"),
        "flag": ParagraphStyle("flag", fontSize=8, leading=12,
                                textColor=C_DARK, fontName="Helvetica",
                                leftIndent=6),
    }
    return styles


# ─── Generator ────────────────────────────────────────────────────────────────

def generate_report(
    investigation: dict,
    accounts: list[dict],
    transactions: list[dict],
    flags: list[dict],
    output_path: str | None = None,
) -> bytes:
    """
    Generate a PDF investigation report.

    Args:
        investigation: Dict with id, name, risk_score, summary, created_at, status
        accounts: List of account dicts
        transactions: List of transaction dicts (sorted by date)
        flags: List of flag dicts with flag_type, severity, description
        output_path: Optional path to write PDF file. If None, returns bytes.

    Returns:
        PDF bytes
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title=f"ABSA Report — {investigation.get('name', 'Investigation')}",
        author="ABSA Platform",
        subject="Financial Forensics Investigation Report",
    )

    styles = _build_styles()
    story = []

    # ── Cover header block ────────────────────────────────────────────────────
    risk_score = investigation.get("risk_score", 0)
    risk_color = _risk_color(risk_score)
    risk_label = _risk_label(risk_score)

    header_data = [[
        Paragraph(
            f"<b>AUTOMATED BANK STATEMENT ANALYSIS</b><br/>"
            f"<font size=14 color='#94a3b8'>Financial Forensics Investigation Report</font>",
            styles["title"]
        ),
        Paragraph(
            f"<font size=28><b>{risk_score:.0f}</b></font><br/>"
            f"<font size=9>{risk_label} RISK</font>",
            ParagraphStyle("risk_score", fontSize=28, alignment=TA_RIGHT,
                           textColor=risk_color, fontName="Helvetica-Bold"),
        ),
    ]]
    header_table = Table(header_data, colWidths=["70%", "30%"])
    header_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_DARK),
        ("ROWPADDING", (0, 0), (-1, -1), 16),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (0, -1), 20),
        ("RIGHTPADDING", (-1, 0), (-1, -1), 20),
        ("ROUNDEDCORNERS", [8]),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 0.5 * cm))

    # ── Investigation metadata ────────────────────────────────────────────────
    meta_items = [
        ("Case Name", investigation.get("name", "—")),
        ("Case ID", str(investigation.get("id", "—"))[:16] + "…"),
        ("Status", investigation.get("status", "—").upper()),
        ("Generated", datetime.now().strftime("%d %b %Y, %H:%M")),
        ("Accounts analysed", str(len(accounts))),
        ("Total transactions", str(len(transactions))),
        ("Flags raised", str(len(flags))),
        ("High-risk transactions", str(sum(1 for t in transactions if t.get("risk_score", 0) >= 60))),
    ]

    meta_data = [[Paragraph(k, styles["small"]), Paragraph(v, styles["body"])]
                 for k, v in meta_items]
    meta_table = Table(meta_data, colWidths=["40%", "60%"])
    meta_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), C_LIGHT),
        ("ROWPADDING", (0, 0), (-1, -1), 5),
        ("GRID", (0, 0), (-1, -1), 0.5, C_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 0.4 * cm))

    # ── Executive Summary ─────────────────────────────────────────────────────
    if investigation.get("summary"):
        story.append(Paragraph("Executive Summary", styles["h2"]))
        story.append(Paragraph(investigation["summary"], styles["body"]))
        story.append(Spacer(1, 0.3 * cm))

    # ── Fraud Flags ───────────────────────────────────────────────────────────
    if flags:
        story.append(Paragraph("Detected Fraud Indicators", styles["h2"]))
        for flag in flags:
            sev = flag.get("severity", "medium")
            sev_color = RISK_COLOR_MAP.get(sev, C_MEDIUM)
            flag_row = [[
                Paragraph(
                    f"<b>{flag.get('flag_type', '').replace('_', ' ').upper()}</b>",
                    ParagraphStyle("ft", fontSize=9, textColor=sev_color,
                                   fontName="Helvetica-Bold")
                ),
                Paragraph(sev.upper(),
                          ParagraphStyle("sv", fontSize=8, textColor=sev_color,
                                         alignment=TA_RIGHT, fontName="Helvetica-Bold")),
            ]]
            flag_table = Table(flag_row, colWidths=["70%", "30%"])
            flag_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                ("ROWPADDING", (0, 0), (-1, -1), 6),
                ("LINEBELOW", (0, 0), (-1, -1), 1, sev_color),
            ]))
            story.append(flag_table)
            if flag.get("description"):
                story.append(Paragraph(flag["description"], styles["flag"]))
            story.append(Spacer(1, 2 * mm))

    story.append(PageBreak())

    # ── Transaction Table ─────────────────────────────────────────────────────
    story.append(Paragraph("Transaction Detail", styles["h2"]))

    txn_header = ["Date", "Description", "Debit (₹)", "Credit (₹)", "Balance (₹)",
                  "Channel", "Risk"]
    txn_rows = [txn_header]

    display_txns = transactions[:200]  # cap at 200 for readability
    for t in display_txns:
        risk = t.get("risk_score", 0)
        rc = _risk_color(risk)
        txn_rows.append([
            str(t.get("txn_date") or "—"),
            Paragraph((t.get("description") or "—")[:60], styles["small"]),
            f"{t.get('debit', 0):,.0f}" if t.get("debit") else "—",
            f"{t.get('credit', 0):,.0f}" if t.get("credit") else "—",
            f"{t.get('balance', 0):,.0f}" if t.get("balance") else "—",
            t.get("channel") or "—",
            Paragraph(
                f"<font color='{rc.hexval()}'><b>{risk:.0f}</b></font>",
                styles["small"]
            ),
        ])

    col_widths = [2 * cm, 6 * cm, 2.2 * cm, 2.2 * cm, 2.2 * cm, 1.6 * cm, 1.2 * cm]
    txn_table = Table(txn_rows, colWidths=col_widths, repeatRows=1)
    txn_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), C_DARK),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("FONTSIZE", (0, 1), (-1, -1), 7),
        ("ROWPADDING", (0, 0), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, C_LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.5, C_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (2, 0), (4, -1), "RIGHT"),
    ]))
    story.append(txn_table)

    if len(transactions) > 200:
        story.append(Spacer(1, 3 * mm))
        story.append(Paragraph(
            f"Note: Showing 200 of {len(transactions)} transactions. "
            f"Export full dataset from the platform.",
            styles["small"]
        ))

    # ── Footer ────────────────────────────────────────────────────────────────
    story.append(Spacer(1, 1 * cm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=C_BORDER))
    story.append(Spacer(1, 3 * mm))
    story.append(Paragraph(
        f"Generated by ABSA Platform — Automated Bank Statement Analysis System | "
        f"Confidential — For Investigative Use Only | {datetime.now().strftime('%d %b %Y')}",
        ParagraphStyle("footer", fontSize=7, textColor=colors.HexColor("#94a3b8"),
                       alignment=TA_CENTER),
    ))

    doc.build(story)
    pdf_bytes = buffer.getvalue()

    if output_path:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "wb") as f:
            f.write(pdf_bytes)

    return pdf_bytes
