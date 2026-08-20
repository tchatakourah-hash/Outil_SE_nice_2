"""
CONFIG.PY - ALERTO
====================
Fichier UNIQUE à modifier pour adapter ALERTO à n'importe quel projet.
Rien d'autre dans le code n'a besoin d'être touché quand tu changes de projet.
"""

PROJECT_NAME = "Projet Agricole Pilote"
PROJECT_TAGLINE = "Sécurisation des semences et intrants — région Démo"
PROJECT_OWNER = "Nom du Chef de Projet"
ACCENT_COLOR = "#4A90E2"  # couleur d'accent (bleu, cohérent avec assets/style.css)

# ---------------------------------------------------------------------------
# INDICATEURS DE SUIVI
# ---------------------------------------------------------------------------
# - critical_type : "floor" (danger si ça DESCEND sous critical_level)
#                    "ceiling" (danger si ça MONTE au-dessus de critical_level)
INDICATORS = [
    {
        "id": "stock_semences",
        "name": "Stock de semences disponible",
        "unit": "kg",
        "target": 5000,
        "direction": "down",
        "critical_type": "floor",
        "critical_level": 1000,
    },
    {
        "id": "taux_distribution",
        "name": "Taux de distribution aux bénéficiaires",
        "unit": "%",
        "target": 100,
        "direction": "up",
        "critical_type": "floor",
        "critical_level": 60,
    },
    {
        "id": "budget_consomme",
        "name": "Budget consommé",
        "unit": "%",
        "target": 100,
        "direction": "up",
        "critical_type": "ceiling",
        "critical_level": 95,
    },
    {
        "id": "delai_livraison",
        "name": "Délai moyen de livraison intrants",
        "unit": "jours",
        "target": 7,
        "direction": "down",
        "critical_type": "ceiling",
        "critical_level": 21,
    },
    {
        "id": "beneficiaires_actifs",
        "name": "Bénéficiaires actifs suivis",
        "unit": "personnes",
        "target": 500,
        "direction": "up",
        "critical_type": "floor",
        "critical_level": 250,
    },
]

ALERT_TREND_WINDOW = 3

# ---------------------------------------------------------------------------
# À PROPOS DU PROJET (onglet "ℹ️ À propos")
# ---------------------------------------------------------------------------
PROJECT_ABOUT = {
    "context": (
        "Décris ici le contexte et la justification du projet : quel problème "
        "il adresse, pourquoi il est nécessaire, depuis quand il existe."
    ),
    "general_objective": (
        "L'objectif général du projet en une ou deux phrases."
    ),
    "specific_objectives": [
        "Premier objectif spécifique.",
        "Deuxième objectif spécifique.",
        "Troisième objectif spécifique.",
    ],
    "beneficiaries": (
        "Décris les bénéficiaires cibles : qui, combien, quels critères de ciblage."
    ),
    "partners": "PAM, USAID, GIZ, ou autres partenaires/bailleurs du projet.",
    "duration": "Janvier 2026 — Décembre 2027",
    "methodology": (
        "Décris comment les données sont collectées (KoboCollect, enquêtes "
        "terrain, rapports partenaires...) et à quelle fréquence."
    ),
}

# Carte de la zone d'intervention (Plotly + fond OpenStreetMap, gratuit, sans clé API)
MAP_LOCATIONS = [
    {"name": "Localité A", "lat": 10.686, "lon": 1.171, "description": "Site principal du projet"},
    {"name": "Localité B", "lat": 10.930, "lon": 0.190, "description": "Zone de distribution secondaire"},
    {"name": "Localité C", "lat": 10.360, "lon": 0.490, "description": "Point de collecte des données"},
]

# Documents téléchargeables (liens externes Google Drive/Dropbox — jamais perdus,
# contrairement à un stockage sur le serveur gratuit qui est effacé aux redéploiements)
DOCUMENTS = [
    {"title": "Cadre logique du projet", "url": "https://drive.google.com/REMPLACER_PAR_TON_LIEN"},
    {"title": "Note conceptuelle", "url": "https://drive.google.com/REMPLACER_PAR_TON_LIEN"},
]
