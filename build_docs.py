import re, pandas as pd
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, Spacer, Preformatted, PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
D='/usr/share/fonts/truetype/dejavu/'
pdfmetrics.registerFont(TTFont('F', D+'DejaVuSans.ttf')); pdfmetrics.registerFont(TTFont('FB', D+'DejaVuSans-Bold.ttf'))
pdfmetrics.registerFontFamily('F', normal='F', bold='FB', italic='F', boldItalic='FB')
S=getSampleStyleSheet()
for n in ['Normal','Title','Heading2','Heading3','Code']: S[n].fontName='FB' if 'Head' in n or n=='Title' else 'F'
S['Normal'].fontSize=9; S['Normal'].leading=12; S['Title'].fontSize=14; S['Heading2'].fontSize=11; S['Code'].fontSize=6.5; S['Code'].leading=8
def fmt(t): return re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t.replace('&','&amp;').replace('<','&lt;'))
def flow(md):
    out, rows, code = [], [], None
    for line in md.split('\n')+['']:
        if line.startswith('```'):
            if code is None: code=[]
            else: out.append(Preformatted('\n'.join(code), S['Code'], maxLineLength=110)); code=None
            continue
        if code is not None: code.append(line); continue
        if line.startswith('|'):
            if not line.startswith('|---'): rows.append([Paragraph(fmt(c), S['Normal']) for c in line.strip('|').split('|')])
            continue
        if rows:
            t=Table(rows, repeatRows=1); t.setStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8e8f0')),('VALIGN',(0,0),(-1,-1),'TOP')]); out+=[t,Spacer(1,6)]; rows=[]
        if line.startswith('## '): out.append(Paragraph(fmt(line[3:]), S['Heading2']))
        elif line.startswith('# '): out.append(Paragraph(fmt(line[2:]), S['Title']))
        elif line.startswith('- '): out.append(Paragraph(fmt(line[2:]), S['Normal'], bulletText='•'))
        elif line: out+=[Paragraph(fmt(line), S['Normal']), Spacer(1,4)]
    return out
def build(path, story): SimpleDocTemplate(path, leftMargin=44, rightMargin=44, topMargin=36, bottomMargin=36).build(story)
nov=pd.read_csv('report/novelty.csv')
table='|Week of|Control|Free|Lift % (95% CI)|\n|---|---|---|---|\n'+'\n'.join(f'|{r.week}|{r.control:.3f}|{r.free:.3f}|{r.lift:.0f} ({r.lo:.0f} to {r.hi:.0f})|' for r in nov.itertuples())
body=open('report/report_body.md').read().replace('NOVELTY_TABLE',table)
build('report/CFO_memo.pdf', flow(open('report/cfo_memo.md').read()))
build('report/Zippto_report.pdf', flow(body)+[PageBreak()]+flow(open('report/answers.md').read().replace('# Answer table','# M3. Answer table (12 questions, with queries)')))
