"""El área protegida elegida en la lista de sugerencias (OpenStreetMap), sin red.

30-11-2026, la autora: «que la opción de OSM te salga con el desplegable de las opciones
cuando vas escribiendo». La app recibe el nombre y el número de OpenStreetMap del área
elegida y busca ESA (study_area.nombre_con_osm → resolve).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import study_area as sa                                    # noqa: E402
from shapely.geometry import box                           # noqa: E402


def test_nombre_con_osm_y_separar():
    n = sa.nombre_con_osm('Parque Nacional de Sierra Nevada', 'R4829086')
    assert n == 'osm:R4829086|Parque Nacional de Sierra Nevada'
    assert sa.separar_osm(n) == ('R4829086', 'Parque Nacional de Sierra Nevada')
    # sin elegir en la lista, o con algo que no es un número de OSM: el nombre sin más
    assert sa.nombre_con_osm('Ordesa', None) == 'Ordesa'
    assert sa.nombre_con_osm('Ordesa', 'N123') == 'Ordesa'          # un punto no vale
    assert sa.nombre_con_osm('Ordesa', 'R12; DROP') == 'Ordesa'
    assert sa.nombre_con_osm('', 'R1') == ''
    assert sa.separar_osm('Ordesa') == (None, 'Ordesa')
    assert sa.separar_osm('osm:X1|a') == (None, 'osm:X1|a')


def test_resolve_busca_el_area_elegida(monkeypatch):
    pedidos = []

    def por_numero(ref):
        pedidos.append(('numero', ref))
        return box(-3.5, 36.9, -2.9, 37.2), {'display_name': 'Parque Nacional de Sierra '
                                                             'Nevada, Andalucía, España'}

    def por_nombre(nombre, limit=8):
        pedidos.append(('nombre', nombre))
        return None, None

    monkeypatch.setattr(sa, 'fetch_nominatim_osm', por_numero)
    monkeypatch.setattr(sa, 'fetch_nominatim', por_nombre)
    geom, info = sa.resolve(None, None, 'osm:R4829086|Parque Nacional de Sierra Nevada')
    assert geom is not None and info['osm_id'] == 'R4829086'
    assert info['source'] == 'OpenStreetMap (Nominatim)'
    assert pedidos == [('numero', 'R4829086')]            # sin buscar otra por el nombre


def test_resolve_si_no_esta_busca_por_el_nombre(monkeypatch):
    pedidos = []
    monkeypatch.setattr(sa, 'fetch_nominatim_osm',
                        lambda ref: (pedidos.append(('numero', ref)), (None, None))[1])
    monkeypatch.setattr(sa, 'fetch_nominatim',
                        lambda nombre, limit=8: (pedidos.append(('nombre', nombre)),
                                                 (box(0, 0, 1, 1), {'display_name': 'x'}))[1])
    geom, info = sa.resolve(None, None, 'osm:W123|Algún parque')
    assert geom is not None and info['source'] == 'Nominatim'
    assert pedidos == [('numero', 'W123'), ('nombre', 'Algún parque')]
    # el nombre escrito sin elegir: directamente por el nombre
    pedidos.clear()
    sa.resolve(None, None, 'Parque Natural de Sierra Nevada')
    assert pedidos == [('nombre', 'Parque Natural de Sierra Nevada')]
