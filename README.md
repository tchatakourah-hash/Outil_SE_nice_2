# ALERTO — Dashboard SaaS (version Dash)

> Le GPS des projets. Il prévient avant la panne.

Dashboard complet : navbar + sidebar, KPI, jauge de santé du projet, carte
interactive, diagnostic IA, carnet d'apprentissage, rapport bailleur Word.
Thème sombre par défaut, bascule claire pour l'impression — navbar et
sidebar restent toujours sombres, seul le contenu bascule.

## Structure

```
alerto-dash/
├── config.py           # LE SEUL fichier à modifier pour changer de projet
├── data.py              # Génération de données + logique d'alerte par seuils
├── ai_engine.py          # Diagnostic IA via Google Gemini (tier gratuit)
├── learning_log.py      # Carnet d'apprentissage (stockage JSON local)
├── report_builder.py    # Génération du rapport bailleur Word (texte/tableau natifs)
├── app.py                # Application Dash complète (layout + callbacks)
├── assets/style.css      # Tout le design (chargé automatiquement par Dash)
├── requirements.txt
└── README.md
```

## Adapter à un nouveau projet

Ouvre `config.py` et modifie : nom du projet, indicateurs et seuils,
section `PROJECT_ABOUT` (contexte, objectifs, bénéficiaires...),
`MAP_LOCATIONS` (coordonnées de la zone d'intervention) et `DOCUMENTS`
(liens vers tes fichiers Google Drive/Dropbox). Rien d'autre à toucher —
navbar, sidebar, cartes, graphiques, carte et callbacks s'adaptent tout
seuls.

## Lancer en local

```bash
pip install -r requirements.txt
export GEMINI_API_KEY="ta_clé"        # optionnel — voir section IA
export ADMIN_PASSWORD="ton_mot_de_passe"  # optionnel — voir section accès
python app.py
```
Ouvre ensuite http://localhost:8050

## Activer l'IA (gratuite) — Google Gemini

1. Va sur https://aistudio.google.com/apikey, connecte-toi avec un compte
   Google, clique "Create API key" — aucune carte bancaire requise.
2. Définis `GEMINI_API_KEY` comme variable d'environnement (voir ci-dessus
   en local, ou dans les paramètres d'hébergement en ligne).

Sans clé configurée, le reste de l'app fonctionne normalement — les
boutons IA affichent juste un message explicatif au lieu d'un diagnostic.

⚠️ Le tier gratuit a une limite de requêtes par minute — largement
suffisant pour un usage personnel hebdomadaire.

## Contrôle d'accès

Définis `ADMIN_PASSWORD` pour restreindre Diagnostic IA, Carnet
d'apprentissage et Rapport bailleur au responsable du suivi — les
visiteurs du lien public ne voient que le dashboard en lecture seule
(Vue d'ensemble, Indicateurs, Alertes, À propos). Sans mot de passe
configuré, tout le monde voit tout (pratique en développement uniquement).

## Déployer en ligne (accès public, gratuit)

Dash n'est pas supporté par Streamlit Community Cloud — direction Render,
comme pour ton dashboard PAM :

1. Crée un nouveau dépôt GitHub (interface web), uploade tous les fichiers
   **y compris le dossier `assets/`** (sinon le design ne charge pas).
2. Sur Render.com → New Web Service → connecte le dépôt.
3. Commande de démarrage : `gunicorn app:server`
   (ajoute `gunicorn` à `requirements.txt` si besoin — voir ci-dessous)
4. Dans "Environment" → ajoute `GEMINI_API_KEY` et `ADMIN_PASSWORD`.
5. Le lien public généré est celui à partager.

⚠️ Comme pour toute offre gratuite, l'app se met en veille après un moment
d'inactivité (~30-60 secondes de réveil au premier visiteur).

## Prochaine étape

Les données sont encore simulées (`data.py` régénère un jeu de données à
chaque appel). La priorité suivante est de brancher une vraie saisie
persistante (formulaire + petite base de données), pour que le dashboard
reflète l'historique réel du projet plutôt qu'une démonstration.
