from app.services.user_service import create_user, get_user_by_email


def test_create_admin_creates_new_admin(app):
    runner = app.test_cli_runner()

    result = runner.invoke(
        args=["create-admin", "--email", "Szef@Example.com", "--password", "tajne1234"]
    )

    admin = get_user_by_email("szef@example.com")
    assert result.exit_code == 0
    assert admin.role == "admin"
    assert admin.check_password("tajne1234")


def test_create_admin_promotes_existing_user_without_changing_password(app):
    create_user("ala@example.com", "stare-haslo-123")
    runner = app.test_cli_runner()

    result = runner.invoke(
        args=["create-admin", "--email", "ala@example.com", "--password", "nowe-haslo-456"]
    )

    user = get_user_by_email("ala@example.com")
    assert result.exit_code == 0
    assert user.role == "admin"
    assert user.check_password("stare-haslo-123")


def test_create_admin_rejects_short_password(app):
    runner = app.test_cli_runner()

    result = runner.invoke(
        args=["create-admin", "--email", "szef@example.com", "--password", "krotkie"]
    )

    assert result.exit_code != 0
    assert get_user_by_email("szef@example.com") is None


def test_create_admin_reads_credentials_from_environment(app):
    runner = app.test_cli_runner()

    result = runner.invoke(
        args=["create-admin"],
        env={"ADMIN_EMAIL": "env@example.com", "ADMIN_PASSWORD": "tajne1234"},
    )

    assert result.exit_code == 0
    assert get_user_by_email("env@example.com").role == "admin"