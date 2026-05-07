"""将实验报告 HTML 转换为 Word 文档 (.docx)"""
from docx import Document
from docx.shared import Pt, Inches, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
from bs4 import BeautifulSoup
import re


def set_cell_shading(cell, color):
    """设置单元格背景色"""
    shading = cell._element.get_or_add_tcPr()
    shading_elm = shading.makeelement(qn('w:shd'), {
        qn('w:fill'): color,
        qn('w:val'): 'clear',
    })
    shading.append(shading_elm)


def add_styled_paragraph(doc, text, style_name=None, bold=False, size=None,
                         color=None, alignment=None, space_after=None):
    """添加格式化段落"""
    p = doc.add_paragraph(style=style_name) if style_name else doc.add_paragraph()
    run = p.add_run(text)
    if bold:
        run.bold = True
    if size:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = RGBColor(*color)
    if alignment is not None:
        p.alignment = alignment
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    return p, run


def add_code_block(doc, code_text):
    """添加代码块（灰色背景）"""
    for i, line in enumerate(code_text.strip().split('\n')):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = Pt(14)
        # 设置灰色背景
        pPr = p._element.get_or_add_pPr()
        shading = pPr.makeelement(qn('w:shd'), {
            qn('w:fill'): 'F5F5F5',
            qn('w:val'): 'clear',
        })
        pPr.append(shading)
        run = p.add_run(line if line else ' ')
        run.font.name = 'Consolas'
        run.font.size = Pt(8)
        run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)


def create_docx_from_html(html_path, output_path):
    doc = Document()

    # 设置默认字体
    style = doc.styles['Normal']
    style.font.name = '宋体'
    style.font.size = Pt(11)
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    # 读取 HTML
    with open(html_path, 'r', encoding='utf-8') as f:
        soup = BeautifulSoup(f.read(), 'html.parser')

    # ===== 标题 =====
    title = soup.find('h1')
    if title:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(title.text.strip())
        run.bold = True
        run.font.size = Pt(22)
        run.font.name = '黑体'
        run.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')

    # ===== 基本信息表 =====
    info_table = soup.find('table', class_='info-table')
    if info_table:
        doc.add_paragraph()  # 空行
        rows = info_table.find_all('tr')
        table = doc.add_table(rows=len(rows), cols=2, style='Table Grid')
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, row in enumerate(rows):
            cells = row.find_all('td')
            if len(cells) >= 2:
                table.rows[i].cells[0].text = cells[0].text.strip()
                table.rows[i].cells[1].text = cells[1].text.strip()
                # 设置第一列宽度和背景
                table.rows[i].cells[0].width = Cm(3)
                for p in table.rows[i].cells[0].paragraphs:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    for run in p.runs:
                        run.bold = True
                        run.font.size = Pt(11)
                set_cell_shading(table.rows[i].cells[0], 'F5F5F5')

    # ===== 处理所有 H2 和后续内容 =====
    sections = []
    current_section = None
    for elem in soup.body.find_all(['h2', 'h3', 'p', 'pre', 'table', 'ul', 'ol'], recursive=True):
        # 跳过已处理的标题和信息表
        if elem.name == 'h1':
            continue
        if elem.name == 'table' and 'info-table' in (elem.get('class') or []):
            continue
        if elem.name == 'table' and 'toc' in (elem.parent.get('class') or []) if elem.parent else False:
            continue

    # 重新组织：按照文档顺序处理 body 内所有直接或间接的内容
    body = soup.body

    # 遍历 body 中的所有顶层元素
    for child in body.children:
        if not hasattr(child, 'name') or child.name is None:
            continue

        # H1 - 跳过（已处理）
        if child.name == 'h1':
            continue

        # 目录 - 跳过
        if child.name == 'div' and 'toc' in (child.get('class') or []):
            continue

        # 信息表 - 跳过（已在前面处理）
        if child.name == 'table' and 'info-table' in (child.get('class') or []):
            continue

        # H2 - 章节标题
        if child.name == 'h2':
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(24)
            p.paragraph_format.space_after = Pt(10)
            # 添加左边框效果 - 用 indent
            run = p.add_run(child.text.strip())
            run.bold = True
            run.font.size = Pt(16)
            run.font.name = '黑体'
            run.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
            run.font.color.rgb = RGBColor(0x2C, 0x3E, 0x50)
            # 下划线
            p_bottom = doc.add_paragraph()
            p_bottom.paragraph_format.space_before = Pt(0)
            p_bottom.paragraph_format.space_after = Pt(8)
            run_b = p_bottom.add_run('─' * 60)
            run_b.font.size = Pt(6)
            run_b.font.color.rgb = RGBColor(0xDD, 0xDD, 0xDD)

        # H3 - 子标题
        elif child.name == 'h3':
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(16)
            p.paragraph_format.space_after = Pt(6)
            run = p.add_run(child.text.strip())
            run.bold = True
            run.font.size = Pt(13)
            run.font.name = '黑体'
            run.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
            run.font.color.rgb = RGBColor(0x2C, 0x3E, 0x50)

        # 普通段落
        elif child.name == 'p':
            text = child.get_text().strip()
            if not text:
                continue
            p = doc.add_paragraph()
            p.paragraph_format.first_line_indent = Cm(0.7)
            # 处理段落中的 strong 标签
            strongs = child.find_all('strong')
            if strongs:
                parts = []
                last_end = 0
                full_text = child.get_text()
                for s in strongs:
                    s_text = s.get_text()
                    idx = full_text.find(s_text, last_end)
                    if idx > last_end:
                        parts.append(('normal', full_text[last_end:idx]))
                    parts.append(('bold', s_text))
                    last_end = idx + len(s_text)
                if last_end < len(full_text):
                    parts.append(('normal', full_text[last_end:]))

                for style_type, t in parts:
                    run = p.add_run(t)
                    run.font.size = Pt(11)
                    if style_type == 'bold':
                        run.bold = True
            else:
                run = p.add_run(text)
                run.font.size = Pt(11)

        # 代码块
        elif child.name == 'pre':
            code_text = child.get_text()
            add_code_block(doc, code_text)

        # 表格
        elif child.name == 'table':
            if 'data' in (child.get('class') or []):
                rows = child.find_all('tr')
                if rows:
                    table = doc.add_table(rows=len(rows), cols=len(rows[0].find_all(['th', 'td'])),
                                          style='Table Grid')
                    table.alignment = WD_TABLE_ALIGNMENT.CENTER
                    for i, row in enumerate(rows):
                        cells = row.find_all(['th', 'td'])
                        for j, cell in enumerate(cells):
                            if j < len(table.rows[i].cells):
                                table.rows[i].cells[j].text = cell.text.strip()
                                for p in table.rows[i].cells[j].paragraphs:
                                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                                    for run in p.runs:
                                        run.font.size = Pt(9)
                                if i == 0:  # 表头
                                    set_cell_shading(table.rows[i].cells[j], '2C3E50')
                                    for p in table.rows[i].cells[j].paragraphs:
                                        for run in p.runs:
                                            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                                            run.bold = True
                    doc.add_paragraph()  # 表格后空行

        # 无序列表
        elif child.name == 'ul':
            for li in child.find_all('li', recursive=False):
                text = li.get_text().strip()
                if not text:
                    continue
                p = doc.add_paragraph(style='List Bullet')
                # 处理 strong
                strongs = li.find_all('strong')
                if strongs:
                    p.clear()
                    parts = []
                    last_end = 0
                    full_text = li.get_text()
                    for s in strongs:
                        s_text = s.get_text()
                        idx = full_text.find(s_text, last_end)
                        if idx > last_end:
                            parts.append(('normal', full_text[last_end:idx]))
                        parts.append(('bold', s_text))
                        last_end = idx + len(s_text)
                    if last_end < len(full_text):
                        parts.append(('normal', full_text[last_end:]))
                    for st, t in parts:
                        run = p.add_run(t)
                        run.font.size = Pt(11)
                        if st == 'bold':
                            run.bold = True
                else:
                    p.clear()
                    run = p.add_run(text)
                    run.font.size = Pt(11)

        # 有序列表
        elif child.name == 'ol':
            for idx, li in enumerate(child.find_all('li', recursive=False), 1):
                text = li.get_text().strip()
                if not text:
                    continue
                p = doc.add_paragraph()
                run = p.add_run(f"{idx}. {text}")
                run.font.size = Pt(11)
                p.paragraph_format.left_indent = Cm(1)

        # Highlight div
        elif child.name == 'div' and 'highlight' in (child.get('class') or []):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.5)
            run = p.add_run(child.get_text().strip())
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(0x66, 0x66, 0x00)
            # 黄色背景
            pPr = p._element.get_or_add_pPr()
            shading = pPr.makeelement(qn('w:shd'), {
                qn('w:fill'): 'FFFDE7',
                qn('w:val'): 'clear',
            })
            pPr.append(shading)

        # Figure div (图注)
        elif child.name == 'div' and 'figure' in (child.get('class') or []):
            strong = child.find('strong')
            if strong:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run(strong.text.strip())
                run.bold = True
                run.font.size = Pt(10)
                run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
            pre = child.find('pre')
            if pre:
                add_code_block(doc, pre.get_text())

        # Footer div
        elif child.name == 'div' and 'footer' in (child.get('class') or []):
            doc.add_paragraph()
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(child.get_text().strip())
            run.font.size = Pt(9)
            run.font.color.rgb = RGBColor(0x99, 0x99, 0x99)

    # 设置页边距
    for section in doc.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)

    doc.save(output_path)
    print(f"Word 文档已保存: {output_path}")


if __name__ == '__main__':
    create_docx_from_html(
        r'C:\Users\51566\Downloads\reversi\实验报告.html',
        r'C:\Users\51566\Downloads\reversi\实验报告.docx'
    )
