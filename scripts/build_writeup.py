"""Render the reviewable four-page report from its Markdown source.
Optional report dependency: pip install reportlab
"""
from pathlib import Path
from html import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak

ROOT = Path(__file__).resolve().parents[1]
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name='ReportBody', fontName='Helvetica', fontSize=10.2, leading=12.4, spaceAfter=9, textColor=colors.HexColor('#213747')))
styles['Heading1'].fontSize = 18
styles['Heading1'].leading = 22
styles['Heading1'].textColor = colors.HexColor('#12374b')
styles['Heading2'].fontSize = 14
styles['Heading2'].textColor = colors.HexColor('#087f80')


def footer(canvas, doc):
    canvas.setStrokeColor(colors.HexColor('#d7e4eb')); canvas.line(48, 44, 564, 44)
    canvas.setFont('Helvetica', 8); canvas.setFillColor(colors.HexColor('#607b8b'))
    canvas.drawString(48, 31, 'WORKWORTH  |  ECON 8320  |  REVIEW DRAFT')
    canvas.drawRightString(564, 31, str(doc.page))


if __name__ == '__main__':
    story = []
    source = (ROOT/'docs/writeup_draft.md').read_text()
    for page_index, page in enumerate(source.split('---PAGE---')):
        if page_index: story.append(PageBreak())
        for paragraph in page.strip().split('\n\n'):
            if paragraph.startswith('# '): style, text = styles['Heading1'], paragraph[2:]
            elif paragraph.startswith('## '): style, text = styles['Heading2'], paragraph[3:]
            else: style, text = styles['ReportBody'], paragraph
            story.append(Paragraph(escape(text).replace('\n', '<br/>'), style))
    doc = SimpleDocTemplate(str(ROOT/'docs/WorkWorth_Writeup_Draft.pdf'), pagesize=(612,792),
                            rightMargin=48, leftMargin=48, topMargin=42, bottomMargin=56,
                            title='WorkWorth Project Write-up - Review Draft', author='Abhijith Reddy Patlori')
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
