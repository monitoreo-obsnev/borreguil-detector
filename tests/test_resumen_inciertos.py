"""Pruebas de los inciertos en las tarjetas del resumen de Resultados (16-12-2026, la
autora: «en el resumen se incluyen los inciertos?» y «Sí, añádelos»): pasto húmedo, no pasto
húmedo e inciertos suman todos los puntos.

La app real (AppTest), sin red. Se ejecutan con `python tests/test_resumen_inciertos.py` (o
con pytest).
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


def puntos(probas, etiquetas=None, umbral=0.5, dudosos=()):
    out = []
    for i, p in enumerate(probas):
        r = {'ID': f'p{i}', 'lat': 37.05 + i / 500, 'lon': -3.30, 'rf_proba': p,
             'elev_dem_m': 2700.0, 'slope_deg': 8.0, 'ndvi_late': 0.4, 'clre_late': 0.5}
        if etiquetas and etiquetas[i]:
            r['Borreguil'] = etiquetas[i]
        if i in dudosos:
            r['Duda'] = 'si'
        r['decision'] = bp.decide(r, umbral)
        out.append(r)
    return out


def tarjetas(rows, lang='Español', umbral=0.5, info=None):
    """[(rótulo, cifra, línea)] de las tarjetas del resumen."""
    antes = {k: os.environ.get(k) for k in ('BORREGUIL_DATA_DIR', 'MONITOREO_BROKER',
                                            'BORREGUIL_MODELOS_URL')}
    os.environ['BORREGUIL_DATA_DIR'] = tempfile.mkdtemp(prefix='inc_')
    os.environ['MONITOREO_BROKER'] = 'http://127.0.0.1:9'     # que no gaste horas de nadie
    os.environ['BORREGUIL_MODELOS_URL'] = ''
    try:
        at = AppTest.from_file(str(APP / 'app.py'), default_timeout=600)
        at.session_state['rows'] = rows
        at.session_state['work'] = Path(tempfile.mkdtemp(prefix='inc_w_'))
        at.session_state['info'] = info or {}
        at.session_state['ui_lang'] = lang
        at.session_state['eff_threshold'] = umbral
        at.run()
        assert not at.exception, [e.value for e in at.exception]
        assert [b for b in at.button if b.key == 'res_modelo']     # «Modelo usado», la última
        return [m for e in at.get('html') for m in re.findall(
            r'<div class="res-tarjeta"><span class="r">(.*?)</span><span class="v"[^>]*>(.*?)'
            r'</span><span class="s">(.*?)</span></div>', str(e.proto.body))]
    finally:
        for k, v in antes.items():
            os.environ.pop(k, None) if v is None else os.environ.update({k: v})


# los 30 de la semilla 1: 11 sí (4 probables y 7 posibles), 8 inciertos y 11 no
PROBAS = [0.9] * 4 + [0.6] * 7 + [0.35] * 8 + [0.1] * 11


def test_si_no_e_inciertos_suman_todos_los_puntos():
    for lang, rotulos, linea in (
            ('Español', ['Pastos húmedos de alta montaña', 'Sin pasto húmedo de alta montaña',
                         'Inciertos'], 'probabilidad entre 0,200 y 0,500'),
            ('English', ['Alpine wet meadows', 'No alpine wet meadow', 'Uncertain'],
             'probability between 0.200 and 0.500')):
        t = tarjetas(puntos(PROBAS), lang)
        assert [x[0] for x in t[:3]] == rotulos and len(t) == 4, t
        assert [x[1] for x in t[:3]] == ['11', '11', '8'], t
        assert t[2][2] == linea, t


def test_sin_inciertos_la_tarjeta_dice_cero():
    t = tarjetas(puntos([0.9] * 3 + [0.1] * 2))
    assert [x[1] for x in t[:3]] == ['3', '2', '0'], t


def test_el_corte_es_el_del_analisis():
    t = tarjetas(puntos([0.9, 0.75, 0.6, 0.35, 0.1], umbral=0.8), umbral=0.8)
    assert [x[1] for x in t[:3]] == ['2', '1', '2'], t
    assert t[2][2] == 'probabilidad entre 0,200 y 0,700', t


def test_los_dudosos_y_los_que_no_tienen_prediccion_se_dicen_aparte():
    t = tarjetas(puntos([0.9, 0.35, 0.1, 0.8, float('nan'), float('nan')], dudosos=(3,)))
    assert [x[1] for x in t[:3]] == ['1', '1', '1'], t
    assert t[2][2] == ('probabilidad entre 0,200 y 0,500 · aparte, 1 dudoso · '
                       'aparte, 2 sin predicción'), t


def _con_campo(probas, etiquetas):
    rows = puntos(probas, etiquetas)
    con = [(p, e) for p, e in zip(probas, etiquetas) if e]
    return rows, {'evaluacion': {'etiqueta': [int(e == 'si') for _, e in con],
                                 'partida': [p for p, _ in con], 'propio': None}}


def test_con_etiquetas_de_campo_solo_si_quedan_puntos_sin_etiqueta():
    rows, info = _con_campo([0.9, 0.35, 0.1], ['si', 'si', 'no'])
    t = tarjetas(rows, info=info)
    assert [x[0] for x in t] == ['Pastos húmedos de alta montaña de campo',
                                 'Sin pasto húmedo de alta montaña', 'Acierto con tus puntos'], t
    rows, info = _con_campo([0.9, 0.35, 0.1, 0.4], ['si', '', 'no', ''])
    t = tarjetas(rows, info=info)
    assert len(t) == 4 and t[2][:2] == ('Inciertos', '2'), t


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
            print('FALLO ', nombre, '->', type(e).__name__, str(e)[:700])
    print(f'{len(pruebas) - mal}/{len(pruebas)} pruebas correctas')
    sys.exit(1 if mal else 0)
