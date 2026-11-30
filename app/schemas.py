"""Contrats d'entrée et de sortie de l'API, indépendants du fournisseur."""
from enum import Enum
from typing import Literal
from pydantic import BaseModel, Field

class Categorie(str, Enum):
    reseau = "reseau"
    materiel = "materiel"
    logiciel = "logiciel"
    acces_securite = "acces_securite"

class Statut(str, Enum):
    traite = "traite"
    revue_humaine = "revue_humaine"

class IncidentEntree(BaseModel):
    texte: str = Field(min_length=3, max_length=2000)

class IncidentSortie(BaseModel):
    categorie: Categorie | None
    gravite: int = Field(ge=1, le=5)
    statut: Statut
    raison: str
    mode: Literal["simule", "reel"]
    regle_appliquee: str | None = None

class QuestionEntree(BaseModel):
    question: str = Field(min_length=3, max_length=2000)

class ReponseRAG(BaseModel):
    reponse: str
    sources: list[str]
    suffisant: bool
    statut: Statut
    score_top1: float | None = None
    seuil: float | None = None
    sources_invalides: int = 0

class AgentEntree(BaseModel):
    demande: str = Field(min_length=3, max_length=2000)
    mode: Literal["simule", "reel"] | None = None

class AgentSortie(BaseModel):
    reponse: str
    appels: list[dict]
    tours: int
    abandon: bool
