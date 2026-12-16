"""Prueba del final de la revisión en «2 · Revisar» (16-12-2026, la autora: «cuando acabes de
revisar los puntos que te aparezca Siguiente --> 3. Hacer el mapa»): el botón sale junto al
formulario al guardar el último punto, no antes, y lleva a «3 · Hacer el mapa».

La app real (AppTest), sin red. Se ejecuta con `python tests/test_fin_revision.py` (o con
pytest).
"""
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_color_porcentaje as base          # noqa: E402
from streamlit.testing.v1 import element_tree as _et          # noqa: E402


def _estados_sin_los_retirados(self):
    """Tras un st.rerun(), AppTest conserva los controles de la pasada interrumpida, que ya
    no existen; el navegador los habría retirado (como en pantalla_revision.py)."""
    from streamlit.proto.WidgetStates_pb2 import WidgetStates
    ws = WidgetStates()
    for nodo in self:
        try:
            w = _et.get_widget_state(nodo)
        except KeyError:
            continue
        if w is not None:
            ws.widgets.append(w)
    return ws


def _boton(at, clave):
    return next((b for b in at.button if b.key == clave), None)


def _pulsar(at, clave):
    """Pulsa el botón y deja la pantalla como la vería el navegador (otra pasada quita lo
    que AppTest guarda de la interrumpida)."""
    _boton(at, clave).click()
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    at.run()
    assert not at.exception, [e.value for e in at.exception]


def _fin(at):
    return [t for t in base._html(at) if 'rev-fin' in t and '<style' not in t]


def test_el_boton_sale_al_guardar_el_ultimo_y_lleva_al_mapa():
    for lang, rotulo, frase in (
            ('Español', 'Siguiente → 3 · Hacer el mapa', 'Has revisado todos los puntos (3).'),
            ('English', 'Next → 3 · Make the map', 'You have reviewed all the points (3).')):
        todos, estados = base.puntos, _et.ElementTree.get_widget_states
        _et.ElementTree.get_widget_states = _estados_sin_los_retirados
        base.puntos = lambda umbral=0.5: todos(umbral)[4:7]      # tres, sin etiqueta
        try:
            for at in base.abrir(lang):
                at.session_state['pantalla'] = 'revisar'
                at.run()
                for hechos in range(3):
                    assert _boton(at, 'rev_siguiente_mapa') is None and not _fin(at), hechos
                    # (en la demo se pasa solo al siguiente; «No» a todo)
                    next(r for r in at.radio
                         if (r.key or '').startswith('rev_es_')).set_value('no')
                    _pulsar(at, 'rev_guardar')
                b = _boton(at, 'rev_siguiente_mapa')
                assert b is not None and b.label == rotulo, b and b.label
                assert len(_fin(at)) == 1 and frase in _fin(at)[0], _fin(at)
                # deshacer el último: vuelve a quedar uno sin revisar y el botón se va
                _pulsar(at, 'rev_deshacer')
                assert _boton(at, 'rev_siguiente_mapa') is None
                next(r for r in at.radio
                     if (r.key or '').startswith('rev_es_')).set_value('no')
                _pulsar(at, 'rev_guardar')
                _pulsar(at, 'rev_siguiente_mapa')
                assert at.session_state['pantalla'] == 'mapa'
        finally:
            base.puntos = todos
            _et.ElementTree.get_widget_states = estados


if __name__ == '__main__':
    try:
        test_el_boton_sale_al_guardar_el_ultimo_y_lleva_al_mapa()
        print('1/1 pruebas correctas')
    except Exception as e:                    # noqa: BLE001
        print('FALLO ->', type(e).__name__, str(e)[:700])
        raise
