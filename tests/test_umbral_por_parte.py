"""El umbral de cada parte de la validación (mapeo_rf.umbral_por_parte, 30-11-2026: la
autora pidió «el threshold para cada uno» en «Resultado de cada parte»)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import mapeo_rf as mr                                      # noqa: E402


def _mod(y, p_borr, parte, criterio='f1', presentes=(0, 1)):
    return {'regla': {'criterio': criterio},
            '_validacion': {'y': np.asarray(y), 'p_borr': np.asarray(p_borr, np.float32),
                            'parte': np.asarray(parte), 'presentes': list(presentes)}}


def test_un_umbral_por_parte_y_ninguno_si_falta_una_clase():
    # parte 1: separa bien hacia 0,6; parte 2: hacia 0,3; parte 3: solo borreguiles
    y = [0, 0, 1, 1, 0, 0, 1, 1, 1, 1]
    p = [0.20, 0.50, 0.70, 0.90, 0.10, 0.20, 0.40, 0.60, 0.80, 0.90]
    parte = [1, 1, 1, 1, 2, 2, 2, 2, 3, 3]
    u = mr.umbral_por_parte(_mod(y, p, parte))
    assert set(u) == {1, 2, 3}
    assert 0.5 < u[1] <= 0.7 and 0.2 < u[2] <= 0.4
    assert u[3] is None
    # con el umbral de cada parte, esa parte se clasifica sin fallos
    for k in (1, 2):
        m = np.asarray(parte) == k
        assert ((np.asarray(p)[m] >= u[k]) == (np.asarray(y)[m] == 1)).all()


def test_sin_no_borreguil_no_hay_umbral_y_a_mano_vale_el_f1():
    assert mr.umbral_por_parte(_mod([1, 2], [0.5, 0.5], [1, 1], presentes=(1, 2))) == {}
    assert mr.umbral_por_parte({'regla': {}}) == {}
    y, p, parte = [0, 1, 0, 1], [0.2, 0.8, 0.3, 0.7], [1, 1, 2, 2]
    assert (mr.umbral_por_parte(_mod(y, p, parte, 'manual'))
            == mr.umbral_por_parte(_mod(y, p, parte, 'f1')))
