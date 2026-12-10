"""Tableau de bord temps réel du réseau."""

import logging
import math
import os
import sys
import time
from datetime import datetime

from rich.columns import Columns
from rich.console import Console, Group, RenderableType
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from projet_velo import gbfs, storage
from projet_velo.command import (
    alerts,
    avertir_si_ancien,
    contexte,
    noms_stations,
    status,
)
from projet_velo.config import resolve
from projet_velo.errors import NetworkError, UsageError
from projet_velo.models import Snapshot, StationStatus

logger = logging.getLogger(__name__)

INTERVALLE_MINIMUM = 60


def _telecharger_releve() -> Snapshot:
    donnees = gbfs.telecharger_flux("station_status")
    return Snapshot(
        timestamp=datetime.fromtimestamp(donnees["last_updated"]).astimezone(),
        statuses=gbfs.lire_etats(donnees),
    )


def _afficher_variation(valeur_actuelle: int, valeur_precedente: int | None) -> Text:
    if valeur_precedente is None:
        return Text(str(valeur_actuelle))
    variation = valeur_actuelle - valeur_precedente
    if variation == 0:
        return Text(f"{valeur_actuelle} (=)", style="dim")
    couleur = "green" if variation > 0 else "red"
    return Text(f"{valeur_actuelle} ({variation:+})", style=couleur)


def _tableau_statistiques(statuts: list[StationStatus]) -> Table:
    statistiques = status.calculer_statistiques(statuts)
    tableau = Table.grid(expand=True, padding=(0, 1))
    tableau.add_column()
    tableau.add_column(justify="right", style="bold cyan")
    tableau.add_row(
        "Stations en service",
        f"{statistiques.en_service} / {statistiques.total}",
    )
    tableau.add_row("Stations hors service", str(statistiques.hors_service))
    tableau.add_row("Stations vides / pleines", f"{statistiques.vides} / {statistiques.pleines}")
    tableau.add_row("Vélos disponibles", str(statistiques.velos))
    tableau.add_row("Places libres", str(statistiques.places_libres))
    tableau.add_row("Taux de remplissage", f"{statistiques.taux_remplissage} %")
    return tableau


def _tableau_favoris(
    ids_favoris: list[str],
    noms: dict[str, str],
    statuts: list[StationStatus],
    statuts_precedents: list[StationStatus] | None,
) -> RenderableType:
    if not ids_favoris:
        return Text("Aucun favori enregistré.", style="dim")

    statuts_par_id = {statut.station_id: statut for statut in statuts}
    statuts_precedents_par_id = {
        statut.station_id: statut for statut in (statuts_precedents or [])
    }
    tableau = Table(expand=True)
    tableau.add_column("ID", style="dim", no_wrap=True)
    tableau.add_column("Station", ratio=2, no_wrap=True, overflow="ellipsis")
    tableau.add_column("Vélos", justify="right")
    tableau.add_column("Places libres", justify="right")

    for id_station in ids_favoris:
        statut_actuel = statuts_par_id.get(id_station)
        statut_precedent = statuts_precedents_par_id.get(id_station)
        if statut_actuel is None:
            velos = Text("indisponible", style="dim")
            places_libres = Text("indisponible", style="dim")
        else:
            velos = _afficher_variation(
                statut_actuel.bikes_available,
                statut_precedent.bikes_available if statut_precedent else None,
            )
            places_libres = _afficher_variation(
                statut_actuel.docks_available,
                statut_precedent.docks_available if statut_precedent else None,
            )
        tableau.add_row(
            id_station,
            Text(noms.get(id_station, "?")),
            velos,
            places_libres,
        )
    return tableau


def _lignes_alertes(
    statuts: list[StationStatus],
    noms: dict[str, str],
    seuil_velos: int,
    seuil_places: int,
) -> list[tuple[str, str, str, str]]:
    alertes_calculees = alerts.compute_alerts(statuts, seuil_velos, seuil_places)
    lignes = []
    for libelle, groupe, formater_detail in (
        (
            "Hors service",
            alertes_calculees.out_of_service,
            alerts.motif_hors_service,
        ),
        (
            "Peu de vélos",
            alertes_calculees.empty,
            lambda statut: f"{statut.bikes_available} vélo(s)",
        ),
        (
            "Peu de places",
            alertes_calculees.full,
            lambda statut: f"{statut.docks_available} place(s) libre(s)",
        ),
    ):
        for statut in groupe:
            lignes.append(
                (
                    libelle,
                    statut.station_id,
                    noms.get(statut.station_id, "?"),
                    formater_detail(statut),
                )
            )
    return lignes


def _tableau_alertes(
    lignes: list[tuple[str, str, str, str]],
    decalage: int,
    taille_page: int,
) -> Table | Text:
    if not lignes:
        return Text("Aucune alerte actuellement.", style="green")

    largeurs = (
        max(len("Alerte"), *(len(ligne[0]) for ligne in lignes)),
        max(len("ID"), *(len(ligne[1]) for ligne in lignes)),
        max(len("Station"), *(len(ligne[2]) for ligne in lignes)),
        max(len("Détail"), *(len(ligne[3]) for ligne in lignes)),
    )
    tableau = Table(expand=True)
    tableau.add_column("Alerte", style="bold", no_wrap=True, width=largeurs[0])
    tableau.add_column("ID", style="dim", no_wrap=True, width=largeurs[1])
    tableau.add_column(
        "Station",
        no_wrap=True,
        overflow="ellipsis",
        width=largeurs[2],
    )
    tableau.add_column(
        "Détail",
        no_wrap=True,
        overflow="ellipsis",
        width=largeurs[3],
    )
    fin = min(decalage + taille_page, len(lignes))
    tableau.title = f"Alertes {decalage + 1}–{fin} / {len(lignes)}"
    debut = decalage
    for libelle, id_station, nom_station, texte_detail in lignes[
        debut : debut + taille_page
    ]:
        tableau.add_row(libelle, id_station, Text(nom_station), texte_detail)
    return tableau


def _composer_tableau_bord(
    nom_reseau: str,
    intervalle: int,
    secondes_restantes: int,
    releve: Snapshot | None,
    statuts_precedents: list[StationStatus] | None,
    ids_favoris: list[str],
    noms: dict[str, str],
    lignes_alertes: list[tuple[str, str, str, str]],
    decalage_alertes: int,
    taille_page: int,
    erreur_reseau: str | None,
) -> Group:
    if releve is None:
        texte_entete = Text(
            f"En attente des données  |  prochaine tentative dans "
            f"{secondes_restantes // 60:02d}:{secondes_restantes % 60:02d}"
        )
        contenu_stats: RenderableType = Text(
            "Aucune donnée reçue pour le moment.", style="dim"
        )
        contenu_favoris: RenderableType = Text(
            "En attente des données.", style="dim"
        )
        contenu_alertes: RenderableType = Text(
            "En attente des données.", style="dim"
        )
    else:
        texte_entete = Text(
            f"Données du {releve.timestamp:%d/%m/%Y à %H:%M:%S}  |  "
            f"actualisation dans {secondes_restantes // 60:02d}:"
            f"{secondes_restantes % 60:02d} (toutes les {intervalle}s)"
        )
        contenu_stats = _tableau_statistiques(releve.statuses)
        contenu_favoris = _tableau_favoris(
            ids_favoris, noms, releve.statuses, statuts_precedents
        )
        contenu_alertes = _tableau_alertes(lignes_alertes, decalage_alertes, taille_page)

    if lignes_alertes:
        fin_alertes = min(decalage_alertes + taille_page, len(lignes_alertes))
        texte_entete.append(
            f"\nAlertes {decalage_alertes + 1}–{fin_alertes}/{len(lignes_alertes)} — "
            "↑/↓, PgUp/PgDn, Home/End (Linux : j/k/p/n + Entrée)"
        )
    else:
        texte_entete.append("\nAucune alerte à parcourir.")
    panneaux: list[RenderableType] = [
        Panel(
            texte_entete,
            title=Text(nom_reseau, style="bold cyan"),
            subtitle=(
                Text("Erreur réseau — dernières données conservées", style="red")
                if erreur_reseau
                else None
            ),
            border_style="red" if erreur_reseau else "cyan",
        ),
        Columns(
            [
                Panel(contenu_stats, title="Réseau", border_style="blue"),
                Panel(contenu_favoris, title="Favoris", border_style="magenta"),
            ],
            equal=True,
            expand=True,
        ),
        Panel(contenu_alertes, title="Alertes", border_style="yellow"),
    ]
    return Group(*panneaux)


def _lire_touche() -> str | None:
    """Lit sans bloquer une touche de navigation du terminal."""
    if os.name == "nt":
        import msvcrt

        if not msvcrt.kbhit():
            return None
        touche = msvcrt.getwch()
        if touche in ("\x00", "\xe0"):
            touche = msvcrt.getwch()
            return {
                "H": "haut",
                "P": "bas",
                "I": "page_haut",
                "Q": "page_bas",
                "G": "debut",
                "O": "fin",
            }.get(touche)
        if touche == "\x03":
            raise KeyboardInterrupt
        return None

    import select

    if not sys.stdin.isatty() or not select.select([sys.stdin], [], [], 0)[0]:
        return None
    touche = sys.stdin.readline().strip().lower()
    return {
        "k": "haut",
        "j": "bas",
        "p": "page_haut",
        "n": "page_bas",
        "home": "debut",
        "end": "fin",
    }.get(touche)


def run(options) -> None:
    """Affiche le tableau de bord jusqu'à l'interruption par Ctrl+C."""
    configuration, dossier_reseau = contexte()
    intervalle = resolve(
        options.intervalle, configuration["dashboard"]["refresh_seconds"]
    )
    if intervalle < INTERVALLE_MINIMUM:
        raise UsageError(
            f"L'intervalle du tableau de bord doit être d'au moins "
            f"{INTERVALLE_MINIMUM} secondes."
        )

    avertir_si_ancien(dossier_reseau, configuration)
    noms = noms_stations(dossier_reseau)
    favoris = storage.load_favorites(dossier_reseau)
    terminal = Console()
    releve = None
    statuts_precedents = None
    lignes_alertes = []
    erreur_reseau = None
    prochaine_actualisation = time.monotonic()
    prochain_affichage = prochaine_actualisation
    decalage_alertes = 0

    try:
        with Live(
            console=terminal,
            screen=True,
            refresh_per_second=4,
        ) as affichage:
            while True:
                maintenant = time.monotonic()
                affichage_modifie = False
                if maintenant >= prochaine_actualisation:
                    try:
                        nouveau_releve = _telecharger_releve()
                    except NetworkError as erreur:
                        erreur_reseau = str(erreur)
                        affichage_modifie = True
                    else:
                        statuts_precedents = (
                            releve.statuses if releve is not None else None
                        )
                        releve = nouveau_releve
                        lignes_alertes = _lignes_alertes(
                            releve.statuses,
                            noms,
                            configuration["alerts"]["low_bikes"],
                            configuration["alerts"]["low_docks"],
                        )
                        erreur_reseau = None
                        affichage_modifie = True
                    prochaine_actualisation = time.monotonic() + intervalle

                taille_page = max(1, terminal.size.height - 24)
                decalage_max = max(0, len(lignes_alertes) - taille_page)
                decalage_alertes = min(decalage_alertes, decalage_max)

                touche = _lire_touche()
                if touche == "haut":
                    decalage_alertes = max(0, decalage_alertes - 1)
                    affichage_modifie = True
                elif touche == "bas":
                    decalage_alertes = min(decalage_max, decalage_alertes + 1)
                    affichage_modifie = True
                elif touche == "page_haut":
                    decalage_alertes = max(0, decalage_alertes - taille_page)
                    affichage_modifie = True
                elif touche == "page_bas":
                    decalage_alertes = min(
                        decalage_max, decalage_alertes + taille_page
                    )
                    affichage_modifie = True
                elif touche == "debut":
                    decalage_alertes = 0
                    affichage_modifie = True
                elif touche == "fin":
                    decalage_alertes = decalage_max
                    affichage_modifie = True

                maintenant = time.monotonic()
                if affichage_modifie or maintenant >= prochain_affichage:
                    secondes_restantes = max(
                        0, math.ceil(prochaine_actualisation - maintenant)
                    )
                    affichage.update(
                        _composer_tableau_bord(
                            configuration["network"]["name"],
                            intervalle,
                            secondes_restantes,
                            releve,
                            statuts_precedents,
                            favoris,
                            noms,
                            lignes_alertes,
                            decalage_alertes,
                            taille_page,
                            erreur_reseau,
                        ),
                        refresh=True,
                    )
                    prochain_affichage = maintenant + 1
                time.sleep(0.05)
    except KeyboardInterrupt:
        logger.info("Tableau de bord fermé.")
