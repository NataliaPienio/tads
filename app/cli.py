import click
from flask.cli import with_appcontext

from app.services import admin_service
from app.services.admin_service import AdminActionError


@click.command("create-admin")
@click.option("--email", envvar="ADMIN_EMAIL", prompt=True)
@click.option(
    "--password",
    envvar="ADMIN_PASSWORD",
    prompt=True,
    hide_input=True,
    confirmation_prompt=True,
)
@with_appcontext
def create_admin_command(email, password):
    try:
        user, created = admin_service.ensure_admin(email, password)
    except AdminActionError as error:
        raise click.UsageError(str(error))
    if created:
        click.echo(f"Utworzono administratora: {user.email}")
    else:
        click.echo(f"Nadano rolę administratora istniejącemu kontu: {user.email}")


def register_cli(app):
    app.cli.add_command(create_admin_command)