"""Pruebas del color del porcentaje (16-12-2026, la autora: «a veces con probabilidades muy
bajas de borreguil, el número de % sale en verde, esto puede confundir»).

El % va en verde solo si la probabilidad llega al corte, y en rojo si no, aunque la
revisión o la etiqueta de campo digan lo contrario que el modelo. El resultado («Borreguil
verificado») sigue con su color. En la ficha de «2 · Revisar», en su tabla y en el globo
del mapa. Sin red. Se ejecutan con `python tests/test_color_porcentaje.py` (o con pytest).
"""
import os
import re
import sys
import tempfile
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP))

import borreguil_pipeline as bp               # noqa: E402
from streamlit.testing.v1 import AppTest      # noqa: E402

VERDE, ROJO = '#7FD483', '#F28B88'            # el %
BOLA_VERDE, BOLA_ROJA = '#43A047', '#E53935'  # el resultado y la bola de la barra

# (ID, etiqueta de campo o revisión, probabilidad, color del %, color del resultado)
CASOS = [('si_muy_bajo', 'si', 0.03, ROJO, BOLA_VERDE),
         ('no_muy_alto', 'no', 0.95, VERDE, BOLA_ROJA),
         ('si_alto', 'si', 0.91, VERDE, BOLA_VERDE),
         ('no_bajo', 'no', 0.04, ROJO, BOLA_ROJA),
         ('modelo_alto', '', 0.88, VERDE, BOLA_VERDE),
         ('modelo_posible', '', 0.55, VERDE, BOLA_VERDE),
         ('modelo_incierto', '', 0.42, ROJO, BOLA_ROJA),
         ('modelo_bajo', '', 0.02, ROJO, BOLA_ROJA)]


def puntos(umbral=0.5):
    out = []
    for i, (nombre, campo, p, _c, _r) in enumerate(CASOS):
        r = {'ID': nombre, 'lat': 37.05 + i / 500, 'lon': -3.30, 'rf_proba': p,
             'elev_dem_m': 2700.0, 'slope_deg': 8.0, 'ndvi_late': 0.4, 'clre_late': 0.5}
        if campo:
            r['Borreguil'] = campo
        r['decision'] = bp.decide(r, umbral)
        out.append(r)
    return out


def abrir(lang='Español', umbral=0.5):
    antes = {k: os.environ.get(k) for k in ('BORREGUIL_DATA_DIR', 'MONITOREO_BROKER',
                                            'BORREGUIL_MODELOS_URL')}
    os.environ['BORREGUIL_DATA_DIR'] = tempfile.mkdtemp(prefix='color_')
    os.environ['MONITOREO_BROKER'] = 'http://127.0.0.1:9'     # que no gaste horas de nadie
    os.environ['BORREGUIL_MODELOS_URL'] = ''
    try:
        at = AppTest.from_file(str(APP / 'app.py'), default_timeout=600)
        at.session_state['rows'] = puntos(umbral)
        at.session_state['work'] = Path(tempfile.mkdtemp(prefix='color_w_'))
        at.session_state['info'] = {}
        at.session_state['ui_lang'] = lang
        at.session_state['eff_threshold'] = umbral
        at.run()
        assert not at.exception, [e.value for e in at.exception]
        yield at
    finally:
        for k, v in antes.items():
            os.environ.pop(k, None) if v is None else os.environ.update({k: v})


def _html(at):
    return [str(getattr(e.proto, 'body', '') or '') for e in at.get('html')]


def _ficha(at):
    f = [t for t in _html(at) if 'font-size:68px' in t]
    assert len(f) == 1, len(f)
    f = f[0]
    return {'resultado': re.search(r'width:16px;height:16px;border-radius:50%;'
                                   r'background:(#\w+)', f)[1],
            'color': re.search(r'font-size:68px;.*?color:(#\w+)">', f)[1],
            'pct': re.search(r'font-size:68px;.*?>(\d+) %<', f)[1],
            'bola': re.search(r'width:18px;height:18px;border-radius:50%;background:(#\w+)',
                              f)[1],
            'corte': float(re.search(r'#4A2424 0 ([\d.]+)%', f)[1])}


def test_el_color_sale_de_la_probabilidad_y_del_corte():
    assert bp.llega_al_corte(0.5, 0.5) is True and bp.llega_al_corte(0.499, 0.5) is False
    # con el umbral por encima de 0,700, el corte es 0,700 (como decide())
    assert bp.llega_al_corte(0.72, 0.8) is True and bp.llega_al_corte(0.69, 0.8) is False
    assert bp.llega_al_corte(0.35, 0.3) is True
    for nada in (None, '', float('nan'), 'x'):
        assert bp.llega_al_corte(nada, 0.5) is None
    assert bp.llega_al_corte(0.6, None) is True and bp.llega_al_corte(0.4, None) is False


def test_sin_etiqueta_el_color_coincide_con_lo_que_decide_el_modelo():
    import point_profile as pp
    for u in (0.30, 0.45, 0.50, 0.70, 0.80):
        for k in range(0, 101):
            r = {'rf_proba': k / 100}
            assert (bp.llega_al_corte(k / 100, u)
                    is pp.is_borreguil_decision(bp.decide(r, u))), (k, u)


def test_el_globo_del_mapa():
    for r, (nombre, _campo, p, color, _res) in zip(puntos(), CASOS):
        si = bp._txt(r.get('decision')) in ('BORREGUIL VERIFICADO', 'BORREGUIL PROBABLE',
                                            'POSIBLE BORREGUIL')
        h = bp.popup_html(r, oscuro=True, es_borreguil=si, umbral=0.5)
        assert f'line-height:1.05;color:{color}">{p * 100:.0f} %' in h, nombre
        # el resultado, con su color de siempre
        assert f'<strong style="color:{"#A5D6A7" if si else "#F5A3A1"}">' in h, nombre
    h = bp.popup_html({'ID': 'x', 'decision': 'BORREGUIL VERIFICADO'}, oscuro=True,
                      es_borreguil=True, umbral=0.5)
    assert 'color:#AEB6BE">—' in h            # sin probabilidad, en gris


def test_la_ficha_de_revisar():
    for lang in ('Español', 'English'):
        for at in abrir(lang):
            at.button_group(key='rev_filtro').set_value('todos')
            at.run()
            for nombre, _campo, p, color, resultado in CASOS:
                at.radio(key='rev_lista').set_value(nombre)
                at.run()
                assert not at.exception, [e.value for e in at.exception]
                f = _ficha(at)
                assert f['pct'] == f'{p * 100:.0f}', (nombre, f)
                assert f['color'] == color, (nombre, f)
                assert f['resultado'] == resultado, (nombre, f)
                assert f['bola'] == (BOLA_VERDE if color == VERDE else BOLA_ROJA), (nombre, f)


def test_la_tabla_de_revisar():
    for at in abrir():
        d = next(d for d in at.dataframe if d.key == 'results_table')
        estilos = d.proto.arrow_data.styler.styles
        cols = list(d.value.columns)
        k = cols.index('Probabilidad')
        for i, (nombre, _campo, _p, color, _res) in enumerate(CASOS):
            regla = re.search(rf'#T_\w+_row{i}_col{k}\b[^{{]*\{{([^}}]*)\}}', estilos)
            assert regla and color in regla[1].replace(' ', ''), (nombre, regla and regla[1])


def test_con_el_umbral_alto_la_barra_el_color_y_el_resultado_dicen_lo_mismo():
    for at in abrir(umbral=0.80):
        at.button_group(key='rev_filtro').set_value('todos')
        at.run()
        at.radio(key='rev_lista').set_value('modelo_alto')
        at.run()
        assert _ficha(at)['corte'] == 70.0
        at.radio(key='rev_lista').set_value('modelo_posible')
        at.run()
        assert _ficha(at)['color'] == ROJO


if __name__ == '__main__':
    pruebas = [(k, v) for k, v in list(globals().items())
               if k.startswith('test_') and callable(v)]
    mal = 0
    for nombre, f in pruebas:
        try:
            f()
            print('ok    ', nombre)
        except Exception as e:                # noqa: BLE001
            mal += 1
            print('FALLO ', nombre, '->', type(e).__name__, str(e)[:400])
    print(f'{len(pruebas) - mal}/{len(pruebas)} pruebas correctas')
    sys.exit(1 if mal else 0)
