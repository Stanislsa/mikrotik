"""Redraw the use-case and relational model figures for the thesis copy."""

from __future__ import annotations

import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "archive" / "memoire" / "annexes_mikrotik"
USECASE_PNG = OUTPUT_DIR / "diagramme_cas_utilisation_corrige.png"
MODEL_PNG = OUTPUT_DIR / "modele_donnees_corrige.png"
DOCX_PATH = ROOT / "archive" / "memoire" / "versions" / "MEMOIRE_MIKROTIK_CITATIONS_BIBLIOGRAPHIE_FINAL_VISUELS_CORRIGES.docx"

INK = "#17233B"
MUTED = "#526179"
PURPLE = "#6747B8"
PURPLE_LIGHT = "#F4F0FC"
BLUE = "#2459D3"
GREEN = "#149A54"
ORANGE = "#E45A12"
TEAL = "#168A91"
PANEL_BORDER = "#AEB8C7"
CARD_BG = "#FFFFFF"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    options = ([r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
               if bold else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"])
    for path in options:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            pass
    return ImageFont.load_default()


def wrap(draw: ImageDraw.ImageDraw, text: str, face: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.split()
    output: list[str] = []
    line = ""
    for word in words:
        candidate = f"{line} {word}".strip()
        if line and draw.textbbox((0, 0), candidate, font=face)[2] > max_width:
            output.append(line)
            line = word
        else:
            line = candidate
    if line:
        output.append(line)
    return output


def centered_text(draw: ImageDraw.ImageDraw, text: str, center: tuple[int, int], face: ImageFont.FreeTypeFont, fill: str) -> None:
    box = draw.textbbox((0, 0), text, font=face)
    draw.text((center[0] - (box[2] - box[0]) / 2, center[1] - (box[3] - box[1]) / 2), text, font=face, fill=fill)


def draw_entity(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], title: str, fields: list[str], color: str, title_size: int = 27, body_size: int = 21) -> None:
    x1, y1, x2, y2 = box
    draw.rounded_rectangle(box, radius=16, fill=CARD_BG, outline=color, width=3)
    header_h = 50
    draw.rounded_rectangle((x1, y1, x2, y1 + header_h), radius=14, fill=color)
    draw.rectangle((x1, y1 + header_h - 14, x2, y1 + header_h), fill=color)
    centered_text(draw, title, ((x1 + x2) // 2, y1 + header_h // 2), font(title_size, True), "#FFFFFF")
    body_font = font(body_size)
    y = y1 + header_h + 13
    for field in fields:
        lines = wrap(draw, field, body_font, x2 - x1 - 28)
        for line in lines:
            draw.text((x1 + 16, y), line, font=body_font, fill=INK)
            y += body_size + 7


def draw_panel(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], title: str, color: str) -> None:
    draw.rounded_rectangle(box, radius=20, fill="#FBFCFE", outline=color, width=4)
    x1, y1, x2, _ = box
    bar = (x1 + 14, y1 + 12, x2 - 14, y1 + 64)
    draw.rounded_rectangle(bar, radius=12, fill=color)
    centered_text(draw, title, ((x1 + x2) // 2, y1 + 38), font(31, True), "#FFFFFF")


def draw_arrow(draw: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int], color: str = MUTED, label: str | None = None, dashed: bool = False) -> None:
    # Orthogonal connectors keep the relation labels away from entity text.
    x1, y1 = start
    x2, y2 = end
    mid_x = (x1 + x2) // 2
    points = [(x1, y1), (mid_x, y1), (mid_x, y2), (x2, y2)]
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        length = max(abs(bx - ax), abs(by - ay))
        if dashed:
            steps = max(1, length // 20)
            for i in range(0, steps, 2):
                t0, t1 = i / steps, min(1, (i + 1) / steps)
                draw.line((ax + (bx - ax) * t0, ay + (by - ay) * t0, ax + (bx - ax) * t1, ay + (by - ay) * t1), fill=color, width=4)
        else:
            draw.line((ax, ay, bx, by), fill=color, width=4)
    angle = 0 if x2 >= mid_x else 180
    if x2 == mid_x:
        angle = 90 if y2 >= y1 else 270
    if angle == 0:
        head = [(x2, y2), (x2 - 16, y2 - 10), (x2 - 16, y2 + 10)]
    elif angle == 180:
        head = [(x2, y2), (x2 + 16, y2 - 10), (x2 + 16, y2 + 10)]
    elif angle == 90:
        head = [(x2, y2), (x2 - 10, y2 - 16), (x2 + 10, y2 - 16)]
    else:
        head = [(x2, y2), (x2 - 10, y2 + 16), (x2 + 10, y2 + 16)]
    draw.polygon(head, fill=color)
    if label:
        centered_text(draw, label, (mid_x, min(y1, y2) - 34), font(19, True), color)


def make_model_diagram() -> None:
    w, h = 2700, 1740
    im = Image.new("RGB", (w, h), "#FFFFFF")
    d = ImageDraw.Draw(im)
    centered_text(d, "Modèle de données du prototype", (w // 2, 55), font(48, True), INK)
    centered_text(d, "Entités et clés étrangères relevées dans les modèles SQLAlchemy", (w // 2, 112), font(27), MUTED)

    # Two domain panels across the top.
    draw_panel(d, (50, 165, 1310, 735), "STRUCTURE ACADÉMIQUE", BLUE)
    draw_panel(d, (1350, 165, 2650, 735), "COMPTES ET RÔLES", PURPLE)
    y1, y2 = 330, 660
    ent = {
        "programs": (80, y1, 430, y2),
        "levels": (480, y1, 830, y2),
        "groups": (880, y1, 1230, y2),
        "roles": (1380, y1, 1730, y2),
        "user_roles": (1785, y1, 2160, y2),
        "users": (2215, y1, 2625, y2),
    }
    draw_entity(d, ent["programs"], "programs", ["PK  id", "code  unique", "name, status"], BLUE)
    draw_entity(d, ent["levels"], "levels", ["PK  id", "program_id  FK", "name, status"], BLUE)
    draw_entity(d, ent["groups"], "groups", ["PK  id", "level_id  FK", "name, academic_year, status"], BLUE)
    draw_entity(d, ent["roles"], "roles", ["PK  id", "name  unique", "description"], PURPLE)
    draw_entity(d, ent["user_roles"], "user_roles", ["user_id  PK / FK", "role_id  PK / FK", "association many-to-many"], PURPLE, 25, 20)
    draw_entity(d, ent["users"], "users", ["PK  id; matricule unique", "password_hash", "user_type, status", "group_id FK → groups.id"], PURPLE, 26, 20)
    draw_arrow(d, (430, 495), (480, 495), BLUE, "1:N")
    draw_arrow(d, (830, 495), (880, 495), BLUE, "1:N")
    draw_arrow(d, (1730, 495), (1785, 495), PURPLE, "1:N")
    draw_arrow(d, (2215, 495), (2160, 495), PURPLE, "1:N")

    # Academic/course scheduling panel.
    draw_panel(d, (50, 775, 1745, 1600), "COURS ET EMPLOI DU TEMPS", GREEN)
    sched_y1, sched_y2 = 1030, 1480
    schedule = {
        "teachers": (80, sched_y1, 420, sched_y2),
        "courses": (485, sched_y1, 825, sched_y2),
        "timetable": (890, sched_y1, 1290, sched_y2),
        "rooms": (1355, sched_y1, 1690, sched_y2),
    }
    draw_entity(d, schedule["teachers"], "teachers", ["PK  id", "matricule, email", "first_name, last_name", "status"], GREEN, 25, 21)
    draw_entity(d, schedule["courses"], "courses", ["PK  id", "code, name", "session_type, status", "teacher_id  FK"], GREEN, 25, 21)
    draw_entity(d, schedule["timetable"], "timetable_entries", ["PK  id", "course_id  FK", "group_id  FK", "room_id  FK nullable", "weekday or specific_date", "start_time, end_time, timezone, status"], GREEN, 22, 19)
    draw_entity(d, schedule["rooms"], "rooms", ["PK  id", "code, name", "capacity", "status"], GREEN, 25, 21)
    draw_arrow(d, (420, 1255), (485, 1255), GREEN, "1:N")
    draw_arrow(d, (825, 1255), (890, 1255), GREEN, "1:N")
    draw_arrow(d, (1355, 1255), (1290, 1255), GREEN, "0..1:N")

    # Access and audit panel.
    draw_panel(d, (1790, 775, 2650, 1600), "ACCÈS ET TRAÇABILITÉ", ORANGE)
    access = {
        "exceptions": (1820, 900, 2620, 1095),
        "sessions": (1820, 1120, 2620, 1335),
        "events": (1820, 1360, 2620, 1575),
    }
    draw_entity(d, access["exceptions"], "access_exceptions", ["user_id OU group_id FK (XOR)", "action, valid_from / valid_until", "reason, status, created_by  FK"], ORANGE, 24, 20)
    draw_entity(d, access["sessions"], "access_sessions", ["user_id  FK", "status, decision, network_result", "expires_at, router_ref, network_session_id", "accounting fields"], ORANGE, 24, 20)
    draw_entity(d, access["events"], "access_events", ["user_id / actor_id  FK", "session_id  FK", "event_type, result, reason, created_at"], ORANGE, 24, 20)
    draw_arrow(d, (2220, 1335), (2220, 1360), ORANGE, None)

    # The FK notes make cross-panel links explicit without long crossing lines.
    legend = "FK = clé étrangère  •  PK = clé primaire  •  N = plusieurs enregistrements"
    centered_text(d, legend, (w // 2, 1640), font(24, True), INK)
    note = "Aucune table router_configs n’existe dans le modèle courant; les secrets réseau sont gérés hors de la base."
    centered_text(d, note, (w // 2, 1685), font(21), MUTED)
    im.save(MODEL_PNG, format="PNG", dpi=(300, 300), optimize=True)


def draw_actor(draw: ImageDraw.ImageDraw, x: int, y: int, label: str, width: int = 250) -> None:
    draw.ellipse((x - 22, y - 82, x + 22, y - 38), outline=INK, width=5)
    draw.line((x, y - 38, x, y + 35), fill=INK, width=5)
    draw.line((x - 38, y - 6, x + 38, y - 6), fill=INK, width=5)
    draw.line((x, y + 35, x - 34, y + 78), fill=INK, width=5)
    draw.line((x, y + 35, x + 34, y + 78), fill=INK, width=5)
    face = font(23, True)
    lines = wrap(draw, label, face, width)
    y0 = y + 88
    for i, line in enumerate(lines):
        centered_text(draw, line, (x, y0 + i * 29), face, INK)


def draw_usecase(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], label: str, detail: str, color: str, dashed: bool = False) -> None:
    x1, y1, x2, y2 = box
    if dashed:
        # Dashed ellipse communicates that physical-router use cases are still targets.
        for angle in range(0, 360, 18):
            draw.arc(box, start=angle, end=angle + 10, fill=color, width=4)
    else:
        draw.ellipse(box, fill="#FFFFFF", outline=color, width=4)
    face = font(25, True)
    detail_face = font(19)
    label_lines = wrap(draw, label, face, x2 - x1 - 60)
    detail_lines = wrap(draw, detail, detail_face, x2 - x1 - 70)
    lh, dh = 31, 24
    height = len(label_lines) * lh + 6 + len(detail_lines) * dh
    y = y1 + ((y2 - y1) - height) // 2
    for line in label_lines:
        centered_text(draw, line, ((x1 + x2) // 2, y + lh // 2), face, color)
        y += lh
    y += 4
    for line in detail_lines:
        centered_text(draw, line, ((x1 + x2) // 2, y + dh // 2), detail_face, MUTED)
        y += dh


def make_usecase_diagram() -> None:
    w, h = 2800, 2145
    im = Image.new("RGB", (w, h), "#FFFFFF")
    d = ImageDraw.Draw(im)
    centered_text(d, "Cas d’utilisation du système de contrôle d’accès", (w // 2, 52), font(47, True), INK)
    centered_text(d, "Fonctions du prototype et frontières de validation réseau", (w // 2, 110), font(27), MUTED)

    boundary = (425, 175, 2350, 1880)
    d.rounded_rectangle(boundary, radius=22, fill="#FBFCFE", outline=BLUE, width=5)
    d.rounded_rectangle((450, 192, 2325, 260), radius=14, fill=BLUE)
    centered_text(d, "Système étudié : application et services de laboratoire", (1388, 226), font(32, True), "#FFFFFF")

    # Section headers inside the system boundary.
    for box, text, col in [((485, 290, 1195, 344), "PORTAIL UTILISATEUR", BLUE),
                           ((485, 1000, 1195, 1054), "ADMINISTRATION", PURPLE),
                           ((1270, 290, 2290, 344), "SERVICES RÉSEAU", TEAL)]:
        d.rounded_rectangle(box, radius=12, fill=col)
        centered_text(d, text, ((box[0] + box[2]) // 2, (box[1] + box[3]) // 2), font(27, True), "#FFFFFF")

    user_cases = [
        ((500, 370, 1180, 520), "S’authentifier", "Matricule et mot de passe"),
        ((500, 565, 1180, 715), "Consulter le résultat d’accès", "Autorisé ou refusé, avec motif adapté"),
        ((500, 760, 1180, 910), "Terminer la session applicative", "Déconnexion de l’interface"),
    ]
    admin_cases = [
        ((500, 1080, 1180, 1230), "Gérer comptes et rôles", "Créer, modifier, activer ou désactiver"),
        ((500, 1270, 1180, 1420), "Gérer données pédagogiques", "Programmes, groupes, cours et horaires"),
        ((500, 1460, 1180, 1610), "Gérer exceptions et sessions", "Consulter les événements, demander une révocation"),
    ]
    network_cases = [
        ((1330, 380, 2220, 530), "Évaluer une demande RADIUS", "FreeRADIUS appelle le service d’authentification"),
        ((1330, 590, 2220, 740), "Enregistrer la comptabilisation", "Start, Interim et Stop en laboratoire"),
        ((1330, 800, 2220, 960), "Lire l’état d’une session RouterOS", "API REST HTTPS, routeur physique à valider"),
        ((1330, 1020, 2220, 1180), "Demander la révocation réseau", "Confirmation réelle du hAP ac² non validée"),
    ]

    # Associations are drawn first, then the use-case ovals cover connector endpoints.
    draw_actor(d, 185, 640, "Usager\nétudiant ou personnel autorisé")
    draw_actor(d, 185, 1345, "Administrateur")
    draw_actor(d, 2580, 620, "FreeRADIUS\nlaboratoire")
    draw_actor(d, 2580, 1050, "MikroTik hAP ac²\ncible physique")

    def assoc_left(actor_x: int, actor_y: int, box: tuple[int, int, int, int]) -> None:
        end_x, end_y = box[0], (box[1] + box[3]) // 2
        d.line((actor_x + 40, actor_y, end_x - 18, end_y), fill="#7B8798", width=3)

    def assoc_right(box: tuple[int, int, int, int], actor_x: int, actor_y: int, dashed: bool = False) -> None:
        start_x, start_y = box[2], (box[1] + box[3]) // 2
        end_x = actor_x - 42
        if dashed:
            length = end_x - start_x
            for pos in range(start_x, end_x, 22):
                d.line((pos, start_y, min(pos + 12, end_x), start_y), fill="#A35454", width=3)
        else:
            d.line((start_x, start_y, end_x, start_y), fill="#7B8798", width=3)
        d.line((end_x, start_y, end_x, actor_y), fill="#7B8798", width=3)
        d.line((end_x, actor_y, actor_x - 42, actor_y), fill="#7B8798", width=3)

    for c in user_cases:
        assoc_left(225, 640, c[0])
    for c in admin_cases:
        assoc_left(225, 1345, c[0])
    for c in network_cases[:2]:
        assoc_right(c[0], 2538, 620)
    for c in network_cases[2:]:
        assoc_right(c[0], 2538, 1050, dashed=True)

    for box, title, detail in user_cases:
        draw_usecase(d, box, title, detail, BLUE)
    for box, title, detail in admin_cases:
        draw_usecase(d, box, title, detail, PURPLE)
    for i, (box, title, detail) in enumerate(network_cases):
        draw_usecase(d, box, title, detail, TEAL if i < 2 else "#A35454", dashed=i >= 2)

    # Legend distinguishes implemented/lab behavior from unverified physical integration.
    d.line((510, 1790, 620, 1790), fill="#7B8798", width=4)
    d.text((635, 1772), "Cas d’utilisation représenté dans le prototype ou le laboratoire", font=font(21), fill=INK)
    for x in range(1450, 1560, 22):
        d.line((x, 1790, min(x + 12, 1560), 1790), fill="#A35454", width=4)
    d.text((1575, 1772), "Intégration physique à valider", font=font(21), fill=INK)

    note = "Le rôle personnel n’accorde pas automatiquement l’accès : la décision dépend des règles d’éligibilité configurées."
    centered_text(d, note, (w // 2, 1990), font(22), MUTED)
    im.save(USECASE_PNG, format="PNG", dpi=(300, 300), optimize=True)


def replace_figures() -> None:
    replacements = {
        "word/media/image3.png": USECASE_PNG.read_bytes(),
        "word/media/image4.png": MODEL_PNG.read_bytes(),
    }
    temp = DOCX_PATH.with_suffix(".rewrite.tmp.docx")
    with zipfile.ZipFile(DOCX_PATH, "r") as source, zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as output:
        missing = set(replacements) - set(source.namelist())
        if missing:
            raise RuntimeError(f"Images attendues non trouvées dans le DOCX : {sorted(missing)}")
        for item in source.infolist():
            output.writestr(item, replacements.get(item.filename, source.read(item.filename)))
    temp.replace(DOCX_PATH)


if __name__ == "__main__":
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    make_usecase_diagram()
    make_model_diagram()
    replace_figures()
    print(USECASE_PNG)
    print(MODEL_PNG)
    print(DOCX_PATH)
