"""Pruebas de que las gráficas llevan sus datos cuando se les quita «borreguil» (i18n.py).

El 10-12-2026 la autora vio vacías las gráficas de «Las que más pesan, grupo a grupo»
(«PORQUE no se ven los graficos ahí?»): solo salía el eje. Desde el 30-11-2026, a las
gráficas con «borreguil» en algún texto o dato se les cambia por «pasto húmedo de alta
montaña» (i18n._wrap_altair); la gráfica traducida se rehacía con from_dict y se pasaba
a st.altair_chart, que solo recoge los datos que son tablas (DataFrame) y tira los que
la gráfica ya trae escritos, así que llegaba al navegador sin datos. Ahora la gráfica
traducida va por st.vega_lite_chart, que los conserva.

Se ejecutan con `python tests/test_graficas_con_datos.py` (o con pytest); no necesitan red.
"""
import json
import os
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP))
os.environ.setdefault('BORREGUIL_MODELOS_URL', '')

from streamlit.testing.v1 import AppTest      # noqa: E402

GUION = '''
import sys
sys.path.insert(0, {app!r})
import pandas as pd
import altair as alt
import streamlit as st
import i18n
i18n.install(st)
i18n.set_lang(st.session_state.get('idioma', 'es'))
caso = st.session_state.get('caso', 'capas')
if caso == 'capas':
    # Como «Diferencia estandarizada de medianas»: tres capas, cada una con sus datos,
    # y «borreguil» en los grupos y en el eje
    filas = pd.DataFrame({{'variable': ['Altitud', 'NDVI'], 'a': [-1.0, -1.0], 'b': [1.0, 1.0]}})
    puntos = pd.DataFrame({{'variable': ['Altitud', 'NDVI'], 'grupo': ['borreguil', 'borreguil'],
                           'dz': [0.8, -1.2]}})
    eje = alt.Axis(labelExpr="datum.value == 0 ? '0 · como no borreguil' : ''")
    st.altair_chart(alt.layer(
        alt.Chart(filas).mark_bar().encode(y='variable:N', x=alt.X('a:Q', axis=eje), x2='b:Q'),
        alt.Chart(pd.DataFrame({{'cero': [0.0]}})).mark_rule().encode(x='cero:Q'),
        alt.Chart(puntos).mark_circle().encode(
            y='variable:N', x='dz:Q',
            color=alt.Color('grupo:N', scale=alt.Scale(domain=['borreguil', 'no borreguil'],
                                                       range=['#43A047', '#E53935']))),
    ), width='stretch')
elif caso == 'sencilla':
    # Una sola gráfica con «borreguil» en los datos
    df = pd.DataFrame({{'grupo': ['borreguil', 'no borreguil'], 'n': [3, 5]}})
    st.altair_chart(alt.Chart(df).mark_bar().encode(x='n:Q', y='grupo:N'))
else:
    # Sin «borreguil»: va tal cual por st.altair_chart
    df = pd.DataFrame({{'variable': ['Altitud', 'NDVI'], 'peso': [0.3, 0.2]}})
    st.altair_chart(alt.Chart(df).mark_bar().encode(x='peso:Q', y='variable:N'))
'''


def _graficas(caso, idioma='es'):
    at = AppTest.from_string(GUION.format(app=str(APP)), default_timeout=60)
    at.session_state['caso'] = caso
    at.session_state['idioma'] = idioma
    at.run()
    assert not at.exception, at.exception
    return [e.proto for e in at.get('vega_lite_chart')]


def _nombres_usados(spec):
    """Los nombres de los datos a los que se refieren las capas de la gráfica."""
    usados = set()

    def recorrer(o):
        if isinstance(o, dict):
            d = o.get('data')
            if isinstance(d, dict) and 'name' in d:
                usados.add(d['name'])
            for v in o.values():
                recorrer(v)
        elif isinstance(o, list):
            for v in o:
                recorrer(v)
    recorrer(spec)
    return usados


def _comprobar_con_datos(proto):
    spec = json.loads(proto.spec)
    tiene = {d.name for d in proto.datasets if d.data.data}
    usados = _nombres_usados(spec)
    assert usados, 'la gráfica no se refiere a ningún dato'
    assert usados <= tiene, f'faltan datos: {sorted(usados - tiene)} (hay {sorted(tiene)})'
    return spec


def test_grafica_de_capas_con_borreguil_lleva_sus_datos():
    (g,) = _graficas('capas')
    spec = _comprobar_con_datos(g)
    texto = json.dumps(spec, ensure_ascii=False)
    assert 'orreguil' not in texto.lower()
    assert '0 · como no pasto húmedo de alta montaña' in texto
    # los datos también van traducidos, para que casen con la escala de colores
    assert ['pasto húmedo de alta montaña', 'no es pasto húmedo de alta montaña'] in [
        c.get('scale', {}).get('domain') for c in _colores(spec)]


def _colores(spec):
    out = []

    def recorrer(o):
        if isinstance(o, dict):
            enc = o.get('encoding')
            if isinstance(enc, dict) and isinstance(enc.get('color'), dict):
                out.append(enc['color'])
            for v in o.values():
                recorrer(v)
        elif isinstance(o, list):
            for v in o:
                recorrer(v)
    recorrer(spec)
    return out


def test_grafica_sencilla_con_borreguil_lleva_sus_datos():
    for idioma in ('es', 'en'):
        (g,) = _graficas('sencilla', idioma)
        _comprobar_con_datos(g)


def test_grafica_sin_borreguil_sigue_igual():
    (g,) = _graficas('sin')
    _comprobar_con_datos(g)


def test_sin_el_alto_por_defecto_de_altair():
    """La especificación se saca como lo hace Streamlit, sin el tema por defecto de
    Altair (300 × 300 px), que cambiaría el tamaño de las gráficas."""
    (g,) = _graficas('sencilla')
    vista = json.loads(g.spec).get('config', {}).get('view', {})
    assert 'continuousHeight' not in vista and 'continuousWidth' not in vista


if __name__ == '__main__':
    import inspect
    pruebas = [(n, f) for n, f in sorted(globals().items())
               if n.startswith('test_') and inspect.isfunction(f)]
    for n, f in pruebas:
        f()
        print('ok', n)
    print(f'{len(pruebas)} pruebas, todo correcto')
