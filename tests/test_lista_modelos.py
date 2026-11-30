"""Pruebas de la lista de modelos Modelo 1…6 (30-11-2026): el catálogo y sus ficheros, el
número de cada uno por AUC, el tiempo estimado, dónde se puede usar cada uno, cuál se
recomienda en cada sitio, y los umbrales de color de la foto (los de ESRI, los de
siempre; los del PNOA, más bajos de tono y de saturación).

Se ejecutan con `python tests/test_lista_modelos.py`; no necesitan red (salvo la última,
que pregunta al PNOA y se omite sin conexión).
"""
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP))

import borreguil_pipeline as bp       # noqa: E402

AUC = {'pnoa_ir': 0.948, 'esri_ir': 0.945, 'esri_ir_sr': 0.937, 'pnoa': 0.857,
       'esri': 0.847, 'esri_sr': 0.833}


def test_los_seis_ficheros_estan_en_la_app_y_cada_uno_es_lo_que_dice():
    for clave, fichero, radar, foto, ir in bp.CATALOGO_MODELOS:
        ruta = APP / fichero
        assert ruta.exists(), fichero
        b = bp.load_model_bundle(ruta)
        feats = b['features']
        assert any(f in bp.S1_FEATS for f in feats) == radar, clave
        assert any(f in bp.CIR_FEATS for f in feats) == ir, clave
        assert (b.get('imagenes', 'esri') == 'pnoa') == (foto == 'pnoa'), clave
        assert abs(b['auc_groupkfold'] - AUC[clave]) < 0.002, (clave, b['auc_groupkfold'])
        assert bp.clave_de_fichero(fichero) == clave
        assert bp.clave_de_fichero(str(ruta)) == clave
    assert bp.clave_de_fichero('mi_zona.joblib') is None


def test_se_numeran_por_auc_de_mayor_a_menor():
    assert bp.numerar_modelos(AUC) == {'pnoa_ir': 1, 'esri_ir': 2, 'esri_ir_sr': 3,
                                       'pnoa': 4, 'esri': 5, 'esri_sr': 6}
    # sin los del PNOA, los demás suben
    sin = {k: v for k, v in AUC.items() if not k.startswith('pnoa')}
    assert bp.numerar_modelos(sin) == {'esri_ir': 1, 'esri_ir_sr': 2, 'esri': 3,
                                       'esri_sr': 4}


def test_el_tiempo_suma_lo_que_usa_cada_modelo():
    t = bp.TIEMPOS_100_PUNTOS
    base = t['relieve'] + t['optico'] + t['pureza']
    assert bp.segundos_por_100('esri_sr') == base + t['foto_esri']
    assert bp.segundos_por_100('esri') == base + t['foto_esri'] + t['radar']
    assert bp.segundos_por_100('pnoa_ir') == base + t['foto_pnoa'] + t['radar'] + t['infrarrojo']
    assert max(bp.segundos_por_100(c) for c, *_ in bp.CATALOGO_MODELOS) < 180


def test_donde_se_puede_usar_cada_uno_y_cual_se_recomienda():
    sitios = {  # (en España, hay infrarrojo): recomendado, los que valen
        (True, True): ('pnoa_ir', set(AUC)),                      # Sierra Nevada
        (True, False): ('pnoa', {'pnoa', 'esri', 'esri_sr'}),     # Ordesa
        (False, True): ('esri_ir', {'esri_ir', 'esri_ir_sr', 'esri', 'esri_sr'}),  # Portugal
        (False, False): ('esri', {'esri', 'esri_sr'}),            # Italia, Marruecos
    }
    for (esp, ir), (rec, valen) in sitios.items():
        assert bp.modelo_recomendado(esp, ir) == rec
        assert {c for c in AUC if bp.puede_usarse(c, esp, ir)} == valen, (esp, ir)
        assert bp.puede_usarse(rec, esp, ir)
    # sin saber si es España (sin red), no se para ningún modelo por el PNOA
    assert bp.puede_usarse('pnoa', None, False)
    assert bp.hay_infrarrojo_en(-3.35, 37.05) and not bp.hay_infrarrojo_en(7.30, 45.52)


def test_los_umbrales_de_esri_son_los_de_siempre():
    e = bp.UMBRALES_FOTO['esri']
    assert e == {'h_verde': (0.18, 0.45), 's_verde': 0.12, 'v_verde': 0.18,
                 's_brillo': 0.25, 'v_brillo': 0.30, 's_patron': 0.18, 'v_patron': 0.20,
                 's_roca': 0.20, 'v_roca': (0.20, 0.55)}
    p = bp.UMBRALES_FOTO['pnoa']
    assert set(p) == set(e)
    assert p['h_verde'][0] < e['h_verde'][0] and p['s_brillo'] < e['s_brillo']
    assert p['v_brillo'] > e['v_brillo']


def test_con_los_umbrales_del_pnoa_un_verde_apagado_cuenta_como_verde():
    import tempfile
    import numpy as np
    from PIL import Image
    bp._imports()
    # verde oliva claro, como el de la ortofoto de Andalucía 2022 (tono 0,12, poco saturado)
    import colorsys
    r, g, b = (int(255 * x) for x in colorsys.hsv_to_rgb(0.12, 0.25, 0.60))
    im = np.zeros((400, 500, 3), np.uint8)
    im[...] = (r, g, b)
    ruta = Path(tempfile.mkdtemp()) / 'pt_0000.jpg'
    Image.fromarray(im).save(ruta, quality=95)
    assert bp.img_features(ruta, 'esri')['frac_bgreen'] < 0.01
    assert bp.img_features(ruta, 'pnoa')['frac_bgreen'] > 0.9


def test_el_pnoa_solo_hay_en_espana():
    dentro = bp.hay_pnoa_en(-0.03, 42.65)          # Ordesa
    fuera = bp.hay_pnoa_en(7.30, 45.52)            # Gran Paradiso
    if dentro is None or fuera is None:
        print('    (sin conexión con el PNOA: se omite)')
        return
    assert dentro is True and fuera is False


def test_de_cuando_es_la_foto_del_pnoa():
    """El año de la ortofoto (paso 3, 30-11-2026): la autonómica con su año y el PNOA
    del IGN con el mes del vuelo; fuera de España, nada. Sin conexión, se omite."""
    import re
    sn = bp.ortofoto_pnoa_en(-3.35, 37.05)           # Sierra Nevada
    if sn is None:
        print('    (sin conexión con el PNOA: se omite)')
        return
    assert sn['ccaa'] == 'andalucia' and sn['fecha'] == '2022'
    assert bp.ortofoto_pnoa_en(-0.09, 42.70)['fecha'] == '2024'          # Ordesa
    ign = bp.ortofoto_pnoa_en(-3.95, 40.85)          # Peñalara: Madrid, sin autonómica
    assert ign['ccaa'] is None and re.fullmatch(r'20\d\d-\d\d', ign['fecha'] or ''), ign
    assert bp.ortofoto_pnoa_en(7.30, 45.52) is None   # Gran Paradiso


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
            print(f'  FALLO  {nombre}: {type(e).__name__}: {e}')
    print(f'{len(pruebas) - fallos}/{len(pruebas)} pruebas correctas')
    sys.exit(1 if fallos else 0)
