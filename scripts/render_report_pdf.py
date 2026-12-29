#!/usr/bin/env python3
"""
Render Markdown investigation reports into publication-grade PDFs via headless Chrome:
  1. MH370_Final_Investigation_Report.md -> MH370_Final_Investigation_Report.pdf (original preserved)
  2. MH370_Engineering_Edition.md          -> MH370_Engineering_Edition.pdf (engineering theme + photo plates)
  3. MH370_Public_Visual_Edition.md        -> MH370_Public_Visual_Edition.pdf (magazine hero cover + visual theme)
"""

import html
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = REPO_ROOT / "reports"


def slugify(title):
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

    def fmt_math(m):
        s = m.group(1)
        s = s.replace(r"\chi^2", "<i>&chi;</i><sup>2</sup>").replace(r"\chi", "<i>&chi;</i>")
        s = s.replace(r"\sigma", "&sigma;")
        s = s.replace(r"^\circ", "&deg;").replace(r"\circ", "&deg;")
        s = s.replace(r"\mu\text{s}", "&mu;s").replace(r"\text{ µs}", " &mu;s").replace(r"\text{µs}", "&mu;s")
        s = s.replace(r"\cos\phi", "cos &phi;")
        s = s.replace(r"\theta_{\perp}", "&theta;<sub>&perp;</sub>")
        s = s.replace(r"\arctan(H/y)", "arctan(<i>H</i>/<i>y</i>)")
        s = s.replace(r"\frac{\mu_0}{4\pi}\frac{2M}{r^3}", "(&mu;<sub>0</sub>/4&pi;)&middot;(2<i>M</i>/<i>r</i><sup>3</sup>)")
        s = s.replace(r"\ge", "&ge;").replace(r"\approx", "&approx;").replace(r"\text{–}", "&ndash;")
        s = s.replace(r"\%", "%")
        s = s.replace(r"L_{\text{fuel}}", "<i>L</i><sub>fuel</sub>")
        s = s.replace(r"p_{\text{miss}}", "<i>p</i><sub>miss</sub>")
        s = s.replace(r"M_{wb}", "<i>M</i><sub>wb</sub>").replace(r"M_w", "<i>M</i><sub>w</sub>")
        s = re.sub(r"\\mathbf\{([^}]+)\}", r"<strong>\1</strong>", s)
        s = re.sub(r"\\text\{([^}]+)\}", r"\1", s)
        return stash(f"<span class='math'>{s}</span>")

    text = re.sub(r"\$([^$]+)\$", fmt_math, text)
    text = html.escape(text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)
    text = text.replace("&lt;br&gt;", "<br>")

    for i, frag in enumerate(stashed):
        text = text.replace(f"\x00STASH{i}\x00", frag)
    return text


def md_to_html(md_text, base_dir, pair_photos=True, lang="zh"):
    lines = md_text.splitlines()
    blocks = []
    i = 0
    n = len(lines)

    def is_table_sep(ln):
        s = ln.strip()
        return s.startswith("|") and set(s.replace("|", "").replace(":", "").replace("-", "").strip()) == set()

    while i < n:
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        if s == "---":
            blocks.append(("hr", "<hr>"))
            i += 1
            continue

        hm = re.match(r"^(#{1,4})\s+(.+)$", s)
        if hm:
            lvl = len(hm.group(1))
            raw_t = hm.group(2).strip()
            blocks.append((f"h{lvl}", f'<h{lvl} id="{slugify(raw_t)}">{inline_format(raw_t)}</h{lvl}>'))
            i += 1
            continue

        im = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", s)
        if im:
            alt, src = im.group(1), im.group(2)
            abs_src = (base_dir / src).resolve()
            uri = abs_src.as_uri() if abs_src.exists() else src
            is_photo = "/photos/" in src
            blocks.append(("photo" if is_photo else "fig", (uri, alt)))
            i += 1
            continue

        if s.startswith(">"):
            b_lines = []
            while i < n and lines[i].strip().startswith(">"):
                b_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            alert_type = "note"
            alert_title = ""
            if b_lines and re.match(r"^\[!(IMPORTANT|NOTE|TIP|WARNING|CAUTION)\]$", b_lines[0]):
                alert_type = b_lines[0][2:-1].lower()
                titles_map = (
                    {"important": "EXECUTIVE BRIEF", "note": "TECHNICAL NOTE", "tip": "OPERATIONAL TAKEAWAY", "warning": "WARNING", "caution": "CAUTION"}
                    if lang == "en"
                    else {"important": "核心裁決", "note": "重點說明", "tip": "關鍵結論", "warning": "注意", "caution": "警示"}
                )
                alert_title = titles_map[alert_type]
                b_lines = b_lines[1:]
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
            blocks.append(("alert", f'<div class="alert alert-{alert_type}">{hdr}{"".join(inner_html)}</div>'))
            continue

        if s.startswith("|") and i + 1 < n and is_table_sep(lines[i + 1]):
            headers = [c.strip() for c in s.strip("|").split("|")]
            aligns_raw = [c.strip() for c in lines[i + 1].strip().strip("|").split("|")]
            aligns = ["center" if (a.startswith(":") and a.endswith(":")) else ("right" if a.endswith(":") else "left") for a in aligns_raw]
            i += 2
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            cls = "tbl-keep" if len(rows) <= 13 else "tbl-long"
            th_html = "".join(f'<th style="text-align:{aligns[k] if k < len(aligns) else "left"}">{inline_format(h)}</th>' for k, h in enumerate(headers))
            tr_html = [
                "<tr>" + "".join(f'<td style="text-align:{aligns[k] if k < len(aligns) else "left"}">{inline_format(c)}</td>' for k, c in enumerate(r)) + "</tr>"
                for r in rows
            ]
            blocks.append(("table", f'<div class="table-wrap {cls}"><table><thead><tr>{th_html}</tr></thead><tbody>{"".join(tr_html)}</tbody></table></div>'))
            continue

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
                    items.append([re.sub(r"^(\d+\.\s+|[-*]\s+)", "", st), []])
                    i += 1
                elif raw_ln.startswith("  ") and re.match(r"^[-*]\s+", st) and items:
                    items[-1][1].append(re.sub(r"^[-*]\s+", "", st))
                    i += 1
                else:
                    break
            li_html = []
            for main_txt, subs in items:
                sub_h = ("<ul>" + "".join(f"<li>{inline_format(sb)}</li>" for sb in subs) + "</ul>") if subs else ""
                li_html.append(f"<li>{inline_format(main_txt)}{sub_h}</li>")
            blocks.append(("list", f'<{tag}>{"".join(li_html)}</{tag}>'))
            continue

        para = [s]
        i += 1
        while i < n:
            ns = lines[i].strip()
            if not ns or ns == "---" or ns.startswith("#") or ns.startswith(">") or ns.startswith("|") or re.match(r"^!\[", ns) or re.match(r"^(\d+\.\s+|[-*]\s+)", ns):
                break
            para.append(ns)
            i += 1
        blocks.append(("p", f'<p>{inline_format(" ".join(para))}</p>'))

    # Assemble HTML, pairing consecutive photos into clean 2-up photo plates
    out = []
    idx = 0
    while idx < len(blocks):
        kind, payload = blocks[idx]
        if pair_photos and kind == "photo" and idx + 1 < len(blocks) and blocks[idx + 1][0] == "photo":
            u1, a1 = payload
            u2, a2 = blocks[idx + 1][1]
            out.append(
                '<div class="photo-grid">'
                f'<figure class="photo-card"><img src="{u1}" alt="{html.escape(a1)}"><figcaption>{html.escape(a1)}</figcaption></figure>'
                f'<figure class="photo-card"><img src="{u2}" alt="{html.escape(a2)}"><figcaption>{html.escape(a2)}</figcaption></figure>'
                '</div>'
            )
            idx += 2
        elif kind in ("photo", "fig"):
            u, a = payload
            cls = "photo-single" if kind == "photo" else "fig-block"
            out.append(
                f'<figure class="{cls}">'
                f'<img src="{u}" alt="{html.escape(a)}">'
                f'<figcaption>{html.escape(a)}</figcaption>'
                f'</figure>'
            )
            idx += 1
        else:
            out.append(payload)
            idx += 1
    return "\n".join(out)


COMMON_CSS = """
@page { size: A4 portrait; margin: 11.5mm 12mm 12mm 12mm; }
* { box-sizing: border-box; }
body {
  font-family: "Noto Sans CJK TC", "Noto Sans TC", "PingFang TC", "Microsoft JhengHei", sans-serif;
  color: #0f172a;
  font-size: 9.1pt;
  line-height: 1.54;
  margin: 0; padding: 0;
}
h1 { font-size: 16.5pt; font-weight: 800; color: #0b1f3a; border-bottom: 2.5px solid #1e40af; padding-bottom: 6px; margin: 0 0 10px 0; break-after: avoid; }
h2 { font-size: 12.2pt; font-weight: 700; color: #1e3a8a; border-left: 4px solid #2563eb; padding-left: 8px; margin: 14px 0 7px 0; break-after: avoid; }
h3 { font-size: 10.2pt; font-weight: 700; color: #0f172a; margin: 10px 0 5px 0; break-after: avoid; }
p { margin: 5px 0; text-align: justify; }
ul, ol { margin: 4px 0 6px 0; padding-left: 20px; }
li { margin: 2.5px 0; }
hr { border: none; border-top: 1px solid #cbd5e1; margin: 11px 0; }
a { color: #1d4ed8; text-decoration: none; }
code { font-family: "DejaVu Sans Mono", monospace; font-size: 8pt; background: #f1f5f9; color: #0f172a; padding: 1px 3.5px; border-radius: 3px; }
.math { font-family: "DejaVu Serif", Georgia, serif; }
.alert { border-radius: 6px; padding: 9px 12px; margin: 8px 0 11px 0; break-inside: avoid; }
.alert-important { background: #eff6ff; border: 1px solid #bfdbfe; border-left: 4.5px solid #1d4ed8; }
.alert-note { background: #f8fafc; border: 1px solid #cbd5e1; border-left: 4.5px solid #475569; }
.alert-tip { background: #ecfdf5; border: 1px solid #a7f3d0; border-left: 4.5px solid #059669; }
.alert-title { font-weight: 700; font-size: 9.2pt; color: #1e3a8a; margin-bottom: 3px; }
.table-wrap { margin: 7px 0 10px 0; }
.tbl-keep { break-inside: avoid; page-break-inside: avoid; }
table { width: 100%; border-collapse: collapse; font-size: 7.6pt; line-height: 1.38; }
thead { display: table-header-group; }
tr { break-inside: avoid; page-break-inside: avoid; }
th { background: #0f172a; color: #f8fafc; font-weight: 700; padding: 5px 6px; border: 1px solid #334155; }
td { padding: 4.5px 6px; border: 1px solid #cbd5e1; vertical-align: top; }
tbody tr:nth-child(even) { background: #f8fafc; }
.fig-block, .photo-single {
  margin: 8px 0 10px 0; padding: 6px; background: #fff; border: 1px solid #e2e8f0; border-radius: 6px;
  text-align: center; break-inside: avoid; page-break-inside: avoid;
}
.fig-block img { max-width: 100%; max-height: 175mm; height: auto; display: block; margin: 0 auto; }
.photo-single img { max-width: 100%; max-height: 92mm; width: auto; height: auto; border-radius: 4px; display: block; margin: 0 auto; }
.fig-block figcaption, .photo-single figcaption { margin-top: 5px; font-size: 8pt; color: #334155; font-weight: 600; }
.photo-grid {
  display: grid; grid-template-columns: 1fr 1fr; gap: 8px;
  margin: 8px 0 10px 0; break-inside: avoid; page-break-inside: avoid;
}
.photo-card {
  margin: 0; padding: 6px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px;
  display: flex; flex-direction: column; justify-content: space-between;
}
.photo-card img {
  width: 100%; height: 52mm; object-fit: cover; border-radius: 4px; display: block;
}
.photo-card figcaption {
  margin-top: 4px; font-size: 7.5pt; color: #1e293b; line-height: 1.35; font-weight: 600;
}
"""

PUBLIC_EXTRA_CSS = """
body { font-size: 9.4pt; line-height: 1.55; color: #1e293b; }
h1 { font-size: 18pt; border-bottom: none; color: #0b1f3a; }
h2 { font-size: 12.6pt; color: #0f172a; border-left: 5px solid #0ea5e9; background: #f0f9ff; padding: 5px 10px; border-radius: 0 6px 6px 0; }
table { font-size: 8pt; }
th { background: #0b2545; }
.hero-cover {
  background: linear-gradient(155deg, #040d1a 0%, #0b223e 55%, #112d4e 100%);
  color: #f8fafc; border-radius: 10px; padding: 20px 22px 18px 22px; margin-bottom: 14px;
  border: 1px solid #1e3a5f; break-inside: avoid;
}
.hero-badge {
  display: inline-block; background: #0ea5e9; color: #040d1a; font-weight: 800; font-size: 7.8pt;
  padding: 3px 9px; border-radius: 999px; letter-spacing: 0.6px; margin-bottom: 8px;
}
.hero-title { font-size: 19pt; font-weight: 800; line-height: 1.3; margin: 0 0 6px 0; color: #ffffff; }
.hero-sub { font-size: 9.6pt; color: #cbd5e1; margin: 0 0 14px 0; line-height: 1.5; }
.hero-img-wrap { border-radius: 8px; overflow: hidden; border: 1px solid #334155; margin-bottom: 14px; }
.hero-img-wrap img { width: 100%; height: 64mm; object-fit: cover; display: block; }
.hero-cap { font-size: 7.4pt; color: #94a3b8; background: #020813; padding: 4px 8px; }
.kpi-strip { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
.kpi-box { background: rgba(15, 23, 42, 0.72); border: 1px solid #334155; border-top: 3px solid #38bdf8; border-radius: 6px; padding: 8px 9px; }
.kpi-num { font-size: 12pt; font-weight: 800; color: #38bdf8; line-height: 1.2; }
.kpi-lbl { font-size: 7.3pt; color: #cbd5e1; margin-top: 2px; line-height: 1.3; }
"""


def build_public_hero(base_dir):
    hero_img = (base_dir / "../figures/photos/01_9M_MRO_aircraft.jpg").resolve().as_uri()
    return f"""
<div class="hero-cover">
  <div class="hero-badge">MH370 六階段獨立科學鑑識｜大眾震撼視覺版</div>
  <div class="hero-title">消失在南印度洋的波音 777：用真實衛星、海底聲納與 409 枚海洋浮標，重算 MH370 最後落點</div>
  <div class="hero-sub">不引用二手臆測，親自從 NOAA、NASA、ATSB、INTERMAGNET 與 IGS 下載 2014–2026 原始實測紀錄與現場攝影證據，完整揭開 12 年謎團與為何至今尚未尋獲的深海真相。</div>
  <div class="hero-img-wrap">
    <img src="{hero_img}" alt="9M-MRO">
    <div class="hero-cap">實機攝影：馬來西亞航空 Boeing 777-2H6ER（註冊編號 9M-MRO，CC BY-SA 2.0 / Kentaro Iemoto）</div>
  </div>
  <div class="kpi-strip">
    <div class="kpi-box"><div class="kpi-num">36.0°–36.5°S</div><div class="kpi-lbl">六階段收斂首選核心<br>(90.8°E–91.5°E)</div></div>
    <div class="kpi-box"><div class="kpi-num">74.1% 勝率</div><div class="kpi-lbl">劇本 B：人為轉向後<br>交由 AP 飛至油盡</div></div>
    <div class="kpi-box"><div class="kpi-num">210.3 km²</div><div class="kpi-lbl">核心帶 SE 未掃縫隙<br>＋ 59.6% DHJ 冬浪區</div></div>
    <div class="kpi-box"><div class="kpi-num">409 枚浮標</div><div class="kpi-lbl">實測海流＋Pleiades<br>21.2% 命中 PHR_1</div></div>
  </div>
</div>
"""


def render_pdf(md_name, pdf_name, title, public_theme=False, lang="zh"):
    md_path = REPORTS_DIR / md_name
    pdf_path = REPORTS_DIR / pdf_name
    tmp_html = Path(f"/tmp/{pdf_name.replace('.pdf', '.html')}")
    md_text = md_path.read_text(encoding="utf-8")

    hero_html = ""
    if public_theme:
        # Remove leading H1 from markdown body since hero cover displays the main title cinematically
        md_text = re.sub(r"^#\s+[^\n]+\n+", "", md_text, count=1)
        hero_html = build_public_hero(REPORTS_DIR)

    body = md_to_html(md_text, REPORTS_DIR, pair_photos=True, lang=lang)
    css = COMMON_CSS + (PUBLIC_EXTRA_CSS if public_theme else "")
    html_lang = "en" if lang == "en" else "zh-Hant"
    full_html = (
        f"<!DOCTYPE html><html lang='{html_lang}'><head><meta charset='utf-8'>"
        f"<title>{html.escape(title)}</title><style>{css}</style></head>"
        f"<body>{hero_html}{body}</body></html>"
    )
    tmp_html.write_text(full_html, encoding="utf-8")
    cmd = [
        "/usr/bin/google-chrome",
        "--headless",
        "--disable-gpu",
        "--no-sandbox",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        tmp_html.as_uri(),
    ]
    subprocess.run(cmd, capture_output=True, text=True, check=True)
    sz = pdf_path.stat().st_size
    print(f"Generated {pdf_path.name} ({sz:,} bytes / {sz/1e6:.2f} MB)")


def main():
    targets = sys.argv[1:] if len(sys.argv) > 1 else ["eng", "pub"]
    if "orig" in targets:
        render_pdf("MH370_Final_Investigation_Report.md", "MH370_Final_Investigation_Report.pdf", "MH370 跨領域科學鑑識與定位總結報告", public_theme=False)
    if "eng" in targets:
        render_pdf("MH370_Engineering_Edition.md", "MH370_Engineering_Edition.pdf", "MH370 跨領域科學鑑識工程報告（Engineering Edition）", public_theme=False)
    if "pub" in targets:
        render_pdf("MH370_Public_Visual_Edition.md", "MH370_Public_Visual_Edition.pdf", "消失在南印度洋的波音 777：MH370 科學鑑識視覺特集", public_theme=True)
    if "oi_en" in targets:
        render_pdf("MH370_Ocean_Infinity_Southern_Search_Proposal_EN.md", "MH370_Ocean_Infinity_Southern_Search_Proposal_EN.pdf", "Target Reprioritization Proposal for Ocean Infinity: Pivoting South to 36.0S-36.5S", public_theme=False, lang="en")
    if "oi_zh" in targets:
        render_pdf("MH370_Ocean_Infinity_Southern_Search_Proposal_ZH.md", "MH370_Ocean_Infinity_Southern_Search_Proposal_ZH.pdf", "致 Ocean Infinity 搜尋目標重定優先序提案：南調 36.0S-36.5S 定量實證分析", public_theme=False, lang="zh")


if __name__ == "__main__":
    main()
