# Projet_velo
Projet vélo en langage interprété avec les boyz tiki tiki yara yara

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
