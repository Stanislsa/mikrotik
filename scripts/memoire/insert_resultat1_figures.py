from docx import Document
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph
from pathlib import Path

base = Path(__file__).resolve().parents[2]
versions = base / 'archive' / 'memoire' / 'versions'
figures = base / 'archive' / 'memoire' / 'figures'
src = versions / 'MEMOIRE_CONTROLE_ACCES_MIKROTIK_REVISE.docx'
out = versions / 'MEMOIRE_CONTROLE_ACCES_MIKROTIK_AVEC_FIGURES.docx'
doc = Document(src)
anchor = next(p for p in doc.paragraphs if p.text.strip().startswith('L’inspection du dépôt montre'))

def insert_paragraph_after(anchor, text='', style=None):
    p = OxmlElement('w:p')
    anchor._p.addnext(p)
    para = Paragraph(p, anchor._parent)
    if style:
        para.style = style
    if text:
        para.add_run(text)
    return para

intro = insert_paragraph_after(anchor, 'Les deux schémas ci-dessous synthétisent les éléments fonctionnels observés dans le prototype. Ils représentent une architecture conceptuelle et ne constituent pas la preuve d’une validation sur un routeur MikroTik réel.')
intro.paragraph_format.space_before = Pt(4)
intro.paragraph_format.space_after = Pt(8)
anchor = intro
figures = [
    ('resultat1_modele_donnees.jpg', 'Figure 1. Modèle conceptuel simplifié des données du prototype.'),
    ('resultat1_decision_acces.jpg', 'Figure 2. Parcours conceptuel de décision et d’application de l’accès.'),
]
for filename, caption in figures:
    p = insert_paragraph_after(anchor)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(figures / filename), width=Cm(15.5))
    c = insert_paragraph_after(p, caption)
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_after = Pt(10)
    for run in c.runs:
        run.italic = True
        run.font.size = Pt(9)
    anchor = c

doc.save(out)
print(out)
