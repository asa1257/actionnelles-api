import click
from flask.cli import with_appcontext

from app.core.security import hash_password
from app.extensions import db
from app.models import User, UserRole
from app.schemas.auth import validate_password_strength


@click.command("create-admin")
@click.option("--email", prompt=True, help="Adresse email de l'administrateur.")
@click.option("--first-name", prompt="Prenom", default="Agent")
@click.option("--last-name", prompt="Nom", default="NSIAGO")
@click.option(
    "--password",
    prompt=True,
    hide_input=True,
    confirmation_prompt=True,
    help="Mot de passe : 8 caracteres minimum, une lettre et un chiffre.",
)
@with_appcontext
def create_admin(email, first_name, last_name, password):
    """Creer un compte administrateur, ou promouvoir un compte existant."""
    email = email.strip().lower()

    try:
        validate_password_strength(password)
    except Exception as exc:
        raise click.ClickException(str(exc))

    existing = User.query.filter_by(email=email).first()

    if existing is not None:
        if existing.role == UserRole.ADMIN.value:
            click.echo(f"{email} est deja administrateur.")
            return
        existing.role = UserRole.ADMIN.value
        db.session.commit()
        click.echo(f"{email} a ete promu administrateur.")
        return

    user = User(
        first_name=first_name.strip(),
        last_name=last_name.strip(),
        email=email,
        password_hash=hash_password(password),
        role=UserRole.ADMIN.value,
    )
    db.session.add(user)
    db.session.commit()

    click.echo(f"Administrateur cree : {email}")


@click.command("list-admins")
@with_appcontext
def list_admins():
    """Lister les comptes administrateurs."""
    admins = User.query.filter_by(role=UserRole.ADMIN.value).all()

    if not admins:
        click.echo("Aucun administrateur. Utilisez `flask create-admin`.")
        return

    for admin in admins:
        etat = "actif" if admin.is_active else "desactive"
        click.echo(f"{admin.email}  ({admin.first_name} {admin.last_name}, {etat})")


def register_cli(app):
    app.cli.add_command(create_admin)
    app.cli.add_command(list_admins)