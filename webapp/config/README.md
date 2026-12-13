# Configuration NeuroSeg

La configuration de l'application Web reste séparée de la configuration de recherche :

- `webapp/.streamlit/config.toml` règle uniquement l'apparence de l'ancienne interface Streamlit.
- `webapp/backend/.env.example` documente les variables d'environnement propres à l'API. Copier ce modèle vers `.env` si des overrides sont nécessaires.
- `webapp/backend/app/settings.py` valide les limites, les origines CORS et assemble la configuration runtime.
- `config/config.yaml` à la racine reste la configuration canonique du projet de recherche. Elle fournit au backend les chemins par défaut vers les données prétraitées, les checkpoints et les résultats. Elle n'est pas déplacée car les notebooks et scripts de recherche l'utilisent aussi.

Les chemins d'override sont résolus à partir de la racine du dépôt lorsqu'ils sont relatifs. Ne pas enregistrer de chemins personnels ni de secrets dans Git.
