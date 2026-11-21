# Imports pour le moteur de décision d'accès
from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models import AccessException, Course, Group, Level, Program, TimetableEntry, User


def evaluate_access(db: Session, user: User, now: datetime | None = None) -> dict:
    """
    Évalue si un utilisateur doit avoir accès à Internet à l'instant donné.
    
    Algorithme de décision:
    1. Vérifier que le compte et le groupe sont actifs
    2. Rechercher les exceptions temporaires applicables (user ou groupe)
    3. Une exception 'deny' l'emporte toujours sur une exception 'allow'
    4. Sans exception: refus pour le personnel (politique à valider)
    5. Pour les étudiants: recherche d'un créneau horaire actif du groupe
    6. Le créneau doit correspondre au jour/date et à l'heure locale (début inclus, fin exclue)
    
    Retourne:
    - allowed: booléen indiquant si l'accès est autorisé
    - reason: motif de la décision (pour logging)
    - period_end: timestamp ISO de fin d'éligibilité (si autorisé)
    - course: nom du cours (si applicable)
    """
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now doit contenir un fuseau horaire")
    if user.status != "active":
        return {"allowed": False, "reason": "account_inactive", "period_end": None}
    if user.group_id is not None:
        group = db.get(Group, user.group_id)
        if group is None or group.status != "active":
            return {"allowed": False, "reason": "group_inactive", "period_end": None}

    # Recherche des exceptions actives pour l'utilisateur ou son groupe
    scopes = [AccessException.user_id == user.id]
    if user.group_id is not None:
        scopes.append(AccessException.group_id == user.group_id)
    current_exceptions = db.query(AccessException).filter(AccessException.status == "active", or_(*scopes)).all()
    active_exceptions = []
    for exception in current_exceptions:
        # Normalisation des timestamps en UTC si nécessaire
        starts = exception.valid_from if exception.valid_from.tzinfo else exception.valid_from.replace(tzinfo=timezone.utc)
        ends = exception.valid_until if exception.valid_until.tzinfo else exception.valid_until.replace(tzinfo=timezone.utc)
        if starts <= now < ends:
            active_exceptions.append((exception, ends))
    # Les exceptions deny ont priorité sur les exceptions allow
    if any(item.action == "deny" for item, _ in active_exceptions):
        return {"allowed": False, "reason": "temporary_exception_denied", "period_end": None}
    allow_exceptions = [ends for item, ends in active_exceptions if item.action == "allow"]
    if allow_exceptions:
        return {"allowed": True, "reason": "temporary_exception_allowed", "period_end": min(allow_exceptions).isoformat()}

    # Refus prudent tant que l'établissement n'a pas défini la politique du personnel.
    if user.user_type == "staff":
        return {"allowed": False, "reason": "staff_policy_not_configured", "period_end": None}
    if user.user_type != "student" or user.group_id is None:
        return {"allowed": False, "reason": "group_required", "period_end": None}
    # Recherche des créneaux horaires actifs pour le groupe de l'étudiant
    # Jointure avec Course, Group, Level, Program pour vérifier que tous sont actifs
    entries = db.query(TimetableEntry).join(Course, TimetableEntry.course_id == Course.id).join(Group, TimetableEntry.group_id == Group.id).join(Level, Group.level_id == Level.id).join(Program, Level.program_id == Program.id).filter(
        TimetableEntry.group_id == user.group_id,
        TimetableEntry.status == "active",
        Course.status == "active",
        Group.status == "active",
        Level.status == "active",
        Program.status == "active",
    ).all()
    # Vérification de chaque créneau pour trouver une correspondance avec l'heure actuelle
    for entry in entries:
        try:
            zone = ZoneInfo(entry.timezone_name or settings.app_timezone)
        except ZoneInfoNotFoundError:
            continue  # Ignorer les créneaux avec un fuseau invalide
        local_now = now.astimezone(zone)
        # Vérification de la période de validité du créneau
        if entry.valid_from and local_now.date() < entry.valid_from:
            continue
        if entry.valid_until and local_now.date() > entry.valid_until:
            continue
        # Vérification du jour: créneau ponctuel (specific_date) ou récurrent (weekday)
        if entry.specific_date:
            if entry.specific_date != local_now.date():
                continue
        elif entry.weekday != local_now.weekday():
            continue
        # Le créneau est strict : début inclus et fin exclue, sans marge.
        start = time.fromisoformat(entry.start_time)
        end = time.fromisoformat(entry.end_time)
        slot_start = datetime.combine(local_now.date(), start, tzinfo=zone)
        slot_end = datetime.combine(local_now.date(), end, tzinfo=zone)
        if slot_start <= local_now < slot_end:
            return {"allowed": True, "reason": "valid_timetable_slot", "period_end": slot_end.isoformat(), "course": entry.course.name if entry.course else None}
    return {"allowed": False, "reason": "outside_timetable", "period_end": None}
