# Projet_velo
Projet vélo en langage interprété de : 
Meeke Ali-Abayazid, 
Oscar Clermont--Laroye, 
Alix Delecour, 
Ruben Fayomi, 

## Utilisation

Installez la commande dans l'environnement virtuel du projet, puis activez-le :

```powershell
uv sync
call .venv\Scripts\activate.bat
```

Initialisez le projet avec :

```powershell
velo init
```

Lancez les commandes depuis la racine du projet. Les flux téléchargés sont stockés dans le dossier `data/`.

Pour forcer la réinitialisation et le téléchargement des données :

```powershell
velo init --force
```

Pour récupérer les fichiers de données des stations

```powershell
velo refresh
```
A lancer manuellement pour récupérer les fichiers de données (system_information, station_information, vehicle_types), la date de mise à jour et le nombre de stations 

Pour mettre à jour les données concernant les stations

```powershell
velo status
```
L'état des stations (station_status) est retéléchargé à chaque lancement ; c'est sa date last_updated qui est affichée. Si les trois fichiers rares sont plus anciens que refresh.max_age_days, un avertissement invite à lancer velo refresh.

Pour chercher une station particulière à partir de son nom et pour lister toutes les stations: 

```powershell
velo station search <texte>
velo station liste
```
Pour la recherche de nom de station, on échappe les caractères spéciaux comme ., *, [ ou ?, afin qu’ils soient recherchés littéralement, on rend la recherche insensible à la casse avec re.IGNORECASE, supprime les accents du texte recherché et des noms de stations et on recherche une correspondance partielle dans le nom de station.

Pour afficher, ajouter et retirer des stations favorites

```powershell
velo favorites
velo favorites add <id>
velo favorites remove <id>
```
Maximum 10 favoris. Si la liste est pleine, add renvoie une erreur et invite à retirer un favori, add renvoie une erreur si l'identifiant n'existe pas ou si la station est déjà en favori,
remove renvoie une erreur si la station n'est pas dans les favoris.
Sans favoris, velo favorites explique comment en ajouter (identifiants trouvés avec velo station search ou velo station list).

Pour afficher les stations hors service, vides ou presque vides, et pleines ou presque pleines :

```powershell
velo alerts
```
Une station est défini comme hors-service si la station n'est pas installé ou que la location et le retour et impossible
Une station est défini comme vide ou presque vide si la station n'est pas hors service et que le nombre de vélos disponible est inférieur ou égale au nombre de vélo bas (défini à 2 dans le config.yaml)
Une station est défini comme pleine ou presque pleine si elle n'est pas hors service et que le nombre de vélos disponibles est supérieur aux nombres de vélos bas (défini à 2 dans config.yaml)

Les seuils sont lus dans `config.yaml`. Ils peuvent être remplacés pour une exécution :

```powershell
velo alerts --lowbikes 3 --low-docks 4
```

Pour suivre le réseau en temps réel (Ctrl+C pour quitter) :

```powershell
velo dashboard
velo dashboard --refresh 120
```
L'intervalle par défaut est défini par `dashboard.refresh_seconds` dans la
configuration et ne peut pas être inférieur à 60 secondes.

Pour enregistrer l’état de toutes les stations à intervalle régulier : 

```powershell
velo collect [--interval SECONDES] [--duration DUREE | --until "AAAA-MM-JJ HH:MM" | --once]
```
Un fichier CSV par jour (AAAA-MM-JJ.csv), nommé d'après la date de chaque relevé ; plusieurs collectes le même jour écrivent dans le même fichier, et une collecte qui passe minuit continue dans le fichier du jour suivant ;
Un relevé dont last_updated est identique à celui du relevé précédent n'est pas enregistré une seconde fois ;
Une erreur réseau est journalisée et la collecte réessaie sans s'arrêter ;
A la fin (même après Ctrl+C), un bilan est affiché : nombre de relevés, début, fin.

Pour afficher ce qui a était collecté par le réseau : 

```powershell
velo history
``` 
Il n'y a pas de seuil défini que la durée entre deux périodes ne doit pas dépasser.
Les périodes sont numérotées de la plus ancienne à la plus récente. Ces numéros sont ceux utilisés par velo query --period. S'il n'y a aucun historique, la commande l'indique et invite à lancer velo collect

Pour analyser l’historique enregistré

```powershell
velo query --metric METRIQUE [METRIQUE ...] [sélection] [--by GROUPE] [--top N]
```
Sans option de date ni de période, la requête porte sur tout l'historique.

Les sorties de l'application (résultats, suivi, avertissements et erreurs) sont
journalisées dans la console et dans `velo.log`, à la racine du projet.
Le niveau se règle avec `logging.level` dans la configuration (`DEBUG`, `INFO`,
`WARNING`, `ERROR` ou `CRITICAL`). L'affichage interactif du tableau de bord
reste rendu par Rich.

## Vérifications du projet

Installez les dépendances de développement, puis lancez les tests et Ruff :

```powershell
uv sync --group dev
uv run pytest
uv run ruff check
```

Les tests unitaires sont dans `tests/`. Ils utilisent de petits jeux de données
locaux et simulent les appels réseau.
