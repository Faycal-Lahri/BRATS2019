# Tests et validations

## Commandes reproductibles

Depuis la racine du dépôt, avec les dépendances installées dans `webapp\streamlit_legacy\.venv` :

```powershell
webapp\streamlit_legacy\.venv\Scripts\python.exe -m unittest discover -s webapp\streamlit_legacy\tests -v
webapp\streamlit_legacy\.venv\Scripts\python.exe -m unittest discover -s webapp\backend\tests -v
webapp\streamlit_legacy\.venv\Scripts\python.exe -m compileall webapp\backend\app webapp\streamlit_legacy\core
webapp\streamlit_legacy\.venv\Scripts\python.exe -m pip check
```

Pour contrôler le frontend :

```powershell
Set-Location webapp\frontend
npm run build
```

Le script `build` exécute TypeScript (`tsc -b`) puis le build Vite. Aucun script de tests unitaires frontend n'est actuellement défini.

## Couverture backend

Les tests du cœur métier couvrent le prétraitement, les labels, les métriques, le chargement des modèles et les exports. Les tests FastAPI utilisent un catalogue temporaire et un modèle factice pour vérifier les routes de catalogue et de comparaison, les erreurs d'identifiant, la limite de requête, les transitions d'une tâche, les métriques, les aperçus et les téléchargements. Un test utilise un NIfTI synthétique pour vérifier validation et export sans modèle réel.

## Vérifications d'intégration réalisées après la réorganisation

- Tests du cœur métier Streamlit : **9 réussis**.
- Tests FastAPI : **6 réussis**.
- `compileall` pour le backend et le cœur métier : réussi.
- `pip check` : aucune dépendance manquante ou incompatible.
- `npm run build` : TypeScript et Vite réussis.
- API locale : `GET /api/v1/health` retourne `200`, avec le catalogue patient disponible. Frontend Vite : `GET /` retourne `200`.
- Inférence réelle U-Net sur un patient NPZ local : état `succeeded`, progression `1.0`, masque de référence détecté et dix métriques calculées. Les images du patient ne sont pas incluses dans les captures du README.
- Inférence de l'interface et capture du masque superposé : exécutées avec des volumes NIfTI synthétiques non cliniques afin de ne pas publier de coupe patient.
