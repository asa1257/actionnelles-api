from datetime import date


def compute_vehicle_age(first_registration_date: date, reference_date: date | None = None) -> int:
    """Age du vehicule en annees revolues a la date de reference."""
    reference_date = reference_date or date.today()

    if first_registration_date > reference_date:
        raise ValueError("La date de premiere mise en circulation ne peut pas etre future.")

    age = reference_date.year - first_registration_date.year

    anniversaire_passe = (reference_date.month, reference_date.day) >= (
        first_registration_date.month,
        first_registration_date.day,
    )
    if not anniversaire_passe:
        age -= 1

    return age


def is_eligible(vehicle_age: int, max_vehicle_age: int | None) -> bool:
    """Une garantie sans limite d'age est toujours eligible."""
    if max_vehicle_age is None:
        return True
    return vehicle_age <= max_vehicle_age