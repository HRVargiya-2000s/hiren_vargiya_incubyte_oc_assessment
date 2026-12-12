def test_root_serves_built_frontend(client, app, tmp_path):
    frontend_dist = tmp_path / "frontend"
    frontend_dist.mkdir()
    (frontend_dist / "index.html").write_text("<main>Evently home</main>", encoding="utf-8")
    app.config["FRONTEND_DIST"] = str(frontend_dist)

    response = client.get("/")

    assert response.status_code == 200
    assert b"Evently home" in response.data


def test_frontend_routes_fall_back_to_single_page_app(client, app, tmp_path):
    frontend_dist = tmp_path / "frontend"
    frontend_dist.mkdir()
    (frontend_dist / "index.html").write_text("<main>Evently home</main>", encoding="utf-8")
    app.config["FRONTEND_DIST"] = str(frontend_dist)

    response = client.get("/my-tickets")

    assert response.status_code == 200
    assert b"Evently home" in response.data


def test_unknown_api_paths_do_not_return_frontend_html(client, app, tmp_path):
    frontend_dist = tmp_path / "frontend"
    frontend_dist.mkdir()
    (frontend_dist / "index.html").write_text("<main>Evently home</main>", encoding="utf-8")
    app.config["FRONTEND_DIST"] = str(frontend_dist)

    response = client.get("/api/not-a-route")

    assert response.status_code == 404
    assert b"Evently home" not in response.data


def test_database_parent_directory_is_created(tmp_path):
    from app import create_app

    database_path = tmp_path / "writable" / "nested" / "evently.sqlite3"

    create_app({
        "TESTING": True,
        "DATABASE": str(database_path),
        "JWT_SECRET": "test-secret",
    })

    assert database_path.is_file()
