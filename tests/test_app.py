from alkosto_scraper.web import create_app


def test_health_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    j = r.get_json()
    assert j["status"] == "ok" and j["productos"] == 59


def test_health_sin_datos(tmp_path):
    r = create_app(tmp_path).test_client().get("/health")
    assert r.status_code == 503


def test_index_renderiza(client):
    r = client.get("/")
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    assert "Monitor de precios de iPhone" in html
    assert "iPhone 18 Pro Max" in html


def test_index_filtrado(client):
    html = client.get("/?modelo=iPhone%2015&descuento=1").get_data(as_text=True)
    assert "Catálogo" in html


def test_api_productos_filtros(client):
    j = client.get("/api/productos?max_precio=4000000").get_json()
    assert j["total"] == len(j["productos"])
    assert all(p["precio_final"] <= 4_000_000 for p in j["productos"])


def test_api_resumen(client):
    j = client.get("/api/resumen").get_json()
    assert j["resumen"]["productos"] == 59
    assert j["metadata"]["fuente"] == "snapshot_ea1"
    assert j["por_modelo"]


def test_404_json(client):
    r = client.get("/no-existe")
    assert r.status_code == 404 and "error" in r.get_json()


def test_commit_prefiere_render(monkeypatch):
    from alkosto_scraper.web import commit_actual
    monkeypatch.setenv("GIT_SHA", "aaa")
    monkeypatch.setenv("RENDER_GIT_COMMIT", "bbb")
    assert commit_actual() == "bbb"
    monkeypatch.delenv("RENDER_GIT_COMMIT")
    assert commit_actual() == "aaa"
