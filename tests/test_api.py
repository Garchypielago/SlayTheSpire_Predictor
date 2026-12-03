"""La API pública: /predict valida todo lo que llega, no se rompe con nombres raros y solo pone su CSP."""
import joblib
import pytest
from fastapi.testclient import TestClient

from conftest import MUESTRA
from spire import datos, entrenar, main, prediccion

MAZO = ["Strike_R"] * 5 + ["Defend_R"] * 4 + ["Bash"]


@pytest.fixture(scope="module")
def carpeta_modelos(tmp_path_factory):
    d = tmp_path_factory.mktemp("modelos")
    entrenar.entrenar_todos([MUESTRA], d, min_samples_leaf=1, n_estimators=5, medir=False)
    return d


@pytest.fixture(scope="module")
def cliente(carpeta_modelos):
    return TestClient(main.build(modelos=carpeta_modelos))


def _cartas(**kw):
    cuerpo = {"character": "Ironclad", "max_hp": "80", "entering_hp": "70",
              "card_options": [MAZO + ["Anger"], MAZO + ["Inflame+1"], MAZO + ["Bash"], MAZO],
              "relics": ["Burning Blood"]}
    cuerpo.update(kw)
    return cuerpo


def test_predict_cartas(cliente):
    r = cliente.post("/predict", json=_cartas())
    assert r.status_code == 200
    assert len(r.json()) == 4 and all(isinstance(v, float) for v in r.json())


def test_predict_reliquias(cliente):
    r = cliente.post("/predict", json={"character": "Ironclad", "max_hp": 80, "entering_hp": 70, "cards": MAZO,
                                       "relic_options": [["Burning Blood", "Vajra"], ["Burning Blood"]]})
    assert r.status_code == 200 and len(r.json()) == 2


def test_cuenta_copias_en_modo_reliquias(carpeta_modelos):
    m = prediccion.cargar_modelos(carpeta_modelos)["Ironclad"]
    fila = prediccion.matriz(m, 80, 70, [["Vajra"]], MAZO)[0]
    assert fila[m["columnas"].index("Strike_R")] == 5   # el original ponía 1 aunque hubiera 5 copias
    assert fila[m["columnas"].index("Vajra")] == 1


def test_nombre_desconocido_se_ignora(cliente):
    a = cliente.post("/predict", json=_cartas(relics=["Burning Blood"])).json()
    b = cliente.post("/predict", json=_cartas(relics=["Burning Blood", "No existe"])).json()
    assert a == b


@pytest.mark.parametrize("cambio", [
    {"character": "Necrobinder"},
    {"max_hp": 0}, {"entering_hp": 1000}, {"max_hp": "mucho"},
    {"card_options": [MAZO] * 5},
    {"card_options": [["Strike_R"] * 151]},
    {"relics": ["x"] * 61},
    {"relics": ["x" * 65]},
    {"relic_options": [["Vajra"]]},          # las dos modalidades a la vez
    {"card_options": None},                  # ninguna
    {"otra_cosa": 1},
])
def test_entradas_invalidas_422(cliente, cambio):
    assert cliente.post("/predict", json=_cartas(**cambio)).status_code == 422


def test_texto_plano_422(cliente):
    import json
    r = cliente.post("/predict", content=json.dumps(_cartas()), headers={"Content-Type": "text/plain"})
    assert r.status_code == 422


def test_sin_modelos_503(tmp_path):
    c = TestClient(main.build(modelos=tmp_path))
    assert c.post("/predict", json=_cartas()).status_code == 503
    r = c.get("/healthz")
    assert r.status_code == 503 and r.json() == {"ok": False, "modelos": []}


def test_healthz(cliente):
    assert cliente.get("/healthz").json() == {"ok": True, "modelos": sorted(datos.PERSONAJES)}


@pytest.mark.parametrize("ruta", ["/", "/main.html", "/js/app.js", "/healthz", "/no-existe"])
def test_csp_en_todas(cliente, ruta):
    r = cliente.get(ruta)
    assert r.headers["Content-Security-Policy"] == main.CSP


def test_solo_csp(cliente):
    """HSTS, X-Frame-Options y compañía las pone Caddy; si la app las copia, acaban duplicadas o distintas."""
    h = {k.lower() for k in cliente.get("/").headers}
    assert not h & {"strict-transport-security", "x-frame-options", "x-content-type-options", "referrer-policy",
                    "permissions-policy", "cross-origin-opener-policy", "access-control-allow-origin"}


def test_paginas(cliente):
    assert "Choose Your Character" in cliente.get("/").text
    assert cliente.get("/main.html").status_code == 200


@pytest.mark.parametrize("ruta,esperado", [
    ("/", "no-cache"), ("/js/app.js", "no-cache"), ("/css/styles_main.css", "no-cache"), ("/no-existe", "no-cache"),
    ("/fonts/kreon-latin-wght-normal.woff2", "public, max-age=86400"), ("/imagenes_extra/Logo.png", "public, max-age=86400"),
])
def test_cache(cliente, ruta, esperado):
    """El JS y el CSS se revalidan siempre (si no, tras publicar, Cloudflare serviría el viejo un día)."""
    assert cliente.get(ruta).headers["Cache-Control"] == esperado


def test_predict_no_se_guarda(cliente):
    assert cliente.post("/predict", json=_cartas()).headers["Cache-Control"] == "no-store"
    assert cliente.post("/predict", json={"x": 1}).headers["Cache-Control"] == "no-cache"
