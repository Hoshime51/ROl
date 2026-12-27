"""Configuración central de Valdeluz."""

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
SAVES_DIR = os.path.join(BASE_DIR, "saves")

# Mistral API
MISTRAL_API_KEY_FILE = os.path.join(BASE_DIR, "clave.txt")
MISTRAL_API_URL = "https://api.mistral.ai/v1/chat/completions"
MISTRAL_MODEL = "mistral-small-latest"

# Juego
SAVE_DIR = SAVES_DIR
os.makedirs(SAVES_DIR, exist_ok=True)


def get_mistral_api_key():
    """Lee la clave de API desde clave.txt (fuera de archivos compartidos)."""
    try:
        with open(MISTRAL_API_KEY_FILE, "r") as f:
            return f.read().strip()
    except FileNotFoundError:
        return None
