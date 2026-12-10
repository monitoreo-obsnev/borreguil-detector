"""Pruebas de los puntos «por clase de probabilidad» (deciles) de random_points.py:
la regla fija (75 % en los primeros 2,5 deciles), el reparto, los 14 espacios que
trae areas_deciles.csv (13 por deciles y Sierra Nevada, con una sola clase) y la
generación. Sin red."""
import math
import sys
from pathlib import Path

import pytest
from shapely.geometry import Point, box

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import random_points as rp       # noqa: E402

ORDESA = box(-0.15, 42.5, 0.2, 42.72)
SIERRA_NEVADA = box(-3.6, 36.9, -2.8, 37.2)
REPARTO_200 = {1: 85, 2: 49, 3: 28, 4: 16, 5: 9, 6: 6, 7: 3, 8: 2, 9: 1, 10: 1}
ESPACIOS = {'Abruzzo', 'Aigüestortes', 'Gran Paradiso', 'Guadarrama', 'Haut Atlas Oriental',
            'Maiella', 'Ordesa', 'Peneda-Gerês', 'Picos de Europa', 'Serra da Estrela',
            'Sierra de las Nieves', 'Teide', 'Toubkal', 'Sierra Nevada'}
CAZORLA = box(-2.95, 37.85, -2.8, 38.0)


def test_proporciones_suman_uno_y_75_en_2_5_deciles():
    p = rp.proporciones_deciles()
    assert sorted(p) == list(range(1, 11))
    assert sum(p.values()) == pytest.approx(1.0)
    assert all(p[k] > p[k + 1] for k in range(1, 10))
    lam = rp._lambda_deciles()
    acum = (1 - math.exp(-lam * 2.5)) / (1 - math.exp(-10 * lam))
    assert acum == pytest.approx(0.75, abs=1e-6)
    # y con los deciles enteros: 1 + 2 + la mitad del 3
    assert p[1] + p[2] + p[3] / 2 == pytest.approx(0.75, abs=0.02)


def test_reparto_de_200():
    r = rp.reparto_deciles(200)
    assert r == REPARTO_200
    assert sum(r.values()) == 200


@pytest.mark.parametrize('n', [1, 7, 50, 200, 1000])
def test_reparto_suma_n(n):
    assert sum(rp.reparto_deciles(n).values()) == n


def test_reparto_con_deciles_que_faltan():
    ks = [1, 3, 4, 5, 6, 7, 8, 9, 10]
    r = rp.reparto_deciles(200, ks)
    assert sum(r.values()) == 200
    assert 2 not in r or r[2] == 0
    assert set(r) == set(ks)
    assert r[1] > r[3] > 0


def test_cargar_deciles_trae_los_14_espacios():
    d = rp.cargar_deciles()
    assert set(d) == ESPACIOS
    assert len(d) == 14
    assert 2 not in d['Teide']
    for decs in d.values():
        for g, ha in decs.values():
            assert not g.is_empty and ha > 0


def test_espacio_con_deciles():
    assert rp.espacio_con_deciles(ORDESA) == 'Ordesa'
    assert rp.espacio_con_deciles(SIERRA_NEVADA) == 'Sierra Nevada'
    assert rp.espacio_con_deciles(CAZORLA) is None


def test_sierra_nevada_una_sola_clase():
    # 10-12-2026: borreguiles_gt2300_buffer30m.kml (pasto húmedo por encima de 2300 m, 30 m
    # alrededor), simplificado a 10 m, como «decil» 1
    d = rp.cargar_deciles()['Sierra Nevada']
    assert list(d) == [1]
    g, ha = d[1]
    assert len(g.geoms) == 294
    assert ha == pytest.approx(3633.803, abs=0.001)
    x0, y0, x1, y1 = g.bounds
    assert -3.48 < x0 < x1 < -2.88 and 36.96 < y0 < y1 < 37.21
    assert rp.una_sola_clase('Sierra Nevada')
    assert not any(rp.una_sola_clase(e) for e in ESPACIOS - {'Sierra Nevada'})


def test_por_deciles_sierra_nevada():
    rows, stats = rp.por_deciles(SIERRA_NEVADA, 120, 'Sierra Nevada', seed=3)
    assert len(rows) == 120 and stats['kept'] == 120
    assert stats['una_clase'] is True and stats['espacio'] == 'Sierra Nevada'
    # todos al azar en la única clase, sin la regla del 75 %, y sin columna de decil
    assert [(d['decil'], d['pedidos'], d['salen']) for d in stats['deciles'] if d['pedidos']] \
        == [(1, 120, 120)]
    assert all('decil' not in r for r in rows)
    g = rp.cargar_deciles()['Sierra Nevada'][1][0]
    for r in rows:
        assert g.distance(Point(r['lon'], r['lat'])) < 0.0002      # ~20 m (rejilla S2)
    # Ordesa sigue con su decil en cada punto
    assert not rp.por_deciles(ORDESA, 20, 'Ordesa', seed=1)[1]['una_clase']


@pytest.fixture(scope='module')
def ordesa_200():
    stats = {}
    rows, stats = rp.por_deciles(ORDESA, 200, 'Ordesa', seed=1, stats=stats)
    return rows, stats


def test_por_deciles_ordesa(ordesa_200):
    rows, stats = ordesa_200
    assert len(rows) == 200
    assert all(isinstance(r['decil'], int) for r in rows)
    cuenta = {}
    for r in rows:
        cuenta[r['decil']] = cuenta.get(r['decil'], 0) + 1
    esperado = rp.reparto_deciles(200, rp.cargar_deciles()['Ordesa'].keys())
    assert cuenta == {k: v for k, v in esperado.items() if v}
    assert sum(cuenta.values()) == 200
    assert stats['espacio'] == 'Ordesa'
    assert [d['decil'] for d in stats['deciles']] == list(range(1, 11))
    assert sum(d['salen'] for d in stats['deciles']) == 200
    assert stats['kept'] == 200
    # dentro de la caja y (con margen de ~10 m por la rejilla S2) en los polígonos de su decil
    decs = rp.cargar_deciles()['Ordesa']
    for r in rows:
        p = Point(r['lon'], r['lat'])
        assert ORDESA.contains(p)
        assert decs[r['decil']][0].distance(p) < 0.0002      # ~20 m en grados


def test_por_deciles_lejos_de_los_puntos_de_campo(ordesa_200):
    rows, _ = ordesa_200
    excluir = [(r['lon'], r['lat']) for r in rows[:60]]
    nuevos, st = rp.por_deciles(ORDESA, 200, 'Ordesa', seed=2, excluir=excluir, lejos_m=300)
    assert st['excluded_near'] > 0
    assert nuevos
    keep = rp.lejos_de([(r['lon'], r['lat']) for r in nuevos], excluir, 250)
    # el ajuste a la rejilla S2 mueve ≤ ~10 m: con 250 m de margen ninguno queda cerca
    assert len(keep) == len(nuevos)
