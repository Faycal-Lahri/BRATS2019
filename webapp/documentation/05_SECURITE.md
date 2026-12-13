# Sécurité et limites de l'application

## Frontière de confiance

L'application est conçue pour un usage local mono-utilisateur. Le navigateur n'accède pas au système de fichiers du projet, aux checkpoints ni aux fichiers de données. FastAPI constitue la seule frontière entre l'interface et les ressources locales.

## Validation des fichiers et des entrées

- Les patients internes sont sélectionnés par identifiant depuis le catalogue des `.npz` disponibles ; le chemin est construit côté serveur et vérifié pour rester dans le dossier autorisé.
- Le client ne peut pas fournir un chemin de checkpoint ni choisir un modèle par chemin. Les valeurs de modèle sont une liste fermée (`cnn_2d`, `unet_2d`).
- Pour les entrées NIfTI, les quatre modalités sont obligatoires et un masque de référence est optionnel. Le serveur lit les données en mémoire, vérifie les tailles de fichier et le corps multipart complet avant traitement.
- Ni extension ni nom de fichier ne sont considérés comme preuve de validité. Le cœur métier vérifie le format, la forme, l'orientation, l'espacement, les affines, les valeurs finies et les labels admis.
- Les données incompatibles sont refusées. L'application n'effectue pas de recalage ou de rééchantillonnage silencieux.
- Les limites configurables sont positives et ont des valeurs par défaut de 64 Mio par fichier, 256 Mio par requête et deux tâches conservées.

## Chemins, fichiers temporaires et secrets

Les ressources par défaut sont dérivées de `config/config.yaml` à la racine du dépôt. Les overrides documentés sont lus depuis l'environnement du processus ; les chemins relatifs sont résolus depuis la racine du projet. Les valeurs de `.env` ne sont pas commitées. Utiliser uniquement `backend/.env.example` comme modèle sans valeurs privées.

Les uploads sont gardés temporairement en mémoire et ne sont pas ajoutés au catalogue ni conservés comme archives permanentes. Les prévisualisations et résultats sont associés à des tâches en mémoire, bornées et limitées à la durée de vie du processus. Les volumes IRM et les masques ne doivent pas être publiés, ajoutés aux captures ou envoyés à des services externes.

Les messages destinés au navigateur ne doivent pas révéler les chemins locaux ou les traces Python. Les erreurs internes d'inférence sont consignées dans les journaux locaux. Les données MRI ne doivent pas être écrites dans les journaux.

## Réseau et déploiement

- En développement, Vite et FastAPI écoutent uniquement sur `127.0.0.1`.
- CORS n'autorise que les origines configurées ; ne pas utiliser `*` pour une instance exposée.
- La file de travaux est locale, en mémoire, et n'est pas conçue pour plusieurs workers ou plusieurs utilisateurs.
- Aucun mécanisme d'authentification, d'autorisation, de chiffrement de stockage ou d'audit multi-utilisateur n'est fourni.
- Ne pas exposer l'application à un réseau public ou non fiable sans conception de sécurité supplémentaire, authentification, isolation par utilisateur et politique de conservation.

## Limites scientifiques

NeuroSeg est un prototype académique de visualisation et d'inférence sur BraTS 2019. Les métriques décrivent des résultats expérimentaux existants ; elles ne prouvent pas la généralisation sur d'autres établissements ou populations. L'application n'est pas un dispositif médical, ne doit pas servir au diagnostic et ne remplace pas l'avis d'un professionnel de santé.
