from flask import abort


def test_404_page(client):
    response = client.get("/nie-ma-takiej-strony")

    assert response.status_code == 404
    assert "Nie znaleziono strony" in response.get_data(as_text=True)


def test_403_page(app, client):
    @app.get("/zabronione")
    def forbidden_view():
        abort(403)

    response = client.get("/zabronione")

    assert response.status_code == 403
    assert "Brak dostępu" in response.get_data(as_text=True)


def test_500_page(app, client):
    app.config["PROPAGATE_EXCEPTIONS"] = False

    @app.get("/awaria")
    def failing_view():
        raise RuntimeError("awaria")

    response = client.get("/awaria")

    assert response.status_code == 500
    assert "Coś poszło nie tak" in response.get_data(as_text=True)