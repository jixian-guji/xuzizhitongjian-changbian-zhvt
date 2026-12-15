# -*- coding: utf-8 -*-
"""续资治通鉴长编编译：520卷，按年分章。"""
import re, os, sys, subprocess

CN_NUM = {"一":1,"二":2,"三":3,"四":4,"五":5,"六":6,"七":7,"八":8,"九":9,"十":10}

def cn_num(n):
    digits = "零一二三四五六七八九"
    if n == 0: return "零"
    if n < 10: return digits[n]
    if n < 20: return "十" + (digits[n % 10] if n % 10 else "")
    if n < 100:
        t, o = n // 10, n % 10
        return digits[t] + "十" + (digits[o] if o else "")
    h, r = n // 100, n % 100
    result = digits[h] + "百"
    if r == 0: return result
    if r < 10: return result + "零" + digits[r]
    if r < 20: return result + "一十" + (digits[r % 10] if r % 10 else "")
    t, o = r // 10, r % 10
    return result + digits[t] + "十" + (digits[o] if o else "")

def to_judu(s):
    for ch in "\u201c\u201d\u2018\u2019": s = s.replace(ch, "")
    s = s.replace("《", "").replace("》", "")
    s = s.replace("（", "").replace("）", "")
    s = s.replace("(", "").replace(")", "")
    s = s.replace("…", "")
    s = s.replace("；", "、")
    s = s.replace("：", "。")
    s = s.replace("！", "。")
    s = s.replace("？", "。")
    s = s.replace("，", "、")
    return s

def tex_escape(s):
    s = s.replace("\\", r"\textbackslash{}")
    for ch, rep in (("#", r"\#{}"), ("%", r"\%{}"), ("&", r"\&{}"), ("_", r"\_{}"),
                    ("{", r"\{}"), ("}", r"\}"), ("$", r"\$"),
                    ("~", r"\textasciitilde{}"), ("^", r"\textasciicircum{}")):
        s = s.replace(ch, rep)
    return s

SRC = r"C:\git\daizhigev20\史藏\编年\续资治通鉴长编.txt"
OUTDIR = r"C:\Users\Administrator\Desktop\LaTex\资治通鉴"

HEADER_TEMPLATE = r"""\documentclass{zhvt-classic}

\usepackage{xcolor}
\usepackage{tikz}
\usepackage{graphicx}
\definecolor{sealbrown}{HTML}{874434}
\ExplSyntaxOn
\color_set:nnn { sealbrown } { HTML } { 874434 }
\ExplSyntaxOff

\zhvtset{
  grid color       = sealbrown,
  main font        = GenRyuMin2TW-SB,
  main font path   = C:/Users/Administrator/texmf/fonts/opentype/public/GenRyuMin2TW/,
  jiazhu font      = GenRyuMin2TW-M,
  jiazhu font path = C:/Users/Administrator/texmf/fonts/opentype/public/GenRyuMin2TW/,
  shukou page number chars = 5,
  shukou title chars = 4,
}

\title{续资治通鉴长编}[__DISPLAY__][2.2]\author{宋·李焘　撰}
\maker{闲叟漫記·重製}

\ExplSyntaxOn
\AtBeginDocument{
  \dim_set:Nn \l__zhvt_shukou_chapter_title_start_dim
    { \l__zhvt_shukou_title_height_dim + \l__zhvt_font_size_dim * 2 }
  \dim_set:Nn \l__zhvt_shukou_page_number_start_dim
    { \l__zhvt_shukou_chapter_title_start_dim + \l__zhvt_shukou_chapter_title_height_dim }
}
\ExplSyntaxOff

\begin{document}
\xeCJKDeclareCharClass{CJK}{"25A1}
\xeCJKDeclareCharClass{CJK}{"25A0}
\xeCJKDeclareCharClass{CJK}{"25CB}
\xeCJKDeclareCharClass{CJK}{"25CE}
\xeCJKDeclareCharClass{CJK}{"2500}
\xeCJKDeclareCharClass{CJK}{"2506}
\xeCJKDeclareCharClass{CJK}{"3013}
\xeCJKDeclareCharClass{CJK}{"3016,"3017}
\xeCJKDeclareCharClass{CJK}{"3005}
\xeCJKDeclareCharClass{CJK}{"2237}

\ExplSyntaxOn
\cs_set_protected:Npn \__zhvt_set_shukou_content: {
  \setstaticcontents * { title } {
    \vbox_to_ht:nn { \l__zhvt_baseline_skip_dim } {
      \vskip 14.2pt
      \hbox_to_wd:nn { \l__zhvt_shukou_title_height_dim } {
        \hfil
        \rotatebox [ origin = c ] { 90 } { \includegraphics [ width = 7mm , height = 33.8mm ] { yshs.png } }
        \hfil
      }
    }
  }
  \setdynamiccontents * { chapter }
  { \color{sealbrown} \vbox { \vskip 8.2pt \hbox to \l__zhvt_shukou_chapter_title_height_dim
    { \hfil \fontsize{18pt}{18pt}\selectfont \l__zhvt_title_str \quad \l__zhvt_chapter_title_tl \hfil } } }
  \setdynamiccontents * { page~number } { \color{sealbrown}\vbox{\vskip 9.2pt\hbox to \l__zhvt_shukou_chapter_title_height_dim{\hfil\fontsize{16pt}{16pt}\selectfont \zhnum { page }\hfil}} }
}
\__zhvt_set_shukou_content:
\ExplSyntaxOff

% ===== 目录 =====
\gridall
__TOC__

% ===== 封面 =====
\clearpage
\ExplSyntaxOn
\tl_set:Nn \l__zhvt_chapter_title_tl { __FIRST_VOL__ }
\tl_set:Nn \l__zhvt_title_display_tl { __FIRST_VOL__ }
\ExplSyntaxOff
\maketitle
"""

def main():
    text = open(SRC, encoding="utf-8").read()
    
    # Find content start (after 目录)
    content_start = text.find("帝　　号")
    if content_start < 0:
        print("未找到内容起点")
        sys.exit(1)
    
    content = text[content_start:]
    lines = content.split("\n")
    
    # Parse by year markers: 年　　号 XXX
    chapters = []
    cur_title, cur = None, []
    for ln in lines:
        m = re.match(r"^年　　号\s+(.+)", ln.strip())
        if m:
            if cur_title is not None:
                chapters.append((cur_title, cur))
            # Extract just the year name (before parenthesis)
            year_full = m.group(1)
            year_name = re.match(r'([^(（]+)', year_full).group(1).strip()
            cur_title, cur = year_name, []
            continue
        if cur_title is None: continue
        body = ln.strip()
        if body: cur.append(body)
    if cur_title is not None:
        chapters.append((cur_title, cur))
    
    print("解析到年: %d" % len(chapters), flush=True)
    print("第一年: %s, 最后一年: %s" % (chapters[0][0], chapters[-1][0]), flush=True)
    
    # Split into parts (each part ~60 years)
    n_chapters = len(chapters)
    split_size = 60
    n_parts = (n_chapters + split_size - 1) // split_size
    
    display = "续资治通鉴长编　共%s年" % cn_num(n_chapters)
    
    # Generate TOC
    toc_lines = []
    toc_lines.append("\\par\\hspace{3.5em}续资治通鉴长编　凡%s年" % cn_num(n_chapters))
    for title, _ in chapters:
        toc_lines.append("\\par\\hspace{3.5em}%s" % title)
    toc_str = "\n".join(toc_lines)
    
    first_vol = chapters[0][0]
    
    header = (HEADER_TEMPLATE
              .replace("__DISPLAY__", display)
              .replace("__TOC__", toc_str)
              .replace("__FIRST_VOL__", first_vol))
    
    parts_list = []
    for i in range(n_parts):
        chunk = chapters[i*split_size:(i+1)*split_size]
        parts = [header]
        for title, paras in chunk:
            parts.append("\\chapter{%s}" % title)
            for p in paras:
                p = to_judu(p)
                p = tex_escape(p)
                parts.append("\\hspace*{2em}%s\\\\" % p)
            parts.append("\\par")
        parts.append("\\end{document}")
        
        jobname = "续资治通鉴长编_%d" % (i+1)
        tex_path = os.path.join(OUTDIR, "%s.tex" % jobname)
        with open(tex_path, "w", encoding="utf-8") as f:
            f.write("\n".join(parts))
        
        total_chars = sum(len(re.findall(r"[\u4e00-\u9fff]", p)) for _, paras in chunk for p in paras)
        print("  tex: %s (%d字节, %d汉字)" % (tex_path, os.path.getsize(tex_path), total_chars), flush=True)
        
        r = subprocess.run(["xelatex", "-interaction=nonstopmode", "-halt-on-error",
                            "-jobname=" + jobname, tex_path], capture_output=True)
        log_path = os.path.join(OUTDIR, "%s.log" % jobname)
        log = open(log_path, encoding="utf-8", errors="ignore").read()
        errs = len(re.findall(r"^! ", log, re.M))
        print("  %s: 错误=%d" % (jobname, errs), flush=True)
        if not errs:
            pdf_path = os.path.join(OUTDIR, "%s.pdf" % jobname)
            if os.path.exists(pdf_path):
                print("  ✓ %s: %d字节" % (jobname, os.path.getsize(pdf_path)), flush=True)
        parts_list.append((jobname, errs))
    
    # Merge
    if len(parts_list) > 1:
        print("  合并PDF...", flush=True)
        from pypdf import PdfWriter, PdfReader
        pdf_parts = [os.path.join(OUTDIR, "%s.pdf" % jn) for jn, _ in parts_list]
        output = os.path.join(OUTDIR, "续资治通鉴长编.pdf")
        writer = PdfWriter()
        total_pages = 0
        for p in pdf_parts:
            if not os.path.exists(p):
                print("  ⚠ 缺少: %s" % p)
                continue
            reader = PdfReader(p)
            n = len(reader.pages)
            total_pages += n
            print("  %s: %d pages" % (os.path.basename(p), n))
            for page in reader.pages:
                writer.add_page(page)
        with open(output, "wb") as f:
            writer.write(f)
        print("  合并: %s (%d pages, %d bytes)" % (output, total_pages, os.path.getsize(output)), flush=True)
    
    # Cover+TOC
    print("  生成封面+目录...", flush=True)
    tex_path = os.path.join(OUTDIR, "续资治通鉴长编_封面总目录.tex")
    with open(tex_path, "w", encoding="utf-8") as f:
        f.write(header + "\n\\end{document}")
    r = subprocess.run(["xelatex", "-interaction=nonstopmode", "-halt-on-error",
                        "-jobname=续资治通鉴长编_封面总目录", tex_path], capture_output=True)
    log_path = os.path.join(OUTDIR, "续资治通鉴长编_封面总目录.log")
    log = open(log_path, encoding="utf-8", errors="ignore").read()
    errs = len(re.findall(r"^! ", log, re.M))
    if not errs:
        pdf_path = os.path.join(OUTDIR, "续资治通鉴长编_封面总目录.pdf")
        if os.path.exists(pdf_path):
            print("  ✓ 封面+目录: %d字节" % os.path.getsize(pdf_path), flush=True)
    
    print("\n=== 完成 ===", flush=True)

if __name__ == "__main__":
    main()
