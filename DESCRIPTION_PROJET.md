# FaceMatch - Description du projet et choix techniques

## Description du projet

FaceMatch est une application de filtrage de bibliothèques d'images fondée sur la reconnaissance faciale. Elle permet de rechercher des personnes dans un ensemble d'images à partir d'une ou plusieurs photographies de référence.

L'utilisateur peut :

- créer et gérer des dossiers de photographies ;
- ajouter ou supprimer des images ;
- fournir une ou plusieurs images de référence ;
- rechercher les images contenant les personnes recherchées ;
- utiliser un mode d'intersection ou d'union lorsque plusieurs personnes sont recherchées.

Le mode **union** rassemble les images correspondant à au moins une des références. Le mode **intersection** conserve uniquement les images contenant les personnes correspondant à toutes les références sélectionnées.

Le projet est composé de trois parties principales :

1. une interface utilisateur développée avec Streamlit ;
2. une API REST développée avec FastAPI ;
3. un moteur de traitement fondé sur la détection faciale, les vecteurs de caractéristiques et Qdrant.

## Fonctionnement général

1. Les images sont chargées depuis un dossier ou importées depuis l'interface.
2. Le détecteur YuNet localise les visages présents dans chaque image.
3. Les visages sont alignés à partir des repères des yeux, puis normalisés.
4. Le modèle FaceNet transforme chaque visage en un vecteur numérique de 128 valeurs appelé _embedding_.
5. Les embeddings sont normalisés et enregistrés dans une collection Qdrant associée au dossier.
6. Les visages similaires sont regroupés à l'aide d'un algorithme de clustering.
7. Une image de référence produit un vecteur de recherche qui est comparé aux vecteurs stockés.
8. Les résultats sont filtrés, regroupés par personne, puis affichés dans l'interface selon le mode union ou intersection.

## Architecture technique

Le projet suit une séparation des responsabilités :

- `src/facematch/ui/` contient l'interface Streamlit ;
- `src/facematch/api/` expose les opérations à travers FastAPI ;
- `src/facematch/domain/` contient la logique métier de filtrage, de regroupement et de gestion des dossiers ;
- `src/facematch/infrastructure/` centralise l'intégration avec Qdrant ;
- `models/` contient les modèles ONNX utilisés pour la détection et la reconnaissance ;
- `data/` contient les jeux de données, les échantillons et les images importées.

Cette organisation facilite l'évolution indépendante de l'interface, des endpoints et du moteur de reconnaissance.

## Choix techniques

### Python 3.13

Python a été choisi pour son écosystème de traitement d'images, de calcul scientifique et d'intelligence artificielle. La gestion du projet est réalisée avec **uv**, qui fournit l'environnement virtuel et la résolution des dépendances.

### FastAPI

FastAPI constitue la couche API du projet. Il permet d'exposer les opérations de création, d'ajout, de suppression et de filtrage sous forme d'endpoints REST, avec des schémas de données validés par Pydantic.

### Streamlit

Streamlit a été retenu pour offrir rapidement une interface web interactive, adaptée à la démonstration et à l'utilisation du moteur de filtrage. L'interface prend en charge l'import des images, la navigation dans les dossiers, le choix du mode de filtrage et l'affichage des résultats.

### OpenCV

OpenCV est utilisé pour :

- lire les images ;
- redimensionner les photographies ;
- ajouter une marge autour des visages ;
- détecter les visages avec YuNet ;
- aligner les visages à partir de leurs points caractéristiques ;
- extraire et préparer les zones faciales.

Les images sont traitées avec une taille maximale de 1024 pixels afin de limiter les coûts de calcul tout en conservant une résolution suffisante pour la reconnaissance.

### YuNet

Le modèle **YuNet** au format ONNX assure la détection des visages. Ce modèle est adapté à une exécution locale et renvoie les boîtes englobantes ainsi que cinq repères faciaux, notamment la position des yeux. Ces informations permettent d'effectuer un alignement simple avant la reconnaissance.

### FaceNet

Le modèle **faceNet.onnx** génère les représentations numériques des visages. Chaque visage est redimensionné en 160 × 160 pixels, converti dans l'espace RGB et normalisé avant l'inférence. Le vecteur obtenu comprend 128 valeurs.

ONNX Runtime exécute le modèle localement avec le fournisseur CPU. Ce choix évite toute dépendance obligatoire à un service externe ou à un accélérateur GPU pour les tests et le fonctionnement courant.

### Recherche vectorielle avec Qdrant

Les embeddings sont enregistrés dans Qdrant sous forme de points vectoriels. Chaque dossier dispose de sa propre collection, nommée `faces_<nom_du_dossier>`.

Qdrant a été choisi pour :

- rechercher rapidement les embeddings les plus proches ;
- conserver séparément les visages de chaque dossier ;
- stocker les métadonnées associées à chaque vecteur ;
- mettre à jour les collections lors de l'ajout ou de la suppression d'images.

La distance utilisée est la **similarité cosinus**. Les vecteurs sont également normalisés avec scikit-learn avant leur utilisation, afin d'assurer des mesures de distance cohérentes.

### Seuil de correspondance

Les résultats dont le score est supérieur à **0,6** sont considérés comme des correspondances. Les identités retenues correspondent à celles ayant le plus grand nombre de points dans les 50 voisins les plus proches issus de Qdrant.

Ce seuil constitue un compromis simple entre précision et rappel. Il peut être ajusté ultérieurement lorsque suffisamment de données permettent d'évaluer ses performances.

### Regroupement des visages

Le clustering sert à attribuer un identifiant interne (`person_id`) aux embeddings supposés appartenir à la même personne. Cet identifiant permet ensuite de regrouper les images et d'agréger les résultats de recherche. Il ne correspond pas à un nom connu : les identifiants sont des classes calculées à partir des images du dossier.

#### Regroupement initial

Lors de la création d'un dossier, toutes les images qu'il contient sont traitées et les embeddings des visages détectés sont rassemblés dans un tableau Pandas (`image`, `embeddings`, `person_id`). Le regroupement est alors calculé par `AgglomerativeClustering` de scikit-learn avec les paramètres suivants :

- `n_clusters=None` : le nombre de personnes n'est pas fixé à l'avance ;
- `metric="cosine"` : la proximité entre deux embeddings est évaluée selon la distance cosinus ;
- `linkage="average"` : la distance entre deux groupes est la moyenne des distances entre les embeddings de ces groupes ;
- `distance_threshold=0.45` : les groupes sont fusionnés tant que leur distance reste sous ce seuil.

L'algorithme attribue un label à chaque embedding. Ces labels deviennent les `person_id` du dossier. Le tableau est ensuite dédoublonné sur le couple `(image, person_id)` : si une image contient plusieurs visages affectés à la même classe, elle n'est conservée qu'une fois pour cette classe.

#### Ajout d'images et mise à jour des classes

À l'ajout d'une image, chaque visage détecté incrémente le compteur `count_actions`. Le système choisit ensuite entre deux chemins :

1. **Recalcul complet des classes** : si le dossier contient au moins 10 entrées de référence et que `count_actions` dépasse la moitié de `reference_count`, les nouveaux embeddings sont temporairement ajoutés avec `person_id=0`. Le clustering est recalculé sur l'ensemble des embeddings présents dans le tableau, anciens et nouveaux ; les identifiants de classe sont donc susceptibles d'être réattribués. La collection Qdrant est ensuite supprimée puis reconstruite avec les nouvelles classes.
2. **Attribution incrémentale** : sinon, chaque nouvel embedding interroge Qdrant pour obtenir jusqu'à 10 voisins. Les voisins ayant un score supérieur à **0,6** sont retenus ; l'identité majoritaire parmi eux est attribuée au nouvel embedding. S'il n'y a pas de voisin au-dessus du seuil, une nouvelle classe est créée avec l'identifiant maximal existant plus un (ou `0` si le dossier est vide). Le vecteur et son `person_id` sont alors ajoutés à Qdrant.

Après un recalcul complet, `count_actions` est remis à zéro et `reference_count` est actualisé à partir du nombre d'entrées du tableau dédoublonné. Au départ, `reference_count` vaut ce même nombre, avec une valeur minimale de référence de 10 lorsque le tableau est vide. En pratique, `count_actions` compte les visages ajoutés, tandis que `reference_count` compte les entrées image-classe : ce sont donc deux mesures différentes.

Ce fonctionnement privilégie des mises à jour rapides entre deux reclusterings, puis réévalue globalement les classes lorsque suffisamment de nouveaux visages ont été ajoutés. Le seuil de distance `0.45` du clustering et le seuil de score `0.6` de la recherche Qdrant sont deux paramètres distincts, utilisés à des étapes différentes.

### Pandas et NumPy

Pandas conserve les informations du dossier sous forme de tableau contenant le chemin de l'image, son embedding et son identifiant de personne. NumPy est utilisé pour les opérations matricielles, les transformations d'images et la préparation des vecteurs.

### Traitement parallèle

Le chargement et le traitement initial des images utilisent un pool de threads avec huit travailleurs. Cette optimisation permet de parcourir plusieurs images simultanément lors de l'indexation. Le détecteur YuNet reste isolé par thread afin d'éviter les conflits liés à son état interne.

### Conteneurisation de Qdrant

Qdrant est exécuté dans un conteneur Docker. Cette solution simplifie son installation, son démarrage et sa mise à jour. Un volume Docker nommé conserve les collections entre les redémarrages du serveur.
