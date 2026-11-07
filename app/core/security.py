"""
Fonctions de sécurité: hachage de mots de passe et gestion des rôles.

Utilise pwdlib avec Argon2 pour le hachage sécurisé des mots de passe.
"""
from pwdlib import PasswordHash
from sqlalchemy.orm import Session
from app.models.user import Role, User, UserRole

# Instance de PasswordHash avec les paramètres recommandés (Argon2)
passwords = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """
    Hache un mot de passe en clair avec Argon2.
    
    Le haché est stocké en base de données, jamais le mot de passe en clair.
    """
    return passwords.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    """
    Vérifie qu'un mot de passe en clair correspond au haché.
    
    Retourne False en cas d'erreur (timing attack protection).
    """
    try:
        return passwords.verify(password, hashed)
    except Exception:
        return False


def role_names(user: User) -> set[str]:
    """
    Retourne l'ensemble des noms de rôles d'un utilisateur.
    """
    return {link.role.name for link in user.roles if link.role}


def assign_role(db: Session, user: User, name: str):
    """
    Assigne un rôle à un utilisateur.
    
    Crée le rôle s'il n'existe pas, puis lie l'utilisateur au rôle.
    """
    role = db.query(Role).filter_by(name=name).first()
    if role is None:
        role = Role(name=name, description=name.capitalize())
        db.add(role)
        db.flush()
    db.add(UserRole(user_id=user.id, role_id=role.id))
