"""Minimal resume PDF writer (reportlab).

Line markup: "# " name, "## " section heading, "- " bullet, anything else body text.
"""
from __future__ import annotations

import textwrap
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

_MARGIN = 54


def write_resume_pdf(path: Path, lines: list[str]) -> None:
    c = canvas.Canvas(str(path), pagesize=A4)
    width, height = A4
    y = height - _MARGIN

    def need(space: float) -> None:
        nonlocal y
        if y - space < _MARGIN:
            c.showPage()
            y = height - _MARGIN

    for line in lines:
        if line.startswith("# "):
            need(26)
            c.setFont("Helvetica-Bold", 18)
            c.drawString(_MARGIN, y, line[2:])
            y -= 22
        elif line.startswith("## "):
            need(30)
            y -= 8
            c.setFont("Helvetica-Bold", 11)
            c.drawString(_MARGIN, y, line[3:].upper())
            c.setLineWidth(0.6)
            c.line(_MARGIN, y - 4, width - _MARGIN, y - 4)
            y -= 18
        elif not line.strip():
            y -= 6
        else:
            bullet = line.startswith("- ")
            text = line[2:] if bullet else line
            indent = 12 if bullet else 0
            for i, chunk in enumerate(textwrap.wrap(text, 98 - indent // 6) or [""]):
                need(14)
                c.setFont("Helvetica", 9.5)
                if bullet and i == 0:
                    c.drawString(_MARGIN + 2, y, "•")
                c.drawString(_MARGIN + indent, y, chunk)
                y -= 13
    c.save()
