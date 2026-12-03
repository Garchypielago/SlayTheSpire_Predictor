"""Entrenar un modelo por personaje, con sus propios datos, y poder guardarlo y cargarlo."""
import joblib

from conftest import MUESTRA
from spire import datos, entrenar


def test_cada_personaje_con_sus_datos(tmp_path):
    metricas = entrenar.entrenar_todos([MUESTRA], tmp_path, min_samples_leaf=1, n_estimators=5)
    w = joblib.load(tmp_path / "Watcher.joblib")
    assert "Eruption" in w["columnas"] and "Strike_G" not in w["columnas"]   # el original usaba los del Silent
    assert set(metricas["personajes"]) == set(datos.PERSONAJES)
    assert (tmp_path / "metricas.json").exists()


def test_guarda_y_carga(tmp_path):
    X, y = datos.tabla_personaje(datos.cargar_partidas([MUESTRA]), "Ironclad")
    m = entrenar.entrenar(X, y, min_samples_leaf=1, n_estimators=5)
    joblib.dump(m, tmp_path / "m.joblib")
    m2 = joblib.load(tmp_path / "m.joblib")
    assert m2["columnas"] == list(X.columns)
    assert {"scaler", "modelo", "sklearn", "entrenado", "r2"} <= set(m2)
    pred = m2["modelo"].predict(m2["scaler"].transform(X.iloc[[0]].to_numpy(dtype=float)))
    assert isinstance(float(pred[0]), float)
