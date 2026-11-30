"""El Excel de los textos de las «?» (textos/textos_ayuda.xlsx, 29-11-2026) y el código van
a la par: cada ayuda('clave', …) y cada ayuda_q('clave', …) de app.py con texto fijo tiene su
fila, y el Excel no trae claves que ya no existen."""
import ast
from pathlib import Path

import openpyxl

APP_DIR = Path(__file__).resolve().parent.parent
XLSX = APP_DIR / 'textos' / 'textos_ayuda.xlsx'


def _claves_del_codigo():
    arbol = ast.parse((APP_DIR / 'app.py').read_text(encoding='utf-8'))
    claves = set()
    for n in ast.walk(arbol):
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                and n.func.id in ('ayuda', 'ayuda_q') and n.args
                and isinstance(n.args[0], ast.Constant)):
            claves.add(n.args[0].value)
        if (isinstance(n, ast.Assign) and len(n.targets) == 1
                and isinstance(n.targets[0], ast.Name) and n.targets[0].id == '_ayudas'
                and isinstance(n.value, ast.Dict)):
            claves |= {f'columna_{k.value}' for k in n.value.keys
                       if isinstance(k, ast.Constant)}
    return claves


def _filas_del_excel():
    ws = openpyxl.load_workbook(XLSX, read_only=True)['Textos']
    filas = list(ws.iter_rows(values_only=True))
    assert [str(c) for c in filas[0][:5]] == ['Clave', 'Pantalla', 'Dónde', 'Español',
                                               'English']
    return {f[0]: f for f in filas[1:] if f[0]}


def test_el_excel_existe_y_tiene_sus_columnas():
    assert XLSX.exists()
    assert len(_filas_del_excel()) >= 80


def test_cada_caja_del_codigo_tiene_su_fila_y_al_reves():
    codigo, excel = _claves_del_codigo(), set(_filas_del_excel())
    assert not (excel - codigo), f'claves del Excel que ya no están en app.py: {excel - codigo}'
    assert not (codigo - excel), f'«?» de app.py sin fila en el Excel: {codigo - excel}'


def test_ninguna_fila_vacia():
    for clave, f in _filas_del_excel().items():
        assert f[3] and f[4], f'{clave}: falta el español o el inglés'
