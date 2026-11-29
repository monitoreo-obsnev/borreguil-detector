"""«Por país» (29-11-2026): Portugal (DGT 2018, color e infrarrojo) e Italia (Geoportale
Nazionale 2012, color). Sin red: solo qué servicio se elige para cada sitio."""
import borreguil_pipeline as bp


def test_portugal_usa_la_ortofoto_de_la_dgt():
    c = bp._pnoa_wms_candidates(-7.61, 40.32, 'pt')            # Serra da Estrela
    assert c == [('https://cartografia.dgterritorio.gov.pt/wms/ortos2018', 'Ortos2018-RGB')]


def test_italia_elige_el_huso_de_cada_zona():
    gp = bp._pnoa_wms_candidates(7.30, 45.52, 'it')             # Gran Paradiso: huso 32
    ma = bp._pnoa_wms_candidates(14.10, 42.09, 'it')            # Maiella: huso 33
    assert [l for _, l in gp] == ['OI.ORTOIMMAGINI.2012.32']
    assert [l for _, l in ma] == ['OI.ORTOIMMAGINI.2012.33']


def test_fuera_del_pais_no_hay_servicio_del_pais():
    # (entonces la foto sale de ESRI)
    assert bp._pnoa_wms_candidates(-3.38, 37.06, 'pt') == []
    assert bp._pnoa_wms_candidates(-7.61, 40.32, 'it') == []


def test_espana_sigue_igual():
    c = bp._pnoa_wms_candidates(-3.38, 37.06)                   # Sierra Nevada
    assert c[0][1] == 'ortofotografia_2022_rgb' and c[-1][1] == bp._PNOA_NACION_LAYER


def test_infrarrojo_en_portugal_y_no_en_italia():
    pt = bp._cir_services_for(-7.61, 40.32)
    assert [s[1] for s in pt] == ['Ortos2018-IRG'] and pt[0][3] == 'png'
    assert bp._cir_services_for(7.30, 45.52) == []              # Italia: no hay
    assert bp._cir_services_for(-7.5, 31.06) == []              # Marruecos: no hay


def test_en_andalucia_el_infrarrojo_andaluz_va_primero():
    # La caja de Portugal toca la de Andalucía: un punto andaluz prueba antes su servicio.
    s = bp._cir_services_for(-6.5, 37.5)
    assert s[0][1] == 'ortofotografia_2022_infrarrojo' and s[-1][1] == 'Ortos2018-IRG'
