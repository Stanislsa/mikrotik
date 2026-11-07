"""
Schéma de base pour les modèles ORM.
"""
from pydantic import BaseModel, ConfigDict


class ORMModel(BaseModel):
    """
    Classe de base pour les modèles qui peuvent être créés depuis des objets ORM.
    """
    model_config = ConfigDict(from_attributes=True)
