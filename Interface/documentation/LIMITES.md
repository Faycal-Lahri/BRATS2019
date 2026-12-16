# Limites et usage responsable

## Portée scientifique

NeuroSeg est un projet pédagogique appliqué à BraTS 2019, pas un dispositif médical. Une carte prédite ne constitue pas un diagnostic et ne doit pas être utilisée pour guider les soins.

Les métriques globales disponibles proviennent de l'évaluation expérimentale existante sur 51 patients communs du jeu de test. L'accuracy pixel peut être dominée par le fond ; elle doit être interprétée avec les métriques tumorales et les limites de l'expérience. Les performances affichées ne prédisent pas la performance sur un patient importé ni sur une autre cohorte.

L'application utilise des checkpoints existants en lecture seule. Elle n'entraîne pas les modèles, ne choisit pas de seuil clinique et ne réalise pas d'analyse de généralisation externe.

## Compatibilité des données

Les modèles attendent des volumes compatibles avec le pipeline d'entraînement. L'import NIfTI impose la géométrie BraTS attendue et refuse les données non alignées ; aucun recalage ou rééchantillonnage n'est fourni. Le succès du chargement d'un fichier ne prouve pas sa qualité clinique ni son acquisition correcte.

Les métriques patient sont indisponibles sans masque de référence valide. Une absence de valeur, par exemple une sensibilité indéfinie, reste indiquée comme indisponible plutôt que remplacée par zéro.

## Limites opérationnelles

- Le serveur est local, mono-utilisateur et sans authentification.
- La file d'inférence et les résultats sont en mémoire et perdus au redémarrage.
- Un seul worker exécute les inférences ; le déploiement multi-worker n'est pas pris en charge.
- Les uploads sont limités en taille et à la géométrie attendue ; le service ne conserve pas de registre durable des traitements.
- Le frontend de production et le service statique ne sont pas encore assemblés dans une configuration de déploiement.

Ne pas exposer l'API à un réseau ou à des données sensibles sans définir au préalable l'authentification, les contrôles d'accès, la conservation/suppression, la supervision et une revue de sécurité et de confidentialité.
