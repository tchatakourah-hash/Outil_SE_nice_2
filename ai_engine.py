"""
AI_ENGINE.PY - ALERTO
========================
Intégration IA via Google Gemini, TIER GRATUIT (comme pour ton dashboard
DASHBOARD-IA PAM TOGO) : aucune carte de crédit requise, juste un compte
Google.

PRÉREQUIS (une seule fois) :
  1. Va sur https://aistudio.google.com/apikey
  2. Connecte-toi avec un compte Google, clique "Create API key"
     (aucune carte bancaire demandée pour le tier gratuit)
  3. Copie la clé et définis-la comme variable d'environnement :
        - En local :        export GEMINI_API_KEY="ta_clé"
        - Sur Render :      onglet "Environment" -> ajouter GEMINI_API_KEY
     NE JAMAIS écrire la clé en clair dans le code ou la partager en chat.

Limites du tier gratuit à connaître : un nombre de requêtes par minute est
limité (largement suffisant pour un usage personnel de suivi hebdomadaire).
Si le quota est dépassé, ALERTO affiche un message clair au lieu de planter.

Si la clé n'est pas configurée, ALERTO continue de fonctionner normalement
(seuils + tendances) : seul le diagnostic IA est indisponible.
"""

import os
from google import genai

GEMINI_MODEL = "gemini-2.5-flash"


def _get_client():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return None
    return genai.Client(api_key=api_key)


def _call_gemini(prompt: str, system: str = "") -> tuple[bool, str]:
    """
    Appelle Gemini (tier gratuit). Retourne (succès: bool, texte_ou_erreur: str).
    """
    client = _get_client()
    if client is None:
        return False, (
            "Clé GEMINI_API_KEY non configurée. Crée une clé gratuite sur "
            "https://aistudio.google.com/apikey (aucune carte bancaire requise) "
            "et définis-la comme variable d'environnement — voir README.md."
        )
    try:
        full_prompt = f"{system}\n\n{prompt}" if system else prompt
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=full_prompt,
        )
        return True, (response.text or "").strip()
    except Exception as e:
        msg = str(e)
        if "429" in msg or "quota" in msg.lower() or "RESOURCE_EXHAUSTED" in msg:
            return False, (
                "Quota gratuit Gemini temporairement dépassé (limite de requêtes/minute). "
                "Réessaie dans une minute."
            )
        return False, f"Erreur lors de l'appel à Gemini : {e}"


SYSTEM_PROMPT = (
    "Tu es un assistant expert en Suivi-Évaluation de projets de développement "
    "au Togo/Afrique de l'Ouest. Tu analyses des indicateurs de projet et tu "
    "donnes des diagnostics courts et des recommandations concrètes, réalistes "
    "pour un contexte à ressources limitées. Réponds toujours en français, de "
    "façon concise (5-8 lignes maximum), sans jargon inutile."
)


def diagnose_indicator(result: dict) -> tuple[bool, str]:
    """
    Prend le dict retourné par data.evaluate_indicator() et demande à l'IA
    un diagnostic + une recommandation concrète.
    """
    prompt = f"""Voici un indicateur de suivi-évaluation :

- Nom : {result['name']}
- Valeur actuelle : {result['current']} {result['unit']}
- Cible : {result['target']} {result['unit']}
- Tendance récente : {result['trend_per_week']} {result['unit']}/semaine
- Statut : {result['status']}
- Jours estimés avant seuil critique : {result['days_to_critical']}

Donne :
1. Un diagnostic probable de la cause (1-2 phrases)
2. Une recommandation d'action concrète et réaliste pour un chef de projet
   sur le terrain au Togo (2-3 phrases, actions précises)."""
    return _call_gemini(prompt, system=SYSTEM_PROMPT)


def generate_donor_narrative(results: list) -> tuple[bool, str]:
    """
    Génère un paragraphe de synthèse narrative pour le rapport bailleur,
    à partir de la liste complète des indicateurs évalués.
    """
    lines = [
        f"- {r['name']} : {r['current']} {r['unit']} (cible {r['target']} {r['unit']}), "
        f"statut {r['status']}"
        for r in results
    ]
    prompt = (
        "Rédige un paragraphe de synthèse professionnel (style rapport bailleur "
        "PAM/USAID/GIZ, 6-10 lignes) résumant l'état d'avancement du projet à "
        "partir de ces indicateurs :\n\n" + "\n".join(lines) +
        "\n\nTon : factuel, professionnel, sans exagération. Mentionne les "
        "points positifs ET les points de vigilance."
    )
    return _call_gemini(prompt, system=SYSTEM_PROMPT)


def summarize_learning_log(entries: list) -> tuple[bool, str]:
    """
    Résume les leçons apprises enregistrées dans le carnet d'apprentissage,
    pour réutilisation sur un futur projet.
    """
    if not entries:
        return False, "Aucune entrée dans le carnet d'apprentissage pour l'instant."
    lines = [f"- [{e['date']}] {e['indicator']} : {e['note']}" for e in entries]
    prompt = (
        "Voici des notes de leçons apprises issues d'un carnet de suivi-évaluation "
        "terrain :\n\n" + "\n".join(lines) +
        "\n\nRésume en 5 points maximum les leçons réutilisables pour un futur "
        "projet similaire."
    )
    return _call_gemini(prompt, system=SYSTEM_PROMPT)
