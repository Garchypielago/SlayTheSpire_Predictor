"""La tabla de entrenamiento sale igual que en el cuaderno original (create_dataset.ipynb)."""
from conftest import MUESTRA
from spire import datos


def _tabla(personaje):
    return datos.tabla_personaje(datos.cargar_partidas([MUESTRA]), personaje)


def test_tabla_personaje_cuenta_copias():
    X, _ = _tabla("Ironclad")
    assert (X["Strike_R"].iloc[0]) == 5
    assert X["Defend_R"].iloc[0] == 4


def test_filtra_cartas_ajenas():
    X, _ = _tabla("Ironclad")
    assert "Blade Dance" not in X.columns
    assert len(X) == 13          # 14 partidas de IRONCLAD, una con carta del Silent


def test_objetivo():
    X, y = _tabla("Ironclad")
    fila = X.index[(X["Strike_R"] == 1) & (X["Bash"] == 1)][0]
    assert y.loc[fila] == 2100   # ascensión 20, piso 56 → 20*100 + 56*100//56


def test_columnas_ordenadas():
    X, _ = _tabla("Ironclad")
    cols = list(X.columns)
    assert cols[:2] == ["max_hp", "entering_hp"]
    cartas = ["Anger", "Bash", "Defend_R", "Inflame+1", "Strike_R"]
    reliquias = ["Burning Blood", "Vajra"]
    assert cols[2:] == cartas + reliquias


def test_cada_personaje_solo_sus_partidas():
    X, _ = _tabla("Watcher")
    assert len(X) == 10 and "Eruption" in X.columns and "Strike_R" not in X.columns


def test_urls_y_huellas():
    assert len(datos.URLS_DATOS) == 9
    assert set(datos.HUELLAS) == {u.rsplit("/", 1)[1] for u in datos.URLS_DATOS}
