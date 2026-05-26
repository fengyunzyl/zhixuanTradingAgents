"""Generate PDF reports from analysis results using fpdf2."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any

from fpdf import FPDF


_FONT_CANDIDATES = [
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/STHeiti Light.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansSC-Regular.ttf",
    "/usr/share/fonts/noto-cjk/NotoSansCJKsc-Regular.otf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
]


def _find_cjk_font() -> str | None:
    for path in _FONT_CANDIDATES:
        if Path(path).exists():
            return path
    return None


def _strip_think(text: str) -> str:
    return re.sub(r"<think>.*?</think>\s*", "", text, flags=re.DOTALL).strip()


def _signal_color(signal: str) -> tuple[int, int, int]:
    s = signal.upper()
    if "BUY" in s:
        return (34, 197, 94)
    if "SELL" in s:
        return (239, 68, 68)
    return (251, 191, 36)


_REPORT_SECTIONS = [
    ("market_report", "技术分析报告"),
    ("sentiment_report", "市场情绪报告"),
    ("news_report", "新闻舆情报告"),
    ("fundamentals_report", "基本面报告"),
    ("policy_report", "政策分析报告"),
    ("hot_money_report", "游资追踪报告"),
    ("lockup_report", "解禁/减持报告"),
]

_UNSUPPORTED_PDF_CHARS_RE = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\u2300-\u23FF"
    "\u2B00-\u2BFF"
    "\u2600-\u27BF"
    "\uFE0F"
    "]"
)


def sanitize_pdf_text(text: str) -> str:
    """Remove markdown/control glyphs that common CJK PDF fonts cannot render."""
    text = _strip_think(str(text))
    text = _UNSUPPORTED_PDF_CHARS_RE.sub("", text)
    return text.replace("\u00a0", " ")


def _clean_inline_markdown(text: str) -> str:
    text = sanitize_pdf_text(text)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = text.replace("`", "")
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"(\*\*|__)(.*?)\1", r"\2", text)
    text = re.sub(r"(\*|_)(.*?)\1", r"\2", text)
    text = re.sub(r"<[^>]+>", "", text)
    return text.strip()


def _is_table_separator(line: str) -> bool:
    stripped = line.strip()
    if "|" not in stripped or "-" not in stripped:
        return False
    cells = [cell.strip() for cell in stripped.strip("|").split("|")]
    return len(cells) >= 2 and all(re.fullmatch(r":?-{2,}:?", cell or "-") for cell in cells)


def _is_table_row(line: str) -> bool:
    stripped = line.strip()
    return stripped.count("|") >= 2 and not _is_table_separator(stripped)


def _split_table_row(line: str) -> list[str]:
    return [_clean_inline_markdown(cell) for cell in line.strip().strip("|").split("|")]


class _ReportPDF(FPDF):
    def __init__(self, ticker: str, trade_date: str, signal: str) -> None:
        super().__init__()
        self.ticker = ticker
        self.trade_date = trade_date
        self.signal = signal
        self._has_cjk = False

        font_path = _find_cjk_font()
        if font_path:
            self.add_font("CJK", "", font_path, uni=True)
            self.add_font("CJK", "B", font_path, uni=True)
            self._has_cjk = True

    def _use_font(self, style: str = "", size: int = 10) -> None:
        if self._has_cjk:
            self.set_font("CJK", style, size)
        else:
            self.set_font("Helvetica", style, size)

    def header(self) -> None:
        self._use_font("", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 6, f"A股多Agent投研分析  |  {self.ticker}  |  {self.trade_date}", align="C")
        self.ln(8)
        self.set_draw_color(60, 60, 60)
        self.line(10, self.get_y(), self.w - 10, self.get_y())
        self.ln(4)

    def footer(self) -> None:
        self.set_y(-15)
        self._use_font("", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="C")

    def add_cover(self) -> None:
        self.add_page()
        self.ln(60)

        self._use_font("B", 24)
        self.set_text_color(255, 90, 31)
        self.cell(0, 12, "A股多Agent投研分析报告", align="C")
        self.ln(20)

        self._use_font("B", 36)
        self.set_text_color(30, 30, 30)
        self.cell(0, 18, self.ticker, align="C")
        self.ln(16)

        self._use_font("", 14)
        self.set_text_color(100, 100, 100)
        self.cell(0, 10, f"分析日期: {self.trade_date}", align="C")
        self.ln(8)
        self.cell(0, 10, f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}", align="C")
        self.ln(20)

        r, g, b = _signal_color(self.signal)
        self._use_font("B", 40)
        self.set_text_color(r, g, b)
        self.cell(0, 20, self.signal.upper(), align="C")
        self.ln(20)

        self._use_font("", 9)
        self.set_text_color(120, 120, 120)
        self.multi_cell(
            0, 5,
            "免责声明: 本报告由 AI 多 Agent 系统自动生成, 仅供学习研究与技术演示, "
            "不构成任何投资建议。投资决策请咨询持牌专业机构。"
            "使用本报告所产生的任何损失由使用者自行承担。",
            align="C",
        )

    def add_section(self, title: str, content: str) -> None:
        self.add_page()
        self._use_font("B", 16)
        self.set_text_color(255, 90, 31)
        self.cell(0, 10, title)
        self.ln(12)
        self.render_markdown(content)

    def _usable_width(self) -> float:
        return self.w - self.l_margin - self.r_margin

    def _ensure_space(self, height: float) -> None:
        if self.get_y() + height > self.page_break_trigger:
            self.add_page()

    def _paragraph(self, text: str, *, size: int = 10, style: str = "", indent: float = 0) -> None:
        text = _clean_inline_markdown(text)
        if not text:
            return
        self._use_font(style, size)
        self.set_text_color(44, 50, 65)
        x = self.l_margin + indent
        width = self._usable_width() - indent
        self.set_x(x)
        lines = self.multi_cell(width, 5.8, text, dry_run=True, output="LINES", wrapmode="CHAR")
        self._ensure_space(min(max(len(lines), 1), 3) * 5.8 + 3)
        self.set_x(x)
        self.multi_cell(width, 5.8, text, align="L", wrapmode="CHAR")
        self.ln(1.6)

    def _heading(self, text: str, level: int) -> None:
        text = _clean_inline_markdown(text)
        if not text:
            return
        sizes = {1: 15, 2: 13, 3: 11, 4: 10}
        top_space = {1: 4.5, 2: 3.5, 3: 2.5, 4: 2.0}
        size = sizes.get(min(level, 4), 10)
        self.ln(top_space.get(min(level, 4), 2.0))
        self._ensure_space(12)
        self._use_font("B", size)
        self.set_text_color(255, 90, 31 if level <= 2 else 40)
        if level >= 3:
            self.set_text_color(31, 41, 55)
        self.multi_cell(0, 6.5, text)
        self.ln(1.5)

    def _rule(self) -> None:
        self.ln(2)
        self.set_draw_color(220, 226, 235)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(4)

    def _wrap_cell_text(self, text: str, width: float, style: str = "", size: float = 7.5) -> list[str]:
        self._use_font(style, int(size))
        lines = self.multi_cell(
            width,
            3.8,
            _clean_inline_markdown(text),
            dry_run=True,
            output="LINES",
            wrapmode="CHAR",
        )
        if not lines:
            return [""]
        if len(lines) > 10:
            return lines[:9] + [lines[9][: max(0, len(lines[9]) - 1)] + ["..."]]
        return lines

    def _table_widths(self, rows: list[list[str]]) -> list[float]:
        col_count = max(len(row) for row in rows)
        padded_rows = [row + [""] * (col_count - len(row)) for row in rows]
        self._use_font("", 7)
        weights = []
        for idx in range(col_count):
            sample = [row[idx] for row in padded_rows[:8]]
            max_width = max((self.get_string_width(cell[:36]) for cell in sample), default=12)
            weights.append(max(12, min(max_width + 8, 42)))
        total = sum(weights) or 1
        usable = self._usable_width()
        return [usable * weight / total for weight in weights]

    def _render_table(self, rows: list[list[str]]) -> None:
        if len(rows) < 2:
            return
        col_count = max(len(row) for row in rows)
        padded = [row + [""] * (col_count - len(row)) for row in rows]
        widths = self._table_widths(padded)
        line_h = 3.9
        pad = 1.3

        self.ln(1)
        for row_idx, row in enumerate(padded):
            is_header = row_idx == 0
            style = "B" if is_header else ""
            size = 7 if col_count > 5 else 8
            wrapped = [self._wrap_cell_text(cell, widths[idx] - 2 * pad, style, size) for idx, cell in enumerate(row)]
            row_h = max(len(lines) for lines in wrapped) * line_h + 2 * pad
            self._ensure_space(row_h + 2)

            x = self.l_margin
            y = self.get_y()
            if is_header:
                self.set_fill_color(255, 245, 240)
                self.set_text_color(128, 43, 12)
            else:
                self.set_fill_color(252, 253, 255 if row_idx % 2 else 248)
                self.set_text_color(47, 54, 69)
            self.set_draw_color(217, 223, 232)

            for col_idx, lines in enumerate(wrapped):
                w = widths[col_idx]
                self.rect(x, y, w, row_h, "DF")
                self._use_font(style, size)
                for line_idx, line in enumerate(lines):
                    self.set_xy(x + pad, y + pad + line_idx * line_h)
                    self.cell(w - 2 * pad, line_h, line)
                x += w
            self.set_y(y + row_h)
        self.ln(3)

    def _consume_table(self, lines: list[str], start: int) -> tuple[list[list[str]], int]:
        rows: list[list[str]] = []
        idx = start
        while idx < len(lines):
            line = lines[idx]
            if _is_table_separator(line):
                idx += 1
                continue
            if not _is_table_row(line):
                break
            rows.append(_split_table_row(line))
            idx += 1
        return rows, idx

    def render_markdown(self, content: str) -> None:
        lines = sanitize_pdf_text(content).splitlines()
        idx = 0
        paragraph: list[str] = []

        def flush_paragraph() -> None:
            if paragraph:
                self._paragraph(" ".join(part.strip() for part in paragraph if part.strip()))
                paragraph.clear()

        while idx < len(lines):
            raw = lines[idx].rstrip()
            stripped = raw.strip()

            if not stripped:
                flush_paragraph()
                self.ln(1.2)
                idx += 1
                continue

            heading = re.match(r"^(#{1,6})\s+(.+)$", stripped)
            alt_heading = re.match(r"^={2,}\s*(.+?)\s*={2,}$", stripped)
            if heading:
                flush_paragraph()
                self._heading(heading.group(2), len(heading.group(1)))
                idx += 1
                continue
            if alt_heading:
                flush_paragraph()
                self._heading(alt_heading.group(1), 3)
                idx += 1
                continue

            if re.fullmatch(r"[-*_]{3,}", stripped):
                flush_paragraph()
                self._rule()
                idx += 1
                continue

            if _is_table_row(stripped) and idx + 1 < len(lines) and _is_table_separator(lines[idx + 1]):
                flush_paragraph()
                table_rows, idx = self._consume_table(lines, idx)
                self._render_table(table_rows)
                continue

            bullet = re.match(r"^(\s*)([-*+])\s+(.+)$", raw)
            ordered = re.match(r"^(\s*)(\d+[.)])\s+(.+)$", raw)
            if bullet or ordered:
                flush_paragraph()
                match = bullet or ordered
                item_text = _clean_inline_markdown(match.group(3))
                if not item_text:
                    idx += 1
                    continue
                indent = min(len(match.group(1)) * 1.8, 12)
                marker = "•" if bullet else match.group(2)
                self._paragraph(f"{marker} {item_text}", size=9, indent=indent + 4)
                idx += 1
                continue

            quote = re.match(r"^>\s*(.+)$", stripped)
            if quote:
                flush_paragraph()
                self.set_fill_color(249, 250, 252)
                y = self.get_y()
                self._paragraph(quote.group(1), size=9, indent=4)
                self.set_draw_color(255, 140, 66)
                self.line(self.l_margin, y, self.l_margin, self.get_y() - 1)
                idx += 1
                continue

            paragraph.append(stripped)
            idx += 1

        flush_paragraph()


def generate_pdf(final_state: dict[str, Any], ticker: str, trade_date: str, signal: str) -> bytes:
    """Generate a PDF report and return it as bytes."""
    pdf = _ReportPDF(ticker, trade_date, signal)
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=20)

    pdf.add_cover()

    for key, title in _REPORT_SECTIONS:
        content = final_state.get(key, "")
        if content:
            pdf.add_section(title, str(content))

    debate = final_state.get("investment_debate_state")
    if debate and isinstance(debate, dict):
        parts = []
        if debate.get("bull_history"):
            parts.append(f"=== 多方论点 ===\n{debate['bull_history']}")
        if debate.get("bear_history"):
            parts.append(f"\n=== 空方论点 ===\n{debate['bear_history']}")
        if debate.get("judge_decision"):
            parts.append(f"\n=== 研究经理决策 ===\n{debate['judge_decision']}")
        if parts:
            pdf.add_section("多空辩论", "\n".join(parts))

    trader_decision = final_state.get("trader_investment_decision", "")
    if trader_decision:
        pdf.add_section("交易员决策", sanitize_pdf_text(str(trader_decision)))

    inv_plan = final_state.get("investment_plan", "")
    if inv_plan:
        pdf.add_section("最终投资建议", sanitize_pdf_text(str(inv_plan)))

    risk = final_state.get("risk_debate_state")
    if risk and isinstance(risk, dict):
        parts = []
        for key_name, label in [("aggressive_history", "激进观点"),
                                 ("conservative_history", "保守观点"),
                                 ("neutral_history", "中性观点")]:
            if risk.get(key_name):
                parts.append(f"=== {label} ===\n{risk[key_name]}")
        if risk.get("judge_decision"):
            parts.append(f"\n=== 风控决策 ===\n{risk['judge_decision']}")
        if parts:
            pdf.add_section("风控评估", "\n".join(parts))

    final_decision = final_state.get("final_trade_decision", "")
    if final_decision:
        pdf.add_section("最终决策", sanitize_pdf_text(str(final_decision)))

    return bytes(pdf.output())
