import asyncio

import typer

from app.repositories.auth_repository import AuthRepository

app = typer.Typer(help="Admin management commands")


@app.command()
def create_admin(
    email: str = typer.Option(..., "--email", "-e", prompt=True),
    password: str = typer.Option(
        ..., "--password", "-p", prompt=True, hide_input=True, confirmation_prompt=True
    ),
):
    """Create admin user"""

    async def _create():
        auth_repo = AuthRepository()
        user = await auth_repo.create_user_with_email(
            email=email, password=password, roles=["admin"]
        )
        if not user:
            typer.secho(f"Admin with email {email} already exist")
            raise typer.Exit(code=1)
        typer.secho(f"Admin created! ID: {user.id}")

    asyncio.run(_create())


if __name__ == "__main__":
    app()
