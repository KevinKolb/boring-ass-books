import re
from reportlab.lib.pagesizes import A5
from reportlab.platypus import BaseDocTemplate,PageTemplate,Frame,Paragraph,Spacer,PageBreak
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER,TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import glob,os
t=open('/home/claude/frank/t.txt',encoding='utf-8-sig').read()
s=t.index('START OF'); s=t.index('\n',s)
e=t.find('*** END OF'); e=e if e!=-1 else len(t)
body=t[s:e].strip()
# drop the contents list: begin at the preface-ish first real heading
body=body[body.index('Letter 1\n',body.index('Letter 4')):] if False else body
paras=[re.sub(r'\s+',' ',p).strip() for p in body.split('\n\n') if p.strip()]
fonts=glob.glob('/usr/share/fonts/**/DejaVuSerif.ttf',recursive=True)
fb='Times-Roman'; fi='Times-Italic'; fbold='Times-Bold'
base=ParagraphStyle('b',fontName=fb,fontSize=10.5,leading=15,alignment=TA_JUSTIFY,spaceAfter=7,firstLineIndent=14)
head=ParagraphStyle('h',fontName=fbold,fontSize=16,leading=20,alignment=TA_CENTER,spaceBefore=30,spaceAfter=14)
title=ParagraphStyle('t',fontName=fbold,fontSize=28,leading=32,alignment=TA_CENTER,spaceAfter=10)
sub=ParagraphStyle('s',fontName=fi,fontSize=14,leading=18,alignment=TA_CENTER,spaceAfter=6)
def esc(x):
    x=x.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
    return re.sub(r'_(.+?)_',r'<i>\1</i>',x)
def foot(c,d):
    c.setFont('Times-Roman',8); c.drawCentredString(A5[0]/2,22,f'Boring Ass Books  ·  {d.page}')
doc=BaseDocTemplate('/home/claude/pdfbuild/Frankenstein-Boring-Ass-Books.pdf',pagesize=A5,leftMargin=40,rightMargin=40,topMargin=45,bottomMargin=48,title='Frankenstein; or, The Modern Prometheus',author='Mary Wollstonecraft Shelley')
doc.addPageTemplates([PageTemplate(id='p',frames=[Frame(40,48,A5[0]-80,A5[1]-93)],onPage=foot)])
st=[Spacer(1,120),Paragraph('FRANKENSTEIN',title),Paragraph('or, The Modern Prometheus',sub),Spacer(1,16),Paragraph('Mary Wollstonecraft Shelley',sub),Spacer(1,90),
    Paragraph('This public domain work is brought to you by<br/>Boring Ass Books.',ParagraphStyle('n',parent=sub,fontSize=10)),PageBreak()]
idx=[i for i,p in enumerate(paras) if p=='Letter 1'][-1]
for p in paras[idx:]:
    if p.startswith('End of the Project') or p.startswith('End of Project'): break
    if re.fullmatch(r'(Letter|Chapter) \d+|Preface|Walton, in continuation\.?',p,re.I) :
        st.append(Paragraph(esc(p),head)); continue
    st.append(Paragraph(esc(p),base))
doc.build(st)
