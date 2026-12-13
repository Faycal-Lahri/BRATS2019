# Données, prétraitement et exports

## Patients prétraités du projet

Le catalogue interne expose uniquement les fichiers NPZ locaux trouvés dans le dossier configuré. L'inventaire vérifié pendant l'audit compte 335 patients et des splits disjoints de 234 entraînement, 50 validation et 51 test.

Un NPZ patient contient notamment :

| Clé | Forme / type | Signification |
|---|---|---|
| `images` | `(Z, 240, 240, 4)`, FP16 sur disque | Canaux T1, T1ce, T2, FLAIR, convertis en FP32 au chargement |
| `masks` | `(Z, 240, 240)`, uint8 | Labels de référence remappés `0–3`, si disponibles |
| `patient_id` | texte | Identifiant du patient |
| `z_start`, `z_end` | entiers | Bornes axiales du recadrage ; `z_end` est exclusif |
| `original_shape` | `(240, 240, 155)` | Forme spatiale du volume initial |

Le pipeline produit des coupes axiales `240 × 240`. Chaque modalité est normalisée séparément par Z-score sur les voxels non nuls ; le fond reste à zéro. Les labels de référence BraTS `0, 1, 2, 4` correspondent respectivement au fond, NCR/NET, œdème (ED) et tumeur rehaussée (ET), et sont remappés vers `0, 1, 2, 3`.

Les aperçus sont des PNG dérivés pour l'affichage, et non des données quantitatives à réutiliser pour l'inférence.

## Import NIfTI

L'import externe requiert les quatre fichiers `.nii` ou `.nii.gz` dans l'ordre T1, T1ce, T2, FLAIR. Une référence est facultative.

Les volumes doivent respecter la géométrie des données BraTS observée dans le projet : forme `(240, 240, 155)`, orientation d'axes NIfTI `LPS`, espacement de `(1, 1, 1)` mm et affines concordantes entre modalités et référence. Les valeurs doivent être finies et compatibles avec le pipeline. Une géométrie différente est refusée : le service ne réoriente pas, ne recale pas et ne rééchantillonne pas silencieusement les fichiers.

Les fichiers et leur taille cumulée sont bornés par les limites de l'API. Une extension `.nii` seule ne garantit pas qu'un fichier soit valide ; son contenu et sa géométrie sont contrôlés par le backend.

## Résultats

Les prédictions sont les indices `argmax` des quatre logits du modèle. Une métrique par patient n'est calculée que lorsqu'un masque de référence valide est disponible. Les sensibilités mathématiquement indéfinies sont exposées comme indisponibles (`null`), jamais converties en zéro.

- Pour un patient NPZ, le téléchargement est un NPZ qui contient le masque prédit restauré dans la forme originale et ses bornes de recadrage.
- Pour un import NIfTI, le masque est replacé dans la grille source et exporté en `.nii.gz` avec l'affine et l'en-tête de T1.

Les métriques globales de l'accueil sont les résultats expérimentaux déjà enregistrés pour l'ensemble de test commun. Elles ne représentent ni une prédiction sur le patient choisi ni une estimation clinique.
