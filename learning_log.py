"""
LEARNING_LOG.PY - ALERTO
==========================
Carnet d'apprentissage : à chaque alerte traitée, l'utilisateur note ce qui
a été fait et ce qui a été appris. Stocké localement en JSON (gratuit,
aucune base de données à installer).
"""

import json
import os
from datetime import date

LOG_FILE = os.path.join(os.path.dirname(__file__), "learning_log.json")


def load_entries() -> list:
    if not os.path.exists(LOG_FILE):
        return []
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def add_entry(indicator_name: str, decision: str, note: str):
    entries = load_entries()
    entries.append({
        "date": date.today().isoformat(),
        "indicator": indicator_name,
        "decision": decision,
        "note": note,
    })
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)
    return entries
