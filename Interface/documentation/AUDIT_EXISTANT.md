# Audit de l'existant NeuroSeg

> **Document historique** : cet audit décrit l'état du dépôt avant le regroupement de l'application dans `webapp/`. Les chemins `application/`, `backend/`, `frontend/` et `documentation/` ci-dessous correspondent aux emplacements de cette inspection initiale, pas à l'arborescence courante.

**Date de l'audit :** 12 décembre 2026
**Dépôt :** `Faycal-Lahri/BRATS2019`
**Branche observée :** `main`, en avance/retard nul par rapport à `origin/main` au début de l'audit.

## 1. Périmètre et précautions

Cet audit est une lecture de l'état local du dépôt et des artefacts disponibles. Aucun volume, fichier patient, checkpoint ou résultat n'a été modifié. Aucun modèle n'a été entraîné. Les changements préexistants du worktree sont conservés sans nettoyage ni réinitialisation.

Le worktree était déjà très modifié au début de l'audit : interface Streamlit et configuration non suivies, README et rapport modifiés, notebooks renommés/remplacés, résultats ajoutés, checkpoint CNN modifié et checkpoint U-Net non suivi. Ces éléments ne sont pas assimilés à des changements de cette migration.

## 2. Structure et état du projet

- `application/` contient le prototype Streamlit existant et ses modules métier.
- `interface/app.py` et plusieurs modules sous `src/` restent des points de départ/squelettes ; le code réellement opérationnel se trouve dans `application/`.
- Les notebooks actifs sont numérotés de `00` à `07`, mais plusieurs suppressions et ajouts correspondants sont encore non commités. Le dossier `archive/` annoncé par le README n'est pas présent dans l'arborescence observée.
- Aucun dossier `frontend/`, `backend/` ou `documentation/` n'existait avant la création du présent audit. Il n'y avait pas non plus de `package.json`.
- Node.js `v22.20.0` et npm `11.6.2` sont disponibles. Dans l'environnement Python de l'application, FastAPI, Pydantic et HTTPX ne sont pas installés ; Uvicorn, TensorFlow et Nibabel le sont.
- Le `requirements.txt` racine est un placeholder. `application/requirements.txt` décrit les dépendances Streamlit existantes et épingle TensorFlow `2.21.0` et NumPy `2.1.3`.

## 3. Données et contrat de prétraitement

### Inventaire vérifié

- Les données brutes locales sont sous `Data_Brats/MICCAI_BraTS_2019_Data_Training/`, réparties en `HGG` (259 patients) et `LGG` (76 patients). `archive.zip` est également présent. Ces données ne sont pas suivies par Git.
- Le dossier local `BRATS2019_Project/processed_data/patients/` contient 335 archives NPZ.
- Les fichiers CSV de séparation contiennent 234 patients d'entraînement, 50 de validation et 51 de test. Les trois ensembles sont disjoints et couvrent exactement 335 patients.
- Un NPZ échantillon contient `images` de forme `(135, 240, 240, 4)` en `float16`, `masks` de forme `(135, 240, 240)` en `uint8`, ainsi que `patient_id`, `z_start`, `z_end` et `original_shape`.

### Pipeline utilisé pour les modèles

1. Les canaux sont ordonnés **T1, T1ce, T2, FLAIR**.
2. Les volumes bruts attendus ont la forme `(240, 240, 155)`.
3. Chaque modalité est normalisée séparément par Z-score sur les voxels non nuls ; le fond reste à zéro. Un volume entièrement nul ou d'écart-type nul est refusé.
4. Les coupes utiles sont détectées sur l'union des voxels non nuls des quatre modalités ; une marge d'une coupe est appliquée aux deux extrémités, dans les limites du volume.
5. L'axe axial est déplacé pour produire les images `(Z, 240, 240, 4)` et les masques `(Z, 240, 240)`.
6. Les labels de référence BraTS `0, 1, 2, 4` deviennent `0, 1, 2, 3` (fond, NCR/NET, œdème, ET).

Les NPZ internes sont enregistrés en FP16 pour les images. Leur conversion en FP32 au chargement est cohérente avec l'entrée des modèles. Les modules métier de `application/core/preprocessing.py` réimplémentent le prétraitement et valident formes, valeurs finies, labels et métadonnées de recadrage.

### Limite d'orientation importante

Les en-têtes des 335 volumes T1 bruts ont été lus sans charger les intensités : ils ont tous la forme `(240, 240, 155)`, un espacement `(1, 1, 1)` mm et les codes d'axes NIfTI `LPS`. Le chargeur NIfTI du pipeline vérifie actuellement l'égalité des dimensions et des affines entre modalités ; le prétraitement suppose ensuite que l'axe 2 est l'axe axial attendu. Il ne réoriente ni ne recale les volumes et ne confirme pas que l'orientation physique correspond à celle des données d'entraînement. Pour l'import, il faut au minimum refuser les volumes dont l'orientation/espacement ne correspond pas à cette géométrie BraTS et vérifier l'alignement mutuel des quatre modalités et du masque.

Le prototype accepte aussi des NPZ prétraités et quatre volumes NPY. NPY ne porte pas d'affine ni de métadonnées NIfTI et ne permet pas de vérifier la géométrie physique. Ces formats dépassent le besoin d'import NIfTI de la nouvelle interface et ne doivent pas être exposés implicitement comme des voies d'entrée équivalentes.

## 4. Modèles et artefacts existants

| Modèle | Entrée | Sortie | Paramètres | Fichier observé |
|---|---|---|---:|---|
| CNN 2D | `(None, 240, 240, 4)` | logits `(None, 240, 240, 4)` | 44 484 | `checkpoints/cnn/best_cnn.keras` |
| U-Net 2D | `(None, 240, 240, 4)` | logits `(None, 240, 240, 4)` | 1 945 716 | `checkpoints/unet/best_unet.keras` |

Le CNN emploie deux niveaux convolution/pooling puis un sur-échantillonnage par convolutions transposées, sans connexions de saut. Le U-Net possède quatre niveaux encodeur-décodeur avec connexions de saut et un bottleneck. Les sorties sont des logits ; la classe pixel est obtenue par `argmax` sur le dernier axe.

Les deux checkpoints existent localement et ont été chargés en lecture seule lors des travaux précédents. Les journaux d'entraînement disponibles montrent cinq époques exécutées pour chacun. Le checkpoint CNN est **déjà modifié** dans le worktree ; le checkpoint U-Net est **non suivi**. Il ne faut ni les réécrire, ni les entraîner, ni les ajouter à un commit par inadvertance.

## 5. Résultats expérimentaux

Les CSV et le rapport JSON de comparaison concordent. Les résultats portent sur les 51 patients de test communs, évalués par patient. Les moyennes globales disponibles sont :

| Métrique | CNN 2D | U-Net 2D |
|---|---:|---:|
| Accuracy | 0,9938 | 0,9956 |
| Dice WT | 0,6822 | 0,8410 |
| Dice TC | 0,5431 | 0,7034 |
| Dice ET | 0,4548 | 0,6419 |
| IoU WT | 0,5490 | 0,7467 |
| IoU TC | 0,4155 | 0,6050 |
| IoU ET | 0,3456 | 0,5410 |
| Sensibilité WT | 0,5672 | 0,8310 |
| Sensibilité TC | 0,4776 | 0,6981 |
| Sensibilité ET | 0,4128 | 0,7457 |

La sensibilité ET n'est pas définie pour six patients dans les deux exports patient-par-patient ; les moyennes doivent donc exclure les valeurs manquantes/non finies et signaler ce dénominateur. L'accuracy est dominée par le fond, généralement majoritaire, et ne doit pas être présentée comme une mesure suffisante de la qualité tumorale. Ces valeurs décrivent uniquement l'évaluation existante sur le test BraTS, pas une performance clinique ni une prédiction sur des données importées.

## 6. Application Streamlit réutilisable

`application/` contient actuellement quatre pages : tableau de bord, segmentation, comparaison et à propos. Les modules métier déjà disponibles couvrent :

- lecture et validation des patients NPZ, des volumes NIfTI et NPY ;
- normalisation, recadrage axial et remappage des labels ;
- chargement en cache des checkpoints et inférence par lots de coupes ;
- métriques patient, restauration du masque dans le volume d'origine et export ;
- lecture des fichiers de résultats et affichage des métriques.

Les exports NIfTI du prototype réutilisent l'affine et l'en-tête disponibles ; les résultats NPZ/NPY sont exportés en NPZ. Le prototype n'a pas d'API HTTP, de contrat JSON versionné, de file de tâches, de contrôle de taille de requête documenté ni de tests d'intégration API. Les tests existants sont des tests `unittest` du cœur métier ; ils ne couvrent pas l'interface d'une nouvelle application web.

Le code métier existant constitue le point de départ à réutiliser, mais les traitements qui touchent à l'orientation, aux uploads, aux erreurs et à la durée d'inférence devront être validés dans le contexte backend avant d'être déclarés opérationnels.

## 7. Sécurité, fiabilité et exploitation

- Les données médicales, archives brutes et checkpoints doivent rester locaux ; aucune transmission à un service externe n'est nécessaire.
- Le backend doit borner la taille des requêtes et des fichiers, valider le nombre/type de fichiers, les dimensions, les valeurs finies et les labels, et ne jamais utiliser un nom fourni par l'utilisateur comme chemin de destination.
- Un nom de fichier ou une extension seuls ne valident pas un volume NIfTI. Les quatre modalités doivent partager une grille compatible ; l'orientation doit être contrôlée ou les données refusées. Aucun recalage/rééchantillonnage approximatif ne doit être ajouté en silence.
- Les fichiers d'entrée et sorties temporaires doivent être nettoyés explicitement après traitement ou échec. Les erreurs doivent être explicites sans exposer de chemins locaux inutiles ni produire une réponse de succès fictive.
- L'inférence CPU par plusieurs dizaines/centaines de coupes peut être longue. Le contrat backend devrait retourner un identifiant de tâche et permettre de consulter son état, plutôt que bloquer la requête HTTP jusqu'à la fin.
- Le service de développement doit écouter uniquement sur la boucle locale par défaut. CORS doit être limité aux origines de développement nécessaires ; les variables d'environnement doivent être ignorées par Git.
- Les chemins de modèle doivent venir de la configuration du serveur et d'identifiants de modèle autorisés, jamais d'un chemin arbitraire fourni par le navigateur.

## 8. Documentation et hygiène Git

Le README racine contient des informations désormais obsolètes : il présente encore l'entraînement U-Net et la comparaison comme restant à exécuter, décrit le `requirements.txt` racine placeholder comme environnement principal et annonce `archive/` alors que ce dossier manque. `application/README.md` documente le prototype Streamlit mais ne peut pas remplacer les instructions de la nouvelle stack.

Le `.gitignore` ignore les données brutes et prétraitées, mais ne couvre pas encore explicitement les fichiers `.env`, les environnements virtuels backend, `node_modules` ou les sorties temporaires de la nouvelle stack. Le checkpoint `.keras` CNN est suivi et modifié ; le checkpoint U-Net ainsi que les résultats expérimentaux sont non suivis. La publication devra être sélective et vérifiée fichier par fichier, sans stage global.

## 9. Décisions pour la migration

1. Conserver intégralement `application/` et l'entrée Streamlit ; la nouvelle application sera séparée sous `backend/` et `frontend/`.
2. Charger les deux checkpoints existants en lecture seule depuis la configuration locale ; ne prévoir aucun entraînement depuis l'interface.
3. Fournir deux pages React : accueil avec les métriques existantes et limites scientifiques, puis segmentation avec sélection de patient/modèle, affichage des modalités et résultat, progression et export.
4. Versionner le contrat HTTP sous `/api/v1/`. L'inférence sera une tâche suivie par identifiant avec état/progression et erreurs explicites.
5. Réutiliser le code métier quand son contrat est compatible, sans créer une seconde normalisation concurrente. La migration doit tester les formes, le recadrage et les labels.
6. N'activer l'upload NIfTI qu'après validation complète de quatre modalités, de la grille/orientation, des limites de taille, du nettoyage des fichiers et du parcours exporté. Tant que ces contrôles ne sont pas démontrés, l'interface doit indiquer clairement que l'import externe est en validation et ne pas le présenter comme fonctionnel.
7. Ajouter des tests backend ciblés pour les entrées valides/invalides, les transitions de tâche, les erreurs, les résultats et les limites d'upload ; ajouter des tests frontend pour la navigation et les états de chargement/erreur.
8. Compléter les documents techniques demandés et remplacer le README racine par des instructions d'installation, configuration, lancement, validation et limites. Ne pas publier de données, de checkpoints ou de fichiers volumineux par défaut.

**Conclusion :** le pipeline d'entraînement et les artefacts permettent de créer une interface de démonstration à partir des modèles existants. Le principal point de blocage pour un import NIfTI public est la preuve de compatibilité d'orientation physique avec les données d'entraînement, puis l'encadrement des fichiers et la validation de bout en bout. L'application locale sur patients prétraités est le parcours le plus sûr pour démarrer.
