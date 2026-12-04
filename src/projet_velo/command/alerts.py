from dataclasses import dataclass, field
from datetime import datetime

from projet_velo import gbfs
from projet_velo.command import avertir_si_ancien, contexte, noms_stations
from projet_velo.config import resolve
from projet_velo.models import StationStatus


@dataclass
class Alerts:
    """Stations en alerte, classées par type."""

    out_of_service: list[StationStatus] = field(default_factory=list)
    empty: list[StationStatus] = field(default_factory=list)
    full: list[StationStatus] = field(default_factory=list)

    def is_empty(self) -> bool:
        return not (self.out_of_service or self.empty or self.full)


def is_out_of_service(status: StationStatus) -> bool:
    """Hors service : non installée, ou location/retour impossible."""
    return not (
        status.is_installed and status.is_renting and status.is_returning
    )


def _station_id_sort_key(status: StationStatus) -> tuple[int, int | str]:
    station_id = status.station_id
    if station_id.isdigit():
        return (0, int(station_id))
    return (1, station_id)



def compute_alerts(
    statuses: list[StationStatus],
    low_bikes: int,
    low_docks: int,
) -> Alerts:
    """Classe les statuts, sans signaler deux fois une station hors service."""
    alerts = Alerts()
    for status in statuses:
        if is_out_of_service(status):
            alerts.out_of_service.append(status)
        elif status.bikes_available <= low_bikes:
            alerts.empty.append(status)
        elif status.docks_available <= low_docks:
            alerts.full.append(status)

    for group in (alerts.out_of_service, alerts.empty, alerts.full):
        group.sort(key=_station_id_sort_key)
    return alerts


def _format_section(
    title: str,
    value_label: str,
    rows: list[tuple[str, str, str]],
) -> list[str]:
    id_width = max(len("ID"), *(len(row[0]) for row in rows))
    name_width = max(len("STATION"), *(len(row[1]) for row in rows))
    value_width = max(len(value_label), *(len(row[2]) for row in rows))

    lines = [
        f"  {title} · {len(rows)}",
        f"  {'ID':>{id_width}}  {'STATION':<{name_width}}  {value_label:>{value_width}}",
        f"  {'-' * id_width}  {'-' * name_width}  {'-' * value_width}",
    ]
    lines.extend(
        f"  {station_id:>{id_width}}  {station_name:<{name_width}}  {value:>{value_width}}"
        for station_id, station_name, value in rows
    )
    return lines


def _out_of_service_reason(status: StationStatus) -> str:
    reasons = []
    if not status.is_installed:
        reasons.append("non installée")
    if not status.is_renting:
        reasons.append("location arrêtée")
    if not status.is_returning:
        reasons.append("retour arrêté")
    return ", ".join(reasons)


def _print_panel(network: str, date: datetime, sections: list[list[str]]) -> None:
    lines = [
        f"  {network.upper()}  /  ALERTES",
        f"  Données du {date:%d/%m/%Y à %H:%M}",
    ]
    if sections:
        for section in sections:
            lines.append("")
            lines.extend(section)
    else:
        lines.extend(["", "  * Aucune alerte actuellement."])

    width = max(len(line) for line in lines)
    print(f"+{'-' * (width + 2)}+")
    for line in lines:
        print(f"| {line:<{width}} |")
    print(f"+{'-' * (width + 2)}+")


def run(args) -> None:
    """Affiche les alertes des stations du réseau."""
    config, net_dir = contexte()
    avertir_si_ancien(net_dir, config)
    noms = noms_stations(net_dir)

    low_bikes = resolve(args.low_bikes, config["alerts"]["low_bikes"])
    low_docks = resolve(args.low_docks, config["alerts"]["low_docks"])

    donnees = gbfs.telecharger_flux("station_status")
    statuts = gbfs.lire_etats(donnees)
    alertes = compute_alerts(statuts, low_bikes, low_docks)
    date = datetime.fromtimestamp(donnees["last_updated"]).astimezone()
    sections = []
    if alertes.out_of_service:
        rows = [
            (
                status.station_id,
                noms.get(status.station_id, "?"),
                _out_of_service_reason(status),
            )
            for status in alertes.out_of_service
        ]
        sections.append(_format_section("HORS SERVICE", "MOTIF", rows))
    if alertes.empty:
        rows = [
            (
                status.station_id,
                noms.get(status.station_id, "?"),
                str(status.bikes_available),
            )
            for status in alertes.empty
        ]
        sections.append(_format_section("PEU DE VÉLOS", "VÉLOS", rows))
    if alertes.full:
        rows = [
            (
                status.station_id,
                noms.get(status.station_id, "?"),
                str(status.docks_available),
            )
            for status in alertes.full
        ]
        sections.append(_format_section("PEU DE PLACES LIBRES", "PLACES", rows))

    _print_panel(config["network"]["name"], date, sections)
