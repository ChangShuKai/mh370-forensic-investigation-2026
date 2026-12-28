#!/usr/bin/env python3
"""
Render reports/MH370_Final_Investigation_Report.md directly into
reports/MH370_Final_Investigation_Report.pdf via headless Google Chrome,
guaranteeing 100% content parity, Traditional Chinese font support,
embedded figures, and page-break-safe tables.
"""

import html
import os
import re
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MD_PATH = REPO_ROOT / "reports" / "MH370_Final_Investigation_Report.md"
PDF_PATH = REPO_ROOT / "reports" / "MH370_Final_Investigation_Report.pdf"
TMP_HTML = Path("/tmp/mh370_final_report_render.html")


def slugify(title):
    # GitHub-style heading anchor slug (supports CJK + ASCII)
    s = title.strip().lower()
    s = re.sub(r"[`*_~]", "", s)
    s = re.sub(r"[^\w\u4e00-\u9fff\s-]", "", s)
    s = re.sub(r"\s+", "-", s)
    return s


def inline_format(text):
    stashed = []

    def stash(html_frag):
        stashed.append(html_frag)
        return f"\x00STASH{len(stashed)-1}\x00"

    text = re.sub(r"`([^`]+)`", lambda m: stash(f"<code>{html.escape(m.group(1))}</code>"), text)

    # Convert LaTeX inline $...$ into clean HTML math/Unicode
    def fmt_math(m):
        s = m.group(1)
        s = s.replace(r"\chi^2", "<i>&chi;</i><sup>2</sup>")
        s = s.replace(r"\chi", "<i>&chi;</i>")
        s = s.replace(r"\sigma", "&sigma;")
        s = s.replace(r"\mu\text{s}", "&mu;s").replace(r"\text{ µs}", " &mu;s").replace(r"\text{µs}", "&mu;s")
        s = s.replace(r"\cos\phi", "cos &phi;")
        s = s.replace(r"\ge", "&ge;").replace(r"\approx", "&approx;")
        s = s.replace(r"\%", "%")
        s = s.replace(r"L_{\text{fuel}}", "<i>L</i><sub>fuel</sub>")
        s = s.replace(r"p_{\text{miss}}", "<i>p</i><sub>miss</sub>")
        s = s.replace(r"M_w", "<i>M</i><sub>w</sub>")
        s = re.sub(r"\\mathbf\{([^}]+)\}", r"<strong>\1</strong>", s)
        s = re.sub(r"\\text\{([^}]+)\}", r"\1", s)
        return stash(f"<span class='math'>{s}</span>")

    text = re.sub(r"\$([^$]+)\$", fmt_math, text)

    # Escape remaining plain text
    text = html.escape(text)

    # Links [label](url)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    # Bold & italic
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)
    text = text.replace("&lt;br&gt;", "<br>")

    for i, frag in enumerate(stashed):
        text = text.replace(f"\x00STASH{i}\x00", frag)
    return text


def md_to_html(md_text):
    lines = md_text.splitlines()
    out = []
    i = 0
    n = len(lines)

    def is_table_sep(ln):
        s = ln.strip()
        return s.startswith("|") and set(s.replace("|", "").replace(":", "").replace("-", "").strip()) == set()

    while i < n:
        ln = lines[i]
        s = ln.strip()

        if not s:
            i += 1
            continue

        if s == "---":
            out.append("<hr>")
            i += 1
            continue

        # Headings
        hm = re.match(r"^(#{1,4})\s+(.+)$", s)
        if hm:
            lvl = len(hm.group(1))
            raw_t = hm.group(2).strip()
            anc = slugify(raw_t)
            out.append(f'<h{lvl} id="{anc}">{inline_format(raw_t)}</h{lvl}>')
            i += 1
            continue

        # Image block ![alt](src)
        im = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", s)
        if im:
            alt, src = im.group(1), im.group(2)
            abs_src = (MD_PATH.parent / src).resolve()
            uri = abs_src.as_uri() if abs_src.exists() else src
            out.append(
                f'<figure class="fig-block">'
                f'<img src="{uri}" alt="{html.escape(alt)}">'
                f'<figcaption>{html.escape(alt)}</figcaption>'
                f'</figure>'
            )
            i += 1
            continue

        # Blockquote / Alert
        if s.startswith(">"):
            b_lines = []
            while i < n and lines[i].strip().startswith(">"):
                b_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            alert_type = "note"
            alert_title = ""
            if b_lines and re.match(r"^\[!(IMPORTANT|NOTE|TIP|WARNING|CAUTION)\]$", b_lines[0]):
                alert_type = b_lines[0][2:-1].lower()
                alert_title = {"important": "核心裁決", "note": "重點說明", "tip": "關鍵結論"}[alert_type]
                b_lines = b_lines[1:]
            # Render inner lines (paragraphs & bullets)
            inner_html = []
            in_ul = False
            for bl in b_lines:
                bs = bl.strip()
                if not bs:
                    if in_ul:
                        inner_html.append("</ul>")
                        in_ul = False
                    continue
                if bs.startswith("- ") or bs.startswith("* "):
                    if not in_ul:
                        inner_html.append("<ul>")
                        in_ul = True
                    inner_html.append(f"<li>{inline_format(bs[2:])}</li>")
                else:
                    if in_ul:
                        inner_html.append("</ul>")
                        in_ul = False
                    inner_html.append(f"<p>{inline_format(bs)}</p>")
            if in_ul:
                inner_html.append("</ul>")
            hdr = f'<div class="alert-title">{alert_title}</div>' if alert_title else ""
            out.append(f'<div class="alert alert-{alert_type}">{hdr}{"".join(inner_html)}</div>')
            continue

        # Table
        if s.startswith("|") and i + 1 < n and is_table_sep(lines[i + 1]):
            headers = [c.strip() for c in s.strip("|").split("|")]
            aligns_raw = [c.strip() for c in lines[i + 1].strip().strip("|").split("|")]
            aligns = []
            for a in aligns_raw:
                if a.startswith(":") and a.endswith(":"):
                    aligns.append("center")
                elif a.endswith(":"):
                    aligns.append("right")
                else:
                    aligns.append("left")
            i += 2
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                cols = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                rows.append(cols)
                i += 1
            cls = "tbl-keep" if len(rows) <= 12 else "tbl-long"
            th_html = "".join(
                f'<th style="text-align:{aligns[k] if k < len(aligns) else "left"}">{inline_format(h)}</th>'
                for k, h in enumerate(headers)
            )
            tr_html = []
            for r in rows:
                tds = "".join(
                    f'<td style="text-align:{aligns[k] if k < len(aligns) else "left"}">{inline_format(c)}</td>'
                    for k, c in enumerate(r)
                )
                tr_html.append(f"<tr>{tds}</tr>")
            out.append(
                f'<div class="table-wrap {cls}"><table>'
                f'<thead><tr>{th_html}</tr></thead>'
                f'<tbody>{"".join(tr_html)}</tbody>'
                f'</table></div>'
            )
            continue

        # Unordered / Ordered Lists (including 1-level sub-bullets)
        if re.match(r"^(\d+\.\s+|[-*]\s+)", s):
            is_ol = bool(re.match(r"^\d+\.\s+", s))
            tag = "ol" if is_ol else "ul"
            items = []
            while i < n:
                raw_ln = lines[i]
                st = raw_ln.strip()
                if not st:
                    break
                if re.match(r"^(\d+\.\s+|[-*]\s+)", st) and not raw_ln.startswith("  "):
                    txt = re.sub(r"^(\d+\.\s+|[-*]\s+)", "", st)
                    items.append([txt, []])
                    i += 1
                elif raw_ln.startswith("  ") and re.match(r"^[-*]\s+", st) and items:
                    items[-1][1].append(re.sub(r"^[-*]\s+", "", st))
                    i += 1
                else:
                    break
            li_html = []
            for main_txt, subs in items:
                sub_h = ""
                if subs:
                    sub_h = "<ul>" + "".join(f"<li>{inline_format(sb)}</li>" for sb in subs) + "</ul>"
                li_html.append(f"<li>{inline_format(main_txt)}{sub_h}</li>")
            out.append(f'<{tag}>{"".join(li_html)}</{tag}>')
            continue

        # Paragraph
        para = [s]
        i += 1
        while i < n:
            ns = lines[i].strip()
            if not ns or ns == "---" or ns.startswith("#") or ns.startswith(">") or ns.startswith("|") or re.match(r"^!\[", ns) or re.match(r"^(\d+\.\s+|[-*]\s+)", ns):
                break
            para.append(ns)
            i += 1
        out.append(f'<p>{inline_format(" ".join(para))}</p>')

    return "\n".join(out)


CSS = """
@page {
  size: A4 portrait;
  margin: 14mm 13mm 15mm 13mm;
}
* { box-sizing: border-box; }
body {
  font-family: "Noto Sans CJK TC", "Noto Sans TC", "PingFang TC", "Microsoft JhengHei", sans-serif;
  color: #0f172a;
  font-size: 9.2pt;
  line-height: 1.56;
  margin: 0;
  padding: 0;
}
h1 {
  font-size: 17pt;
  font-weight: 800;
  color: #0b1f3a;
  border-bottom: 2.5px solid #1e40af;
  padding-bottom: 6px;
  margin: 0 0 12px 0;
  break-after: avoid;
  page-break-after: avoid;
}
h2 {
  font-size: 12.5pt;
  font-weight: 700;
  color: #1e3a8a;
  border-left: 4px solid #2563eb;
  padding-left: 8px;
  margin: 16px 0 8px 0;
  break-after: avoid;
  page-break-after: avoid;
}
h3 {
  font-size: 10.5pt;
  font-weight: 700;
  color: #0f172a;
  margin: 11px 0 5px 0;
  break-after: avoid;
  page-break-after: avoid;
}
p { margin: 5px 0; text-align: justify; }
ul, ol { margin: 4px 0 6px 0; padding-left: 20px; }
li { margin: 2.5px 0; }
hr { border: none; border-top: 1px solid #cbd5e1; margin: 12px 0; }
a { color: #1d4ed8; text-decoration: none; }
code {
  font-family: "DejaVu Sans Mono", monospace;
  font-size: 8.1pt;
  background: #f1f5f9;
  color: #0f172a;
  padding: 1px 3.5px;
  border-radius: 3px;
}
.math { font-family: "DejaVu Serif", Georgia, serif; }
.alert {
  border-radius: 6px;
  padding: 9px 12px;
  margin: 8px 0 12px 0;
  break-inside: avoid;
  page-break-inside: avoid;
}
.alert-important {
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  border-left: 4.5px solid #1d4ed8;
}
.alert-note {
  background: #f8fafc;
  border: 1px solid #cbd5e1;
  border-left: 4.5px solid #475569;
}
.alert-tip {
  background: #ecfdf5;
  border: 1px solid #a7f3d0;
  border-left: 4.5px solid #059669;
}
.alert-title {
  font-weight: 700;
  font-size: 9.2pt;
  color: #1e3a8a;
  margin-bottom: 3px;
}
.table-wrap {
  margin: 7px 0 10px 0;
}
.tbl-keep {
  break-inside: avoid;
  page-break-inside: avoid;
}
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 7.7pt;
  line-height: 1.38;
}
thead { display: table-header-group; }
tr {
  break-inside: avoid;
  page-break-inside: avoid;
}
th {
  background: #0f172a;
  color: #f8fafc;
  font-weight: 700;
  padding: 5px 6px;
  border: 1px solid #334155;
}
td {
  padding: 4.5px 6px;
  border: 1px solid #cbd5e1;
  vertical-align: top;
}
tbody tr:nth-child(even) { background: #f8fafc; }
.fig-block {
  margin: 9px 0 11px 0;
  padding: 6px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  text-align: center;
  break-inside: avoid;
  page-break-inside: avoid;
}
.fig-block img {
  max-width: 100%;
  max-height: 185mm;
  height: auto;
  display: block;
  margin: 0 auto;
}
.fig-block figcaption {
  margin-top: 5px;
  font-size: 8.1pt;
  color: #475569;
  font-weight: 600;
}
"""


def main():
    md_text = MD_PATH.read_text(encoding="utf-8")
    body = md_to_html(md_text)
    full_html = (
        "<!DOCTYPE html><html lang='zh-Hant'><head><meta charset='utf-8'>"
        "<title>MH370 跨領域科學鑑識與定位總結報告</title>"
        f"<style>{CSS}</style></head><body>{body}</body></html>"
    )
    TMP_HTML.write_text(full_html, encoding="utf-8")
    cmd = [
        "/usr/bin/google-chrome",
        "--headless",
        "--disable-gpu",
        "--no-sandbox",
        "--no-pdf-header-footer",
        f"--print-to-pdf={PDF_PATH}",
        TMP_HTML.as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    sz = PDF_PATH.stat().st_size
    print(f"Generated {PDF_PATH} ({sz:,} bytes / {sz/1e6:.2f} MB)")


if __name__ == "__main__":
    main()
