import re
from html import escape
from io import BytesIO
from pathlib import Path

import markdown
from bs4 import BeautifulSoup, Tag
from matplotlib.mathtext import math_to_image
from matplotlib.font_manager import FontProperties
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
)

SOURCE = Path(__file__).resolve().parents[1] / 'Resources' / 'turtle-rules.md'
WIDTH = A4[0] - 108
INK = '#183344'
TEAL = '#006D63'


def inline(node):
    markup = node.decode_contents().replace('<br/>', '<br />')
    return re.sub(r'<(/?)(strong|em)>',
                  lambda match: '<' + match[1] + ('b' if match[2] == 'strong' else 'i') + '>', markup)


def grid(node):
    rows = []
    for row in node.find_all('tr'):
        cells = []
        for cell in row.find_all(['td', 'th']):
            header = cell.name == 'th'
            style = ParagraphStyle('cell', fontName='Helvetica-Bold' if header else 'Helvetica',
                                   fontSize=9, leading=12, textColor='white' if header else INK)
            cells.append(Paragraph(inline(cell), style))
        rows.append(cells)
    widths = [max(row[index].minWidth() for row in rows) + 16 for index in range(len(rows[0]))]
    extra = (WIDTH - sum(widths)) / len(widths)
    return Table(rows, colWidths=[width + extra for width in widths], repeatRows=1,
                 spaceAfter=12, style=[
                     ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor(INK)),
                     ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#EDF5F4')]),
                     ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                     ('LINEBELOW', (0, -1), (-1, -1), 0.6, colors.HexColor(TEAL)),
                 ])


def equation(expression):
    buffer = BytesIO()
    math_to_image(f'${expression}$', buffer, prop=FontProperties(size=14), dpi=216, format='png')
    image = Image(buffer)
    scale = min(1 / 3, WIDTH / image.imageWidth)
    image.drawWidth = image.imageWidth * scale
    image.drawHeight = image.imageHeight * scale
    image.spaceAfter = 10
    return image


def story(text):
    from .figures import render

    expressions = []

    def protect_math(match):
        expressions.append(match[1])
        return f'<div data-equation="{len(expressions) - 1}"></div>'

    text = re.sub(r'^\$\$(.+?)\$\$[ \t]*$', protect_math, text, flags=re.MULTILINE)
    markup = markdown.markdown(text, extensions=['tables', 'toc'])
    document = BeautifulSoup(markup, 'html.parser')
    styles = getSampleStyleSheet()
    body = ParagraphStyle('body', fontName='Times-Roman', fontSize=11.5, leading=15,
                          textColor=INK, spaceAfter=8, allowWidows=0, allowOrphans=0)
    note = ParagraphStyle('note', parent=body, leftIndent=12, rightIndent=12,
                          fontSize=10, leading=13, textColor=TEAL, spaceAfter=12)
    seen = set()
    for node in document.children:
        if not isinstance(node, Tag) or node.name == 'hr':
            continue
        if node.name in ('h1', 'h2', 'h3', 'h4'):
            if node.name == 'h2' and node['id'] != 'table-of-contents':
                yield PageBreak()
            style = styles['Heading' + node.name[1]]
            style.textColor = colors.HexColor(TEAL if node.name in ('h3', 'h4') else INK)
            yield Paragraph(f'<a name="{node["id"]}"/>' + inline(node), style)
        elif node.name == 'p':
            yield Paragraph(inline(node), body)
        elif node.name in ('ul', 'ol'):
            for index, item in enumerate(node.find_all('li', recursive=False), 1):
                bullet = f'{index}.' if node.name == 'ol' else '\u2022'
                yield Paragraph(inline(item), ParagraphStyle('item', parent=body, leftIndent=16),
                                bulletText=bullet)
        elif node.name == 'table':
            yield grid(node)
        elif node.name == 'div' and node.has_attr('data-equation'):
            yield equation(expressions[int(node['data-equation'])])
        elif node.name == 'blockquote':
            if not node.get_text(strip=True).startswith('Figure '):
                for paragraph in node.find_all('p'):
                    yield Paragraph(inline(paragraph), note)
                continue
            title = re.fullmatch(r'Figure (\d+) placeholder: (.+)', node.strong.get_text()) if node.strong else None
            caption = node.find('strong', string='Caption:')
            key = node.code.get_text(strip=True) if node.code else ''
            if not title or not caption or not key or key in seen:
                raise ValueError(f'Invalid or duplicate figure: {key}')
            seen.add(key)
            description = caption.parent.get_text().removeprefix('Caption:').strip()
            label = f'Figure {title[1]}. {title[2]}'
            image = Image(render(key))
            image.drawWidth = WIDTH
            image.drawHeight = WIDTH * image.imageHeight / image.imageWidth
            yield KeepTogether([image, Spacer(1, 5),
                                Paragraph(f'<b>{escape(label)}</b><br/>{escape(description)}', note)])
        else:
            raise ValueError(f'Unsupported Markdown block: {node.name}')


def footer(canvas, document):
    canvas.saveState()
    canvas.setFont('Helvetica', 9)
    canvas.setFillColor(colors.HexColor(TEAL))
    canvas.drawString(48, 30, 'The Original Turtle Trading Rules')
    canvas.drawRightString(A4[0] - 48, 30, str(document.page))
    canvas.restoreState()


def export_pdf(source=SOURCE, output=None) -> Path:
    source = Path(source).resolve()
    target = Path(output).resolve() if output else source.with_name(source.stem + '-illustrated.pdf')
    if target.suffix.lower() != '.pdf' or target in (source, source.with_suffix('.pdf'), SOURCE.with_suffix('.pdf')):
        raise ValueError('Choose a separate PDF output path, not the source document.')
    buffer = BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=A4, title='The Original Turtle Trading Rules',
                                 leftMargin=48, rightMargin=48, topMargin=42, bottomMargin=52)
    document.build(list(story(source.read_text(encoding='utf-8-sig'))),
                   onFirstPage=footer, onLaterPages=footer)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(buffer.getvalue())
    return target