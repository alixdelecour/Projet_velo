"""Lecture et écriture sur le disque.

Seul fichier qui touche au disque pour : les fichiers JSON qui changent
rarement, les favoris et l'historique CSV.
Tous les chemins utilisent pathlib, tous les fichiers sont ouverts en UTF-8
(et les CSV avec newline="") pour fonctionner sous Windows et Linux.
"""

import csv
import json
import logging
import time
from datetime import date, datetime
from pathlib import Path

from projet_velo.errors import DataError
from projet_velo.models import Snapshot, StationStatus

logger = logging.getLogger(__name__)

# Les trois fichiers qui changent rarement.
RARE_FEEDS = ("system_information", "station_information", "vehicle_types")

# Colonnes imposées par le sujet pour les fichiers CSV.
CSV_COLUMNS = [
    "timestamp",
    "station_id",
    "bikes",
    "docks",
    "is_installed",
    "is_renting",
    "is_returning",
    "last_reported",
]


# ---------------------------------------------------------------- dossiers
def network_dir(data_folder: str | Path, network: str = "vlille") -> Path:
    """Dossier d'un réseau, par exemple <data>/vlille."""
    return Path(data_folder) / network


def history_dir(net_dir: Path) -> Path:
    """Dossier des fichiers CSV d'un réseau."""
    return net_dir / "history"


def ensure_dirs(net_dir: Path) -> None:
    """Crée le dossier du réseau et son sous-dossier history (s'ils n'existent pas)."""
    history_dir(net_dir).mkdir(parents=True, exist_ok=True)


# ------------------------------------------------------------------- JSON
def save_json(path: Path, data: dict | list) -> None:
    """Écrit des données dans un fichier JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


def load_json(path: Path) -> dict | list:
    """Lit un fichier JSON. Lève DataError s'il est absent ou illisible."""
    if not path.exists():
        raise DataError(f"Fichier introuvable : {path}. Lancez 'velo init' ou 'velo refresh'.")
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as erreur:
        raise DataError(f"Fichier JSON invalide : {path} ({erreur})") from erreur


def save_rare_feeds(net_dir: Path, feeds: dict[str, dict]) -> None:
    """Enregistre les fichiers rares. feeds = {"station_information": {...}, ...}."""
    for name, data in feeds.items():
        save_json(net_dir / f"{name}.json", data)


def read_feed(net_dir: Path, name: str) -> dict:
    """Lit un des fichiers rares enregistrés (ex. 'station_information')."""
    return load_json(net_dir / f"{name}.json")


def rare_feeds_age_days(net_dir: Path) -> float | None:
    """Âge en jours des fichiers rares, ou None s'ils n'existent pas encore."""
    path = net_dir / "station_information.json"
    if not path.exists():
        return None
    return (time.time() - path.stat().st_mtime) / 86400


# ---------------------------------------------------------------- favoris
def load_favorites(net_dir: Path) -> list[str]:
    """Liste des identifiants de stations favorites (vide s'il n'y en a pas)."""
    path = net_dir / "favorites.json"
    if not path.exists():
        return []
    data = load_json(path)
    return [str(station_id) for station_id in data] if isinstance(data, list) else []


def save_favorites(net_dir: Path, favorites: list[str]) -> None:
    """Enregistre la liste des favoris."""
    save_json(net_dir / "favorites.json", favorites)


# ------------------------------------------------------------- historique
def csv_path(net_dir: Path, day: date) -> Path:
    """Fichier CSV d'un jour : history/AAAA-MM-JJ.csv."""
    return history_dir(net_dir) / f"{day.isoformat()}.csv"


def append_snapshot(net_dir: Path, snapshot: Snapshot) -> Path:
    """Ajoute un relevé au CSV du jour de sa date. Renvoie le fichier utilisé."""
    # Date en heure locale avec décalage horaire (ISO 8601), comme exigé.
    horodatage = snapshot.timestamp.astimezone()
    path = csv_path(net_dir, horodatage.date())
    path.parent.mkdir(parents=True, exist_ok=True)

    nouveau = not path.exists()
    with open(path, "a", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        if nouveau:
            writer.writerow(CSV_COLUMNS)
        for s in snapshot.statuses:
            writer.writerow(
                [
                    horodatage.isoformat(timespec="seconds"),
                    s.station_id,
                    s.bikes_available,
                    s.docks_available,
                    str(s.is_installed).lower(),
                    str(s.is_renting).lower(),
                    str(s.is_returning).lower(),
                    s.last_reported.astimezone().isoformat(timespec="seconds")
                    if s.last_reported
                    else "",
                ]
            )
    return path


def _row_to_status(row: dict) -> tuple[datetime, StationStatus]:
    """Convertit une ligne CSV en (horodatage, StationStatus). Lève ValueError si invalide."""
    horodatage = datetime.fromisoformat(row["timestamp"])
    last_reported = row["last_reported"]
    status = StationStatus(
        station_id=row["station_id"],
        docks_available=int(row["docks"]),
        bikes_available=int(row["bikes"]),
        is_installed=_to_bool(row["is_installed"]),
        is_renting=_to_bool(row["is_renting"]),
        is_returning=_to_bool(row["is_returning"]),
        last_reported=datetime.fromisoformat(last_reported) if last_reported else None,
    )
    return horodatage, status


def _to_bool(texte: str) -> bool:
    """Convertit 'true' / 'false' en booléen. Lève ValueError sinon."""
    valeur = texte.strip().lower()
    if valeur not in ("true", "false"):
        raise ValueError(f"booléen invalide : {texte!r}")
    return valeur == "true"


def read_history(
    net_dir: Path, start: date | None = None, end: date | None = None
) -> list[Snapshot]:
    """Lit les CSV (filtrés par jours) et renvoie les relevés triés par date.

    Une ligne invalide est ignorée et signalée dans le journal, sans arrêter la lecture.
    """
    dossier = history_dir(net_dir)
    if not dossier.exists():
        return []

    relevés: dict[datetime, list[StationStatus]] = {}
    for fichier in sorted(dossier.glob("*.csv")):
        try:
            jour = date.fromisoformat(fichier.stem)
        except ValueError:
            logger.warning("Fichier ignoré (nom invalide) : %s", fichier.name)
            continue
        if (start and jour < start) or (end and jour > end):
            continue

        with open(fichier, encoding="utf-8", newline="") as f:
            for numero, row in enumerate(csv.DictReader(f), start=2):
                try:
                    horodatage, status = _row_to_status(row)
                except (ValueError, KeyError, TypeError) as erreur:
                    logger.warning("%s ligne %d ignorée : %s", fichier.name, numero, erreur)
                    continue
                relevés.setdefault(horodatage, []).append(status)

    return [Snapshot(timestamp=h, statuses=s) for h, s in sorted(relevés.items())]


def last_snapshot_time(net_dir: Path) -> datetime | None:
    """Horodatage du dernier relevé enregistré (utile pour éviter les doublons)."""
    snapshots = read_history(net_dir)
    return snapshots[-1].timestamp if snapshots else None