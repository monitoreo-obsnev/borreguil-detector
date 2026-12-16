"""Las texturas y el umbral de Otsu sin scikit-image (por si Windows bloquea su DLL) dan lo
mismo que scikit-image (15-12-2026)."""
import numpy as np
import pytest

import borreguil_pipeline as bp

ANGULOS = [0, np.pi / 4, np.pi / 2, 3 * np.pi / 4]


def _skimage():
    try:
        from skimage.feature import graycomatrix, graycoprops
        from skimage.filters import threshold_otsu
        from skimage.morphology import disk, opening
    except Exception:                       # bloqueada o no instalada
        pytest.skip('scikit-image no se puede cargar aquí')
    return graycomatrix, graycoprops, threshold_otsu, disk, opening


def test_glcm_igual():
    graycomatrix, graycoprops, _, _, _ = _skimage()
    rng = np.random.default_rng(1)
    for _ in range(20):
        q = rng.integers(0, 32, size=(120, 120)).astype(np.uint8)
        a = graycomatrix(q, distances=[1], angles=ANGULOS, levels=32, symmetric=True, normed=True)
        b = bp._np_graycomatrix(q, distances=[1], angles=ANGULOS, levels=32, symmetric=True,
                                normed=True)
        assert np.allclose(a, b)
        for prop in ('contrast', 'homogeneity', 'energy'):
            assert np.allclose(graycoprops(a, prop), bp._np_graycoprops(b, prop))


def test_apertura_y_disco_iguales():
    _, _, _, disk, opening = _skimage()
    assert np.array_equal(disk(5).astype(bool), bp._np_disk(5).astype(bool))
    rng = np.random.default_rng(2)
    for _ in range(20):
        m = rng.random((180, 180)) > rng.uniform(0.3, 0.7)
        assert np.array_equal(opening(m, footprint=disk(5)),
                              bp._np_opening(m, footprint=bp._np_disk(5)))


def test_otsu_igual():
    _, _, threshold_otsu, _, _ = _skimage()
    rng = np.random.default_rng(3)
    for n in (8, 30, 200):
        for _ in range(50):
            a = np.concatenate([rng.beta(2, 5, n // 2), rng.beta(5, 2, n - n // 2)])
            assert threshold_otsu(a) == pytest.approx(bp._np_threshold_otsu(a), abs=1e-12)


def test_sin_skimage_no_falla():
    """Sin comparar: las versiones propias funcionan aunque scikit-image no esté."""
    q = np.arange(64, dtype=np.uint8).reshape(8, 8) % 32
    g = bp._np_graycomatrix(q, [1], ANGULOS, levels=32, symmetric=True, normed=True)
    assert g.shape == (32, 32, 1, 4)
    assert np.allclose(g.sum(axis=(0, 1)), 1)
    assert bp._np_threshold_otsu([0.1, 0.1, 0.2, 0.8, 0.9, 0.9, 0.85, 0.15]) < 0.8
