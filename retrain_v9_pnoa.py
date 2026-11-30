"""
retrain_v9_pnoa.py — Los modelos con la ortofoto del PNOA (30-11-2026).

Lo pidieron los jefes de Bea: además de los modelos de ahora, cuyas 12 variables de la
foto aérea salen de ESRI World Imagery, dos con esas variables leídas del PNOA:

    Sentinel-1 y 2 + relieve + PNOA visible                  (como «General»)
    Sentinel-1 y 2 + relieve + PNOA visible + infrarrojo     (como «Con infrarrojo»)

Los datos son los de los modelos v8 (classification_v7.csv: 796 puntos de Sierra
Nevada, radar de Earth Engine, sin TWI) y la misma receta: una variable por grupo de
las que dicen lo mismo (retrain_v6_grupos.una_por_grupo) y validación por cuencas con
5 semillas (retrain_v7_s1gee.evaluar). Solo cambian las variables de la foto: se
descarga el PNOA de cada punto con bp.fetch_pnoa_imgs (en Sierra Nevada, la ortofoto
de Andalucía 2022 de la REDIAM, 0,25 m; si falla, el PNOA-MA nacional) y se calculan
con bp.compute_img_features, igual que en la app. El infrarrojo es el mismo de los
modelos de ahora (Andalucía 2022).

Con los umbrales de color propios del PNOA (bp.UMBRALES_FOTO['pnoa']): con los de ESRI
el verde de 371 de los 390 borreguiles salía en cero. Se calcularon con estas mismas
imágenes y las de ESRI (../imgs_v5, las del entrenamiento) para que cada máscara marque
la misma parte de los píxeles que con ESRI; ver calibrar_umbrales_pnoa() más abajo.

Sin versión sin radar: «todo el mundo tiene Earth Engine» (Bea, 30-11-2026).

    py -X utf8 retrain_v9_pnoa.py            # descarga, compara ESRI y PNOA
    py -X utf8 retrain_v9_pnoa.py --guardar  # además, entrena y guarda los 2 modelos
    py -X utf8 retrain_v9_pnoa.py --calibrar # vuelve a calcular los umbrales del PNOA
    py -X utf8 retrain_v9_pnoa.py --tabla-app # la tabla de la app con la foto del PNOA

Las imágenes quedan en ../imgs_pnoa_v9 (no se vuelven a descargar), la tabla con las
variables del PNOA en ../classification_v9_pnoa.csv y los modelos en ../modelos_pnoa
(NO en la carpeta de la app: se añaden a la app en otro paso).
"""
import csv
import json
import os
import sys
import time

import numpy as np
from sklearn.metrics import roc_auc_score

import borreguil_pipeline as bp
import retrain_v5_win as rt
import retrain_v6_grupos as rg   # noqa: F401  (lo usa r7.evaluar)
import retrain_v7_s1gee as r7

CARPETA_IMGS = os.path.join(rt.BASE, 'imgs_pnoa_v9')
CSV_PNOA = os.path.join(rt.BASE, 'classification_v9_pnoa.csv')
SALIDA = os.path.join(rt.BASE, 'modelos_pnoa')
# Las variables de la foto aérea que usan los modelos (las 12 primeras de FEATURES_RF)
VARS_FOTO = ['frac_bgreen', 'exg_mean', 'glcm_homog', 'glcm_contrast', 'edge_density',
             'laplacian_var', 'vegcontrast', 'surr_rock', 'granul_5', 'largest_frac',
             'matorral_score', 'n_components']
ZONA = ('Sierra Nevada (Andalucía) — v9: 796 pts, radar de Earth Engine, sin TWI, una '
        'variable por grupo, presencia/ausencia, foto aérea del PNOA')
MODELOS = (('rf_sierra_nevada_pnoa.joblib', rt.F50, ZONA),
           ('rf_sierra_nevada_pnoa_cir.joblib', rt.F56, ZONA + ' + CIR 0,25 m'))


def con_pnoa(v7):
    """Las filas de v7 con las variables de la foto aérea leídas del PNOA."""
    assert all(v in rt.F50 for v in VARS_FOTO), 'cambiaron las variables de la foto'
    if os.path.exists(CSV_PNOA):
        print(f'Tabla del PNOA ya hecha: {os.path.relpath(CSV_PNOA, rt.BASE)}')
        return r7.leer(CSV_PNOA), None
    filas = [dict(r, lon=float(r['lon']), lat=float(r['lat'])) for r in v7]
    t0 = time.time()
    bp.fetch_pnoa_imgs(filas, CARPETA_IMGS)
    t_desc = time.time() - t0
    bp.compute_img_features(filas, CARPETA_IMGS, fuente='pnoa')
    sin = sum(1 for f in filas if not f.get('_img'))
    assert sin < len(filas) / 10, f'{sin} puntos sin imagen: revisa la descarga'
    print(f'  {len(filas) - sin} de {len(filas)} puntos con imagen del PNOA '
          f'({t_desc:.0f} s de descarga)')
    salida = []
    for orig, f in zip(v7, filas):
        n = dict(orig)
        for k in VARS_FOTO:
            n[k] = f.get(k, '')
        salida.append(n)
    with open(CSV_PNOA, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(salida[0].keys()))
        w.writeheader()
        w.writerows(salida)
    return r7.leer(CSV_PNOA), t_desc


def calibrar_umbrales_pnoa():
    """Cómo se calcularon bp.UMBRALES_FOTO['pnoa'] (30-11-2026): con 1500 píxeles al
    azar de cada foto (300 × 300 centrales, sin el círculo del punto), de ESRI y del
    PNOA en los 796 sitios, cada umbral del PNOA es el valor que deja por debajo la
    misma parte de píxeles que el de ESRI (cuantiles). Después se ajusta la saturación
    de cada máscara para que marque exactamente la misma parte que con ESRI. Solo
    escribe los valores: copiarlos a mano en borreguil_pipeline.py."""
    from PIL import Image
    rng = np.random.default_rng(0)

    def muestras(carpeta):
        out = [[], [], []]
        for i in range(796):
            im = Image.open(os.path.join(carpeta, f'pt_{i:04d}.jpg')).convert('RGB')
            w, h = im.size
            c = np.array(im.crop((w // 2 - 150, h // 2 - 150, w // 2 + 150, h // 2 + 150)))
            hh, ss, vv = bp.hsv(c)
            m = np.ones(hh.shape, bool)
            m[138:162, 138:162] = False
            idx = rng.choice(m.sum(), 1500, replace=False)
            for lista, x in zip(out, (hh, ss, vv)):
                lista.append(x[m][idx])
        return [np.concatenate(x) for x in out]
    EH, ES, EV = muestras(os.path.join(rt.BASE, 'imgs_v5'))
    PH, PS, PV = muestras(CARPETA_IMGS)

    def q(t, a, b):
        return float(np.quantile(b, (a < t).mean()))

    def frac(H, S, V, hr, s, v):
        return ((H > hr[0]) & (H < hr[1]) & (S > s) & (V > v)).mean()
    e = bp.UMBRALES_FOTO['esri']
    hr = (q(e['h_verde'][0], EH, PH), q(e['h_verde'][1], EH, PH))
    res = {'h_verde': hr}
    for mascara in ('verde', 'brillo', 'patron'):
        objetivo = frac(EH, ES, EV, e['h_verde'], e['s_' + mascara], e['v_' + mascara])
        v = q(e['v_' + mascara], EV, PV)
        lo, hi = 0.0, 1.0
        for _ in range(40):
            s = (lo + hi) / 2
            lo, hi = (s, hi) if frac(PH, PS, PV, hr, s, v) > objetivo else (lo, s)
        res['s_' + mascara], res['v_' + mascara] = s, v
    print({k: np.round(v, 3) for k, v in res.items()})


def parecido(v7, pnoa):
    """Cuánto se parecen las variables de la foto con ESRI y con el PNOA."""
    print('\nVariables de la foto: ESRI frente a PNOA (correlación y medianas)')
    for k in VARS_FOTO:
        a = np.array([rt.to_f(r.get(k)) for r in v7], dtype=float)
        b = np.array([rt.to_f(r.get(k)) for r in pnoa], dtype=float)
        ok = ~(np.isnan(a) | np.isnan(b))
        r = np.corrcoef(a[ok], b[ok])[0, 1] if ok.sum() > 2 else float('nan')
        print(f'  {k:16s} r {r:6.3f} · mediana ESRI {np.nanmedian(a):9.3f} · '
              f'PNOA {np.nanmedian(b):9.3f}')


def comparar(v7, pnoa, train, y, groups):
    res = {}
    for nombre, todas in (('General (visible)', rt.F50), ('Con infrarrojo', rt.F56)):
        for foto, filas in (('ESRI', v7), ('PNOA', pnoa)):
            feats, auc, sd, _ = r7.evaluar(filas, todas, train, y, groups)
            res[(nombre, foto)] = (auc, sd, feats)
            print(f'  {nombre:18s} {foto}: {len(feats)} variables · AUC {auc:.3f} ± {sd:.3f}')
    return res


def guardar(pnoa, train, y, groups, res):
    os.makedirs(SALIDA, exist_ok=True)
    ref = rt.compute_ref_stats(pnoa)
    ref['source'] = 'classification_v9_pnoa.csv — Sierra Nevada v9 (796 pts, foto del PNOA)'
    y_all = np.array([1 if r.get('gt_borreguil') == 'si'
                      else 0 if r.get('gt_borreguil') == 'no' else -1 for r in pnoa])
    resumen = {}
    for (fich, todas, zona), nombre in zip(MODELOS, ('General (visible)', 'Con infrarrojo')):
        auc, sd, feats = res[(nombre, 'PNOA')]
        X, med = rt.build(pnoa, feats)
        clf = rt.rf()
        clf.fit(X[train], y)
        lab = y_all != -1
        auc_train = roc_auc_score(y_all[lab], clf.predict_proba(X)[:, 1][lab])
        bundle = {
            'model': clf, 'features': feats, 'medians': med.tolist(),
            'auc_groupkfold': round(float(auc), 4), 'auc_groupkfold_sd': round(float(sd), 4),
            'auc_train_eval': round(float(auc_train), 4),
            'training_zone': zona, 'training_n': int(train.sum()),
            'n_positives': int((y == 1).sum()), 'n_negatives': int((y == 0).sum()),
            'ref_stats': ref,
            'importances': {f: float(w) for f, w in zip(feats, clf.feature_importances_)},
            'imagenes': 'pnoa', 'sklearn_retrained': True,
        }
        ruta = os.path.join(SALIDA, fich)
        bp.save_model_bundle(bundle, ruta)
        resumen[fich] = {'variables': len(feats), 'auc': round(auc, 4), 'sd': round(sd, 4)}
        print(f'  guardado {os.path.relpath(ruta, rt.BASE)}: {len(feats)} variables · '
              f'AUC {auc:.3f} ± {sd:.3f}')
    with open(os.path.join(SALIDA, 'resumen.json'), 'w', encoding='utf-8') as fh:
        json.dump(resumen, fh, ensure_ascii=False, indent=2)


TABLA_APP = os.path.join(rt.APP, bp.TABLA_ENTRENAMIENTO)
TABLA_APP_PNOA = os.path.join(rt.APP, 'entrenamiento_sierra_nevada_pnoa.csv')


def tabla_app_pnoa():
    """La tabla de entrenamiento de la app (la que se usa al reentrenar sumando tus
    puntos) con las 12 variables de la foto del PNOA: para reentrenar los modelos del
    PNOA con todos los puntos medidos en la misma foto (paso 4, 30-11-2026). Las filas
    van en el mismo orden que classification_v7.csv y que la tabla del PNOA."""
    app = r7.leer(TABLA_APP)
    pnoa = r7.leer(CSV_PNOA)
    assert len(app) == len(pnoa)
    for a, b in zip(app, pnoa):
        assert abs(float(a['lon']) - float(b['lon'])) < 1e-4, (a['ID'], b['ID'])
        for k in VARS_FOTO:
            a[k] = b[k]
    with open(TABLA_APP_PNOA, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(app[0].keys()))
        w.writeheader()
        w.writerows(app)
    print(f'  {os.path.relpath(TABLA_APP_PNOA, rt.BASE)}: {len(app)} puntos')


def main():
    assert 'twi' not in rt.F50
    bp._imports()        # requests, PIL…: sin esto las descargas fallan sin avisar
    v7 = r7.leer(r7.CSV_V7)
    train, y, groups = r7.preparar(v7)
    pnoa, _ = con_pnoa(v7)
    assert [r['ID'] for r in pnoa] == [r['ID'] for r in v7]
    parecido(v7, pnoa)
    print('\nValidación por cuencas (5 semillas)')
    t0 = time.time()
    res = comparar(v7, pnoa, train, y, groups)
    print(f'  ({time.time() - t0:.0f} s)')
    if '--guardar' in sys.argv:
        guardar(pnoa, train, y, groups, res)
    if '--calibrar' in sys.argv:
        calibrar_umbrales_pnoa()
    if '--tabla-app' in sys.argv:
        tabla_app_pnoa()


if __name__ == '__main__':
    main()
