"""Redraw the functional architecture diagram and make a revised memory copy."""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
OUTPUT_IMAGE = ROOT / "archive" / "memoire" / "annexes_mikrotik" / "architecture_fonctionnelle_corrigee.png"
MEMOIRE_VERSIONS = ROOT / "archive" / "memoire" / "versions"
SOURCE_DOCX = MEMOIRE_VERSIONS / "MEMOIRE_MIKROTIK_CITATIONS_BIBLIOGRAPHIE_FINAL.docx"
OUTPUT_DOCX = MEMOIRE_VERSIONS / "MEMOIRE_MIKROTIK_CITATIONS_BIBLIOGRAPHIE_FINAL_VISUELS_CORRIGES.docx"

WIDTH, HEIGHT = 1800, 1980
BG = "#FFFFFF"
INK = "#17233B"
MUTED = "#526179"
CARD_BG = "#F7F9FC"
CARD_BORDER = "#AEB8C7"
COLORS = ["#2459D3", "#149A54", "#E45A12", "#7538DC", "#465569"]


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
        if bold
        else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
    )
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def wrap_lines(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        if current and draw.textbbox((0, 0), trial, font=font)[2] > max_width:
            lines.append(current)
            current = word
        else:
            current = trial
    if current:
        lines.append(current)
    return lines


def draw_centered_lines(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    center_x: int,
    top_y: int,
    font: ImageFont.FreeTypeFont,
    fill: str,
    line_gap: int,
) -> int:
    y = top_y
    for line in lines:
        box = draw.textbbox((0, 0), line, font=font)
        draw.text((center_x - (box[2] - box[0]) / 2, y), line, font=font, fill=fill)
        y += (box[3] - box[1]) + line_gap
    return y


def draw_card(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], accent: str, heading: str, body: str) -> None:
    x1, y1, x2, y2 = box
    draw.rounded_rectangle(box, radius=18, fill=CARD_BG, outline=CARD_BORDER, width=3)
    draw.rounded_rectangle((x1, y1, x2, y1 + 12), radius=6, fill=accent)
    heading_font = load_font(28, bold=True)
    body_font = load_font(25)
    heading_lines = wrap_lines(draw, heading, heading_font, x2 - x1 - 46)
    body_lines = wrap_lines(draw, body, body_font, x2 - x1 - 54)
    heading_height = len(heading_lines) * 35
    body_height = len(body_lines) * 33
    total_height = heading_height + 14 + body_height
    y = y1 + max(24, (y2 - y1 - total_height) // 2)
    y = draw_centered_lines(draw, heading_lines, (x1 + x2) // 2, y, heading_font, accent, 4)
    draw_centered_lines(draw, body_lines, (x1 + x2) // 2, y + 12, body_font, INK, 5)


def build_diagram() -> None:
    image = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image)
    title_font = load_font(49, bold=True)
    subtitle_font = load_font(28)
    title = "Système de contrôle d’accès à Internet"
    title_box = draw.textbbox((0, 0), title, font=title_font)
    draw.text(((WIDTH - title_box[2]) / 2, 26), title, font=title_font, fill=INK)
    subtitle = "Architecture fonctionnelle du prototype et de son intégration réseau"
    sub_box = draw.textbbox((0, 0), subtitle, font=subtitle_font)
    draw.text(((WIDTH - sub_box[2]) / 2, 91), subtitle, font=subtitle_font, fill=MUTED)

    lanes = [
        ("1. Authentification et portail captif", [
            ("Portail captif", "Page responsive avec matricule et mot de passe"),
            ("Vérification du compte", "Mot de passe vérifié, compte et statut contrôlés"),
            ("Réponse à l’utilisateur", "Accès accepté ou refus expliqué sans détail sensible"),
        ]),
        ("2. Données pédagogiques", [
            ("Comptes et groupes", "Rôles, formations, niveaux et groupes"),
            ("Cours et travaux pratiques", "Activités et règles d’éligibilité"),
            ("Emploi du temps", "Créneaux récurrents ou ponctuels"),
        ]),
        ("3. Décision d’accès et sessions", [
            ("Éléments évalués", "Compte, groupe, créneau et politique d’accès"),
            ("Décision métier", "Autoriser ou refuser avec un motif explicite"),
            ("Cycle de session", "Ouverture, suivi, expiration et révocation"),
        ]),
        ("4. Intégration au réseau MikroTik", [
            ("Adaptateur réseau isolé", "RADIUS pour l’authentification et API REST HTTPS pour la gestion"),
            ("Commande et vérification", "Le statut actif exige une confirmation vérifiée du routeur"),
            ("Routeur indisponible", "Aucun accès déclaré actif sans confirmation"),
        ]),
        ("5. Fonctions transversales", [
            ("Journalisation", "Décisions, modifications et erreurs"),
            ("Sécurité", "Hachage Argon2id, TLS et privilèges minimaux"),
            ("Administration", "Recherche, tableau de bord et sauvegardes"),
        ]),
    ]

    margin_x = 68
    card_gap = 26
    card_width = (WIDTH - 2 * margin_x - 2 * card_gap) // 3
    lane_top = 170
    lane_height = 280
    lane_gap = 54
    header_font = load_font(35, bold=True)

    for i, (lane_title, cards) in enumerate(lanes):
        color = COLORS[i]
        top = lane_top + i * (lane_height + lane_gap)
        bottom = top + lane_height
        draw.rounded_rectangle((44, top, WIDTH - 44, bottom), radius=18, outline=color, width=5)
        header_box = (66, top + 13, WIDTH - 66, top + 78)
        draw.rounded_rectangle(header_box, radius=12, fill=color)
        title_box = draw.textbbox((0, 0), lane_title, font=header_font)
        draw.text(((WIDTH - (title_box[2] - title_box[0])) / 2, top + 25), lane_title, font=header_font, fill="#FFFFFF")

        card_top = top + 86
        card_bottom = top + 258
        for j, (heading, body) in enumerate(cards):
            x1 = margin_x + j * (card_width + card_gap)
            draw_card(draw, (x1, card_top, x1 + card_width, card_bottom), color, heading, body)

        if i < 3:
            center_x = WIDTH // 2
            arrow_top = bottom + 7
            arrow_bottom = top + lane_height + lane_gap - 8
            draw.line((center_x, arrow_top, center_x, arrow_bottom - 13), fill=INK, width=8)
            draw.polygon(
                [(center_x - 16, arrow_bottom - 17), (center_x + 16, arrow_bottom - 17), (center_x, arrow_bottom)],
                fill=INK,
            )

    note_font = load_font(24, bold=True)
    note = "Principe : décision métier ≠ commande réseau ≠ confirmation du routeur."
    note_box = draw.textbbox((0, 0), note, font=note_font)
    draw.text(((WIDTH - note_box[2]) / 2, 1850), note, font=note_font, fill=INK)
    caveat_font = load_font(21)
    caveat = "Le laboratoire logiciel ne constitue pas une validation du HotSpot sur le MikroTik physique."
    caveat_box = draw.textbbox((0, 0), caveat, font=caveat_font)
    draw.text(((WIDTH - caveat_box[2]) / 2, 1892), caveat, font=caveat_font, fill=MUTED)
    image.save(OUTPUT_IMAGE, format="PNG", dpi=(300, 300), optimize=True)


def replace_embedded_figure() -> None:
    temp_docx = OUTPUT_DOCX.with_suffix(".tmp.docx")
    with zipfile.ZipFile(SOURCE_DOCX, "r") as source, zipfile.ZipFile(temp_docx, "w", zipfile.ZIP_DEFLATED) as output:
        media_path = "word/media/image2.png"
        if media_path not in source.namelist():
            raise RuntimeError(f"La figure attendue est absente du document : {media_path}")
        for item in source.infolist():
            data = IMAGE_BYTES if item.filename == media_path else source.read(item.filename)
            output.writestr(item, data)
    temp_docx.replace(OUTPUT_DOCX)


if __name__ == "__main__":
    OUTPUT_IMAGE.parent.mkdir(parents=True, exist_ok=True)
    IMAGE_BYTES = b""
    build_diagram()
    IMAGE_BYTES = OUTPUT_IMAGE.read_bytes()
    replace_embedded_figure()
    print(OUTPUT_IMAGE)
    print(OUTPUT_DOCX)
