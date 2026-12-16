# Frontend NeuroSeg

## Technologies et exécution

Le frontend est une application React 19 et TypeScript construite avec Vite. Les dépendances sont verrouillées par `webapp/frontend/package-lock.json`.

```powershell
Set-Location webapp\frontend
npm ci
npm run dev
```

Le serveur de développement écoute sur `127.0.0.1:5173`. Il transmet les appels `/api/v1` au backend local `http://127.0.0.1:8000`, configuré dans `vite.config.ts`. Le backend doit donc être lancé dans un autre terminal. Les pages sont accessibles à `/` (accueil) et `/segmentation`.

## Pages

- **Accueil** : état de l'API, nombre de patients disponibles et comparaison des résultats expérimentaux existants. Les valeurs sont lues depuis les artefacts du dépôt ; le navigateur ne les recalcule pas.
- **Segmentation** : sélection d'un patient prétraité ou import des quatre modalités NIfTI, choix du CNN ou du U-Net, navigation dans les coupes, suivi de tâche, aperçu de la prédiction, métriques lorsqu'un masque de référence existe et téléchargement du résultat.

L'interface suit un style Apple épuré, avec une palette claire et une palette sombre activée selon la préférence système, une disposition responsive et des états de chargement/erreur explicites. Les animations respectent le réglage de réduction des mouvements. La génération du masque et les validations scientifiques restent du ressort du backend.

## Contrat client

`webapp/frontend/src/api/client.ts` centralise les appels, les erreurs HTTP, les limites d'upload côté navigateur et les URLs d'aperçu. Le préfixe par défaut est `/api/v1`. Il peut être remplacé au build par `VITE_API_BASE_URL` si l'interface et l'API sont servies sur des origines distinctes ; le backend doit alors autoriser l'origine frontend via `NEUROSEG_CORS_ORIGINS`.

Les limites côté navigateur améliorent le retour utilisateur, mais ne remplacent pas les validations obligatoires du backend. Le navigateur n'ouvre aucun chemin local de lui-même : seuls les fichiers explicitement sélectionnés par l'utilisateur sont envoyés.

## Build et limites de déploiement

```powershell
Set-Location webapp\frontend
npm run build
npm run preview
```

`npm run build` réalise le contrôle TypeScript puis produit les fichiers statiques dans `webapp/frontend/dist/`. Le backend FastAPI ne sert pas ces fichiers et le dépôt ne configure pas encore de déploiement de production ; `npm run preview` est un aperçu local du build, pas un serveur de production complet.

Aucun runner de tests unitaires frontend n'est configuré. Le parcours des deux pages et l'inférence ont été vérifiés dans un navigateur local ; les commandes backend et les résultats de validation figurent dans [06_TESTS.md](./06_TESTS.md).
