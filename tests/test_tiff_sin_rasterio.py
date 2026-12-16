"""El TIFF del infrarrojo se lee igual sin rasterio (por si Windows bloquea su DLL;
15-12-2026: sin esto el infrarrojo salía vacío sin avisar)."""
import io

import numpy as np
import pytest
from PIL import Image

import borreguil_pipeline as bp


def _tiff(arr):
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format='TIFF')
    return buf.getvalue()


def test_tiff_con_pil(monkeypatch):
    bp._imports()
    rng = np.random.default_rng(0)
    arr = rng.integers(0, 256, size=(40, 30, 3), dtype=np.uint8)
    # sin rasterio: que falle su import y se use PIL
    import builtins
    real = builtins.__import__

    def sin_rasterio(name, *a, **k):
        if name.startswith('rasterio'):
            raise ImportError('bloqueada')
        return real(name, *a, **k)
    monkeypatch.setattr(builtins, '__import__', sin_rasterio)
    a = bp._lee_tiff_bandas(_tiff(arr))
    assert a.shape == (3, 40, 30)
    assert np.array_equal(a, np.transpose(arr, (2, 0, 1)).astype(np.float64))


def test_tiff_igual_que_rasterio():
    bp._imports()
    try:
        from rasterio.io import MemoryFile
    except Exception:
        pytest.skip('rasterio no se puede cargar aquí')
    rng = np.random.default_rng(1)
    arr = rng.integers(0, 256, size=(25, 25, 3), dtype=np.uint8)
    contenido = _tiff(arr)
    with MemoryFile(contenido) as mf, mf.open() as ds:
        ras = ds.read().astype(np.float64)
    pil = np.transpose(np.asarray(Image.open(io.BytesIO(contenido)), dtype=np.float64), (2, 0, 1))
    assert np.array_equal(ras, pil)
