"""
DATA.PY - ALERTO
==================
Génère des données HEBDOMADAIRES simulées pour chaque indicateur défini
dans config.py, et calcule les alertes par règles simples (sans IA/LLM).

Pour brancher de vraies données plus tard : remplacer generate_simulated_data()
par une fonction qui lit un fichier Excel/CSV ou une base de données -
la structure retournée (liste de dicts date/value) doit rester identique.
"""

import random
from datetime import date, timedelta
from config import INDICATORS, ALERT_TREND_WINDOW

random.seed(42)  # reproductibilité de la démo


def generate_simulated_data(weeks: int = 10):
    """
    Retourne un dict : { indicator_id: [ {"date": date, "value": float}, ... ] }
    Simule une évolution réaliste avec une légère dérive négative sur 1-2
    indicateurs pour illustrer le déclenchement d'alertes dans la démo.
    """
    today = date.today()
    all_data = {}

    for i, ind in enumerate(INDICATORS):
        series = []
        # Point de départ : on démarre à mi-chemin entre le seuil critique et la cible
        value = (ind["critical_level"] + ind["target"]) / 2

        # Pour la démo, on force 2 indicateurs à dériver vers leur seuil critique
        force_alert = ind["id"] in ("stock_semences", "delai_livraison")
        # "worsening_sign" : +1 si dériver vers le critique = MONTER (ceiling),
        #                    -1 si dériver vers le critique = DESCENDRE (floor)
        worsening_sign = 1 if ind["critical_type"] == "ceiling" else -1

        for w in range(weeks):
            wk_date = today - timedelta(weeks=(weeks - w))
            noise = random.uniform(-0.03, 0.03) * ind["target"]

            if force_alert:
                value += worsening_sign * ind["target"] * 0.035  # dérive continue vers le seuil
            else:
                value += -worsening_sign * ind["target"] * 0.02  # évolution plutôt favorable

            value = max(0, value + noise)
            series.append({"date": wk_date, "value": round(value, 1)})

        all_data[ind["id"]] = series

    return all_data


def compute_trend(series: list, window: int = ALERT_TREND_WINDOW):
    """
    Regarde les 'window' derniers points : renvoie la pente moyenne
    (positive = ça monte, négative = ça descend).
    """
    recent = series[-window:]
    if len(recent) < 2:
        return 0
    diffs = [recent[i]["value"] - recent[i - 1]["value"] for i in range(1, len(recent))]
    return sum(diffs) / len(diffs)


def estimate_days_to_critical(current_value, critical_level, trend_per_week, critical_type):
    """
    Extrapolation linéaire simple : dans combien de jours on atteint le seuil
    critique si la tendance actuelle continue. Retourne None si pas de risque
    détecté (tendance stable ou favorable).
    """
    if trend_per_week == 0:
        return None

    if critical_type == "floor" and trend_per_week < 0 and current_value > critical_level:
        # ça descend vers un plancher qui n'est pas encore atteint
        weeks_left = (current_value - critical_level) / abs(trend_per_week)
    elif critical_type == "ceiling" and trend_per_week > 0 and current_value < critical_level:
        # ça monte vers un plafond qui n'est pas encore atteint
        weeks_left = (critical_level - current_value) / trend_per_week
    else:
        return None

    if weeks_left <= 0:
        return 0
    return round(weeks_left * 7)


def evaluate_indicator(ind, series):
    """
    Retourne un dict complet prêt pour l'affichage :
    valeur actuelle, écart à la cible, statut, alerte, jours avant seuil critique.
    """
    current = series[-1]["value"]
    trend = compute_trend(series)
    critical_type = ind["critical_type"]
    days_left = estimate_days_to_critical(current, ind["critical_level"], trend, critical_type)

    # Seuil déjà franchi ?
    if critical_type == "floor":
        already_critical = current <= ind["critical_level"]
    else:  # ceiling
        already_critical = current >= ind["critical_level"]

    if already_critical:
        status = "critique"
    elif days_left is not None:
        status = "attention"
    else:
        status = "ok"

    return {
        "id": ind["id"],
        "name": ind["name"],
        "unit": ind["unit"],
        "target": ind["target"],
        "current": current,
        "trend_per_week": round(trend, 2),
        "status": status,
        "days_to_critical": days_left,
        "series": series,
    }
