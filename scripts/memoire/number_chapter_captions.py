from pathlib import Path
from docx import Document


ROOT = Path(__file__).resolve().parents[2]
MEMOIRE_VERSIONS = ROOT / "archive" / "memoire" / "versions"
SOURCE = MEMOIRE_VERSIONS / "MEMOIRE_MIKROTIK_CITATIONS_BIBLIOGRAPHIE_FINAL_REVISE.docx"
OUTPUT = MEMOIRE_VERSIONS / "MEMOIRE_MIKROTIK_CITATIONS_BIBLIOGRAPHIE_FINAL_FIGURES_TABLEAUX.docx"


def replace(paragraph, text):
    paragraph.text = text


def add_caption_before(paragraph, text):
    caption = paragraph.insert_paragraph_before(text, style="Caption")
    return caption


doc = Document(SOURCE)
paras = doc.paragraphs

# Chapter I figure captions.
replace(paras[194], "Fig. I.1 : Architecture fonctionnelle du système")
replace(paras[210], "Fig. I.2 : Diagramme de cas d’utilisation")
replace(paras[213], "Fig. I.3 : Modèle de données (diagramme de classes)")

# Chapter I tables: renumber consecutively within the chapter.
replace(paras[191], "Tableau I.1 : Technologies utilisées")
replace(paras[233], "Tableau I.2 : Codification des variables de la méthode 1")
replace(paras[247], "Tableau I.3 : Codification des variables de la méthode 2")
replace(paras[258], "Tableau I.4 : Codification des variables de la méthode 3")

# Chapter II figure captions.
replace(paras[288], "Fig. II.1 : Modèle conceptuel des données mobilisées pour la décision d’accès")
replace(paras[291], "Fig. II.2 : Enchaînement des règles conduisant à une décision d’accès")
replace(paras[301], "Fig. II.3 : Flux d’authentification RADIUS et comptabilisation des sessions en laboratoire")
replace(paras[312], "Fig. II.4 : Synthèse des contrôles de sécurité et de traçabilité recensés")

# The three legacy diagrams are grouped under the first numbered appendix.
replace(paras[383], "Fig. 1.1 : Diagramme de séquence de l’authentification")
replace(paras[386], "Fig. 1.2 : Machine à états d’une session d’accès")
replace(paras[389], "Fig. 1.3 : Architecture de déploiement en laboratoire")

# Appendix A diagrams have source notes but no figure titles; add captions
# immediately before each source note, using the matching subsection title.
appendix_captions = [
    (402, "Fig. A.1 : Décision d’autorisation d’accès"),
    (406, "Fig. A.2 : Modèle conceptuel des données"),
    (410, "Fig. A.3 : Échanges RADIUS et cycle des sessions"),
    (414, "Fig. A.4 : États d’une session d’accès"),
    (418, "Fig. A.5 : Contrôles de sécurité recensés"),
    (422, "Fig. A.6 : Topologie du laboratoire"),
]
for index, text in reversed(appendix_captions):
    add_caption_before(paras[index], text)

doc.save(OUTPUT)
print(f"Saved: {OUTPUT}")
