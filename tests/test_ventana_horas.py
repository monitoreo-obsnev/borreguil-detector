"""Pruebas de la ventana que avisa de que la cuenta compartida de MonitorEO ha gastado las
horas de cálculo del mes (16-12-2026, la autora: «cuando eso le pase al usuario, que le
salga una ventana que se lo avise»).

La app real (AppTest) con un servicio de la cuenta compartida de mentira en este ordenador:
sin red, sin gastar horas y sin tocar los ajustes de quien las ejecuta. Se ejecutan con
`python tests/test_ventana_horas.py` (o con pytest).
"""
import json
import os
import sys
import tempfile
import threading
import types
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

APP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP))

import borreguil_pipeline as bp               # noqa: E402
import streamlit as st                        # noqa: E402
from streamlit.testing.v1 import AppTest      # noqa: E402

GASTADA = {'used_hours': 102.281, 'limit_hours': 100.0, 'left_hours': 0.0,
           'project_left_hours': 89473.89, 'resets': '2027-01-01', 'restricted': False}
BOTONES = ('horas_mi_cuenta', 'horas_sin_cuenta', 'horas_cerrar')


class _App:
    """La app abierta con el uso de la cuenta compartida que se le diga."""

    def __init__(self, uso, pantalla='analizar', lang='Español', rasterio=True, **estado):
        self.uso, self.pedidos = dict(uso), []
        yo = self

        class _H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                ruta = urlparse(self.path).path
                yo.pedidos.append(ruta)
                codigo, cuerpo = ((200, yo.uso) if ruta == '/usage' else
                                  (403, {'error': 'spent', 'code': 'spent'}))
                datos = json.dumps(cuerpo).encode()
                self.send_response(codigo)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(datos)))
                self.end_headers()
                self.wfile.write(datos)

        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), _H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.antes = {k: os.environ.get(k) for k in (
            'MONITOREO_BROKER', 'BORREGUIL_DATA_DIR', 'EE_SERVICE_ACCOUNT_KEY', 'GEE_PROJECT')}
        os.environ['MONITOREO_BROKER'] = f'http://127.0.0.1:{self.srv.server_address[1]}'
        os.environ['BORREGUIL_DATA_DIR'] = tempfile.mkdtemp(prefix='horas_')
        os.environ.pop('EE_SERVICE_ACCOUNT_KEY', None)
        os.environ.pop('GEE_PROJECT', None)
        # rasterio: que se pueda cargar (True) o que Windows lo bloquee (False)
        self.rasterio = sys.modules.get('rasterio')
        self.bp_rasterio = getattr(bp, 'rasterio', None)
        sys.modules['rasterio'] = types.ModuleType('rasterio') if rasterio else None
        st.cache_data.clear()
        st.cache_resource.clear()
        self.at = AppTest.from_file(str(APP / 'app.py'), default_timeout=300)
        self.at.session_state['pantalla'] = pantalla
        self.at.session_state['ui_lang'] = lang
        for k, v in estado.items():
            self.at.session_state[k] = v

    def __enter__(self):
        self.corre()
        return self

    def __exit__(self, *_):
        self.srv.shutdown()
        if self.rasterio is None:
            sys.modules.pop('rasterio', None)
        else:
            sys.modules['rasterio'] = self.rasterio
        if self.bp_rasterio is not None:          # el de verdad, para las demás pruebas
            bp.rasterio = self.bp_rasterio
        elif hasattr(bp, 'rasterio'):
            del bp.rasterio
        for k, v in self.antes.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        st.cache_data.clear()
        st.cache_resource.clear()

    def corre(self):
        self.at.run()
        assert not self.at.exception, [e.value for e in self.at.exception]

    def botones(self):
        """Los botones de la ventana que hay a la vista ([] si no está abierta)."""
        hay = {b.key: b for b in self.at.button}
        return [k for k in BOTONES if k in hay]

    def pulsa(self, clave):
        """Pulsa un botón. El de la ventana solo repite la ventana, y st.rerun() la app
        entera: AppTest lo ejecuta todo seguido; una pasada más deja el árbol limpio."""
        next(b for b in self.at.button if b.key == clave).click()
        self.corre()

    def texto(self):
        return '\n'.join(str(x.value) for x in (*self.at.markdown, *self.at.caption,
                                                 *self.at.warning))


def test_al_entrar_en_analizar_sale_una_vez():
    with _App(GASTADA) as a:
        assert a.botones() == list(BOTONES)
        t = a.texto()
        assert '102,281 horas' in t and '100,000' in t and '1 de enero de 2027' in t
        assert 'Usar mi cuenta' in t and 'Seguir sin cuenta' in t
        a.corre()                       # otra pasada (cualquier clic): no vuelve a salir
        assert a.botones() == []


def test_en_ingles():
    with _App(GASTADA, lang='English') as a:
        t = a.texto()
        assert '102.281 computing hours' in t and '1 January 2027' in t
        assert 'Use my account' in t and 'Continue without an account' in t
        assert 'horas de cálculo' not in t


def test_con_horas_no_sale():
    for uso in ({**GASTADA, 'used_hours': 3.5, 'left_hours': 96.5},
                {'error': 'raro'}):            # o si no se sabe cuántas quedan
        with _App(uso) as a:
            assert a.botones() == []


def test_si_las_han_gastado_entre_todos_lo_dice():
    with _App({**GASTADA, 'left_hours': 40.0, 'project_left_hours': 0.0}) as a:
        assert a.botones() == list(BOTONES)
        assert 'La cuenta compartida de MonitorEO ha gastado las horas' in a.texto()
        assert 'Este ordenador ha gastado' not in a.texto()


def test_en_el_inicio_no_sale_hasta_que_hace_falta():
    with _App(GASTADA, pantalla='inicio') as a:
        assert a.botones() == []
        a.pulsa('probar_ejemplo')
        assert a.botones() == list(BOTONES)
        # y el ejemplo no ha empezado
        assert 'rows' not in a.at.session_state
        assert '_analisis_en_marcha' not in a.at.session_state


def test_al_pulsar_analizar_vuelve_a_salir_y_no_empieza():
    with _App(GASTADA, _horas_avisadas=True, _pedir_ejemplo=True) as a:
        assert a.botones() == list(BOTONES)
        assert 'rows' not in a.at.session_state


def test_se_pregunta_otra_vez_al_analizar():
    """Las horas se preguntan como mucho cada 5 minutos, pero al analizar, en el momento."""
    with _App({**GASTADA, 'used_hours': 99.9, 'left_hours': 0.1}) as a:
        assert a.botones() == []
        a.uso = dict(GASTADA)           # se acaban entre medias
        a.corre()
        assert a.botones() == []
        a.at.session_state['_pedir_ejemplo'] = True
        a.corre()
        assert a.botones() == list(BOTONES)


def test_usar_mi_cuenta_la_elige_y_no_insiste():
    with _App(GASTADA) as a:
        a.pulsa('horas_mi_cuenta')
        a.corre()
        assert a.at.session_state['cuenta'] == 'mia'
        assert a.at.session_state['pantalla'] == 'analizar'
        assert any(x.key == 'gee_proyecto' for x in a.at.text_input)
        assert a.botones() == []


def test_con_mi_cuenta_o_sin_cuenta_no_sale():
    with _App(GASTADA, cuenta='mpc') as a:
        assert a.botones() == []
    with _App(GASTADA, cuenta='mia', gee_proyecto='ee-prueba') as a:
        assert a.botones() == []


def test_donde_windows_bloquea_rasterio_no_ofrece_seguir_sin_cuenta():
    with _App(GASTADA, rasterio=False) as a:
        assert a.botones() == ['horas_mi_cuenta', 'horas_cerrar']
        assert 'no se puede seguir sin cuenta' in a.texto()


def test_el_mapa_y_las_variables_tambien_avisan():
    """Leer las variables y hacer el mapa: si Earth Engine no arranca, la ventana (solo con
    «Usar mi cuenta»: el mapa no se hace sin Earth Engine) en vez del error."""
    texto = (APP / 'app.py').read_text(encoding='utf-8')
    assert texto.count("and ventana_horas_gastadas('mapa', comprobar=True)):") == 2


if __name__ == '__main__':
    pruebas = [(n, f) for n, f in sorted(globals().items())
               if n.startswith('test_') and callable(f)]
    fallos = 0
    for nombre, f in pruebas:
        try:
            f()
            print(f'  ok     {nombre}')
        except Exception as e:                      # noqa: BLE001
            fallos += 1
            print(f'  FALLO  {nombre}: {type(e).__name__}: {str(e)[:600]}')
    print(f'{len(pruebas) - fallos}/{len(pruebas)} pruebas correctas')
    sys.exit(1 if fallos else 0)
