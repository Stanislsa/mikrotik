from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph


ROOT = Path(__file__).resolve().parents[2]
MEMOIRE_VERSIONS = ROOT / "archive" / "memoire" / "versions"
SOURCE = MEMOIRE_VERSIONS / "MEMOIRE_MIKROTIK_CITATIONS_BIBLIOGRAPHIE_FINAL_VISUELS_CORRIGES.docx"
OUTPUT = MEMOIRE_VERSIONS / "MEMOIRE_MIKROTIK_CITATIONS_BIBLIOGRAPHIE_FINAL_REVISE.docx"
ACCESS_DATE = "(consulté le 18 novembre 2026)."


def remove_paragraph(paragraph):
    element = paragraph._element
    element.getparent().remove(element)


def replace_text(paragraph, text, style="Normal"):
    paragraph.text = text
    paragraph.style = style


def insert_after(paragraph, text, style="Bibliography"):
    element = OxmlElement("w:p")
    paragraph._p.addnext(element)
    result = Paragraph(element, paragraph._parent)
    result.style = style
    result.add_run(text)
    return result


doc = Document(SOURCE)
paras = doc.paragraphs

# Introduction: use connected prose throughout and state the research problem
# declaratively. Keep the objective and expected-results paragraphs intact.
replace_text(
    paras[104],
    "Cette évolution met en évidence une difficulté pratique : fournir un accès utile tout en sachant qui se connecte et dans quelles conditions. Dans certains réseaux, les utilisateurs partagent une même clé Wi-Fi. Ce mode d’accès rend difficile l’identification individuelle et le suivi des autorisations.",
)
replace_text(
    paras[113],
    "La problématique de cette recherche réside dans la difficulté à relier de manière fiable l’identité des utilisateurs et les horaires universitaires aux décisions d’accès au réseau, à vérifier l’application de ces décisions par le routeur et à protéger les données personnelles traitées.",
)
replace_text(
    paras[116],
    "Les questions de recherche portent sur trois aspects : la représentation des utilisateurs, des groupes, des cours et des créneaux afin de produire une décision cohérente ; la distinction entre décision applicative, commande réseau et confirmation du routeur ; enfin, les mécanismes de sécurité, de journalisation et de protection des données à prévoir avant le déploiement.",
)
replace_text(
    paras[120],
    "Le travail analyse le cahier des charges et les besoins des acteurs, présente les notions de contrôle d’accès réseau, de portail captif, de MikroTik et de RADIUS, puis structure les principales données du système. Il décrit l’organisation de l’application et de ses composants orientés objet, examine les règles de décision fondées sur les comptes et les horaires, établit une méthode qui distingue simulations et essais réels, et recense les protections nécessaires aux identifiants, aux secrets réseau, aux journaux et aux données personnelles.",
)
replace_text(
    paras[127],
    "Trois hypothèses orientent le travail. La première avance qu’un modèle reliant les comptes, les groupes et les emplois du temps peut produire des décisions reproductibles lorsque les données et les règles sont définies. La deuxième suppose que séparer la décision métier, la commande réseau et la confirmation du routeur permet de représenter plus fidèlement l’état d’une session. La troisième pose que limiter les données collectées, gérer les permissions et contrôler la journalisation contribue à la sécurité et à la traçabilité.",
)
replace_text(
    paras[132],
    "Le mémoire s’organise en quatre parties. La première présente les concepts et l’état de l’art. La deuxième décrit les matériels et la méthode de vérification des hypothèses. La troisième expose les résultats obtenus. La quatrième discute ces résultats, présente les recommandations et clôt le travail par la conclusion générale.",
)

remove_indexes = list(range(133, 138)) + list(range(128, 131)) + list(range(121, 127)) + list(range(117, 120)) + [114]
for index in sorted(remove_indexes, reverse=True):
    remove_paragraph(paras[index])

# Separate primary/technical web resources into the webography and attach a
# single, explicit consultation date to every online source.
doc_paras = doc.paragraphs
web_heading = next(
    p for p in doc_paras
    if p.style.name == "Heading 1" and p.text.strip() == "WEBOGRAPHIE"
)
web_sources = (
    "FastAPI.",
    "PostgreSQL Global Development Group.",
    "MikroTik. (s. d.). HotSpot",
    "MikroTik. (s. d.). RADIUS",
    "MikroTik. (s. d.). REST API",
    "eduroam.",
    "FreeRADIUS Project.",
    "PacketFence Project.",
)

selected = []
for paragraph in list(doc.paragraphs):
    if paragraph.style.name == "Bibliography" and any(paragraph.text.startswith(prefix) for prefix in web_sources):
        selected.append(paragraph)

web_entries = []
for paragraph in selected:
    raw = paragraph.text.strip()
    remove_paragraph(paragraph)
    web_entries.append(raw.rstrip(" .") + " " + ACCESS_DATE)

# Add access dates to the remaining online bibliography entries (standards,
# RFCs, legal texts and official reports). Books without a URL are unchanged.
for paragraph in doc.paragraphs:
    if paragraph.style.name == "Bibliography" and ("http://" in paragraph.text or "https://" in paragraph.text or "doi.org/" in paragraph.text):
        if "consulté le" not in paragraph.text:
            paragraph.text = paragraph.text.rstrip(" .") + " " + ACCESS_DATE

# Remove the duplicated RFC 8910 reference.
seen_rfc8910 = False
for paragraph in list(doc.paragraphs):
    if paragraph.style.name == "Bibliography" and "RFC 8910" in paragraph.text:
        if seen_rfc8910:
            remove_paragraph(paragraph)
        seen_rfc8910 = True

cursor = web_heading
for entry in web_entries:
    cursor = insert_after(cursor, entry)

doc.save(OUTPUT)
print(f"Saved: {OUTPUT}")
print(f"Webography entries moved: {len(web_entries)}")
