from datetime import date, timedelta

COVERAGE_MONTHS = 12


def add_one_year(start: date) -> date:
    try:
        return start.replace(year=start.year + 1)
    except ValueError:
        # 29 fevrier : l'annee suivante n'a pas de 29 fevrier
        return date(start.year + 1, 3, 1)


def compute_coverage_period(start: date) -> tuple[date, date]:
    """Couverture de 12 mois, dernier jour inclus."""
    return start, add_one_year(start) - timedelta(days=1)