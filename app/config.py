"""Configuration lue depuis l'environnement et le fichier .env."""
import os
from dotenv import load_dotenv

load_dotenv()
MODE = os.getenv("FIXIT_MODE", "simule").lower()
CLE_GROQ = os.getenv("GROQ_API_KEY", "")
MODELE_TEXTE = os.getenv("MODELE_TEXTE", "qwen/qwen3.8-27b")
MODELE_WHISPER = os.getenv("MODELE_WHISPER", "whisper-large-v3-turbo")
MODELE_EMBEDDING = os.getenv("MODELE_EMBEDDING", "minilm")
DATE_FIXE = "2026-11-15"
