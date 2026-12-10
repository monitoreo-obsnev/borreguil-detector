"""
i18n.py — Traducción de la interfaz sin tocar los ~200 puntos de llamada.

Idea: se envuelven (monkeypatch) las funciones de Streamlit que muestran texto.
Cuando el idioma activo es 'en', el texto se busca en el diccionario EN; si no
está, se devuelve el original en español (fallback → la app nunca se rompe).

Para los desplegables/radios se inyecta un `format_func` que traduce SOLO lo que
se ve; el valor devuelto por el widget sigue siendo el español original, así que
la lógica de la app (p. ej. `thr_mode.startswith('Automático')`) no cambia.
"""

# Idioma activo del proceso (Streamlit reejecuta el script de arriba abajo en
# cada interacción, así que basta una variable de módulo fijada al principio).
_LANG = 'es'


def set_lang(lang):
    global _LANG
    _LANG = 'en' if str(lang).lower().startswith('en') else 'es'


def get_lang():
    return _LANG


# ============================================================
# «Borreguil» → «pasto húmedo de alta montaña» en todo lo que se lee (30-11-2026, la
# autora: «siempre que ponga borreguil cámbialo por pasto húmedo de alta montaña (en
# singular o plural)»). Se hace al mostrar, en un solo sitio (pick, tr, los valores y
# las funciones de Streamlit que pintan texto), para no tocar cientos de frases ni los
# valores internos ('borreguil', 'NO BORREGUIL', la columna «Borreguil»…), que la app
# compara y guarda tal cual. En las categorías del tipo, «Borreguil húmedo» y
# «Borreguil seco» quedan «Húmedo» y «Seco», y la ausencia, «No es pasto húmedo de alta
# montaña». No se toca lo que es un nombre de programa, carpeta, fichero, dirección o
# código (Borreguil.exe, la carpeta Borreguil, borreguil-detector, `Borreguil`…).
# ============================================================
import re as _re

_ANTES = r'(?<![\w`/\\.\-])'          # ni en rutas, direcciones, ficheros ni `código`
_DESPUES = r'(?![\w`\-]|\.\w)'
_CAMBIOS_ES = (
    (r'Borreguil (húmedo|seco)', lambda m: m.group(1).capitalize()),
    (r'NO BORREGUIL', 'NO ES PASTO HÚMEDO DE ALTA MONTAÑA'),
    (r'No borreguil', 'No es pasto húmedo de alta montaña'),
    # la categoría, nombrada entre comillas; en una frase («como no borreguil», «de no
    # borreguil»), «no pasto húmedo…», que se lee mejor
    (r'«no borreguil»', '«no es pasto húmedo de alta montaña»'),
    (r'no borreguil', 'no pasto húmedo de alta montaña'),
    (r'BORREGUILES', 'PASTOS HÚMEDOS DE ALTA MONTAÑA'),
    (r'Borreguiles', 'Pastos húmedos de alta montaña'),
    (r'borreguiles', 'pastos húmedos de alta montaña'),
    (r'BORREGUIL', 'PASTO HÚMEDO DE ALTA MONTAÑA'),
    (r'Borreguil', 'Pasto húmedo de alta montaña'),
    (r'borreguil', 'pasto húmedo de alta montaña'),
)
_CAMBIOS_EN = (
    (r'Borreguiles', 'Alpine wet meadows'), (r'borreguiles', 'alpine wet meadows'),
    (r'Borreguil', 'Alpine wet meadow'), (r'borreguil', 'alpine wet meadow'),
)
_RE_ES = [(_re.compile(_ANTES + a + _DESPUES), b) for a, b in _CAMBIOS_ES]
_RE_EN = [(_re.compile(_ANTES + a + _DESPUES), b) for a, b in _CAMBIOS_EN]
# Nombres que se quedan como están: el programa y su carpeta.
_INTOCABLES = ('carpeta Borreguil', 'Borreguil folder', 'Borreguil --navegador',
               'Borreguil.exe', 'Borreguil.app', 'app «Borreguil»', '«Borreguil» app')


def sin_borreguil(texto, lang=None):
    """El texto con «borreguil» cambiado por «pasto húmedo de alta montaña» (en inglés,
    «alpine wet meadow»), en singular o plural. Lo que no es texto se deja igual."""
    if not isinstance(texto, str) or 'orreguil' not in texto and 'ORREGUIL' not in texto:
        return texto
    # la categoría sola («no borreguil», p. ej. en un desplegable o en una tabla, que
    # luego se pone con mayúscula): siempre «no es pasto…», como su rótulo
    solo = texto.strip()
    if solo.lower() == 'no borreguil' and (lang or _LANG) != 'en':
        nuevo = 'no es pasto húmedo de alta montaña'
        if solo.isupper():
            nuevo = nuevo.upper()
        elif solo[0] == 'N':
            nuevo = nuevo[:1].upper() + nuevo[1:]
        return texto.replace(solo, nuevo)
    guardados = []
    for i, nombre in enumerate(_INTOCABLES):
        if nombre in texto:
            guardados.append((f'\x00{i}\x00', nombre))
            texto = texto.replace(nombre, f'\x00{i}\x00')
    for patron, nuevo in (_RE_EN if (lang or _LANG) == 'en' else _RE_ES):
        texto = patron.sub(nuevo, texto)
    for marca, nombre in guardados:
        texto = texto.replace(marca, nombre)
    return texto


def tr(s):
    """Traduce una cadena si procede; deja intacto lo que no sea texto conocido."""
    if _LANG == 'en' and isinstance(s, str):
        return sin_borreguil(EN.get(s, s))
    return sin_borreguil(s)


def pick(es, en):
    """Elige entre dos redacciones según el idioma activo.

    Para los mensajes con datos dentro (f-strings), que no caben en el diccionario
    EN porque su texto cambia en cada ejecución: se escriben en los dos idiomas en
    el punto donde se usan."""
    return sin_borreguil(en if _LANG == 'en' else es)


def _wrap_text(fn):
    """Envuelve una función de Streamlit que muestra texto (title/header/markdown/
    caption/write/info/warning/error/success/button/expander/metric/widgets…).
    Traduce el primer argumento (etiqueta o texto) y el `help`/`label`."""
    def inner(*args, **kwargs):
        if args:
            first = args[0]
            if isinstance(first, str):
                args = (tr(first),) + args[1:]
            elif isinstance(first, (list, tuple)):  # st.tabs(['A','B'])
                args = ([tr(x) if isinstance(x, str) else x for x in first],) + args[1:]
        for k in ('help', 'label', 'placeholder'):
            if isinstance(kwargs.get(k), str):
                kwargs[k] = tr(kwargs[k])
        return fn(*args, **kwargs)
    return inner


def _wrap_choice(fn):
    """Como _wrap_text, pero además inyecta `format_func` para traducir las
    opciones visibles sin alterar el valor devuelto (radio/selectbox/multiselect)."""
    text = _wrap_text(fn)

    def inner(*args, **kwargs):
        if 'format_func' not in kwargs:
            kwargs['format_func'] = lambda o: tr(o) if isinstance(o, str) else o
        else:
            propia = kwargs['format_func']
            kwargs['format_func'] = lambda o, f=propia: sin_borreguil(f(o))
        return text(*args, **kwargs)
    return inner


def _sin_borreguil_en(obj):
    """Lo mismo que sin_borreguil, en todos los textos de una especificación de gráfica
    (títulos, leyendas, valores y expresiones; las claves, que son nombres de campos,
    no se tocan). Como cambia a la vez los datos, la escala y las condiciones, la
    gráfica sigue casando."""
    if isinstance(obj, str):
        return sin_borreguil(obj)
    if isinstance(obj, list):
        return [_sin_borreguil_en(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _sin_borreguil_en(v) for k, v in obj.items()}
    return obj


def _wrap_altair(fn, vega_fn=None):
    """st.altair_chart con los textos de la gráfica sin «borreguil» (30-11-2026).

    La gráfica traducida se dibuja con st.vega_lite_chart (`vega_fn`), con sus datos
    dentro. Antes se volvía a hacer una gráfica de Altair con from_dict y se pasaba a
    st.altair_chart, pero así salía VACÍA (10-12-2026, la autora: «PORQUE no se ven los
    graficos ahí?», en «Las que más pesan, grupo a grupo»): st.altair_chart solo recoge
    los datos que son tablas (DataFrame) y sustituye por los suyos los que la gráfica
    ya trae escritos, así que una gráfica rehecha se quedaba sin datos. Les pasaba a
    todas las que llevan «borreguil» en algún texto o dato (grupos, ejes, leyendas).
    La especificación se saca como lo hace Streamlit, con el tema de Altair «none»
    (sin el ancho y el alto de 300 px del tema por defecto)."""
    def inner(chart, *args, **kwargs):
        try:
            import contextlib
            import json
            import altair as alt
            try:
                from streamlit.elements.vega_charts import _altair_globals_lock as cerrojo
            except Exception:                           # noqa: BLE001
                cerrojo = contextlib.nullcontext()
            tema = getattr(alt, 'theme', None) or alt.themes
            with cerrojo:
                with (tema.enable('none') if tema.active == 'default'
                      else contextlib.nullcontext()):
                    spec = chart.to_dict()
            if 'orreguil' not in json.dumps(spec, ensure_ascii=False).lower():
                return fn(chart, *args, **kwargs)
            spec = _sin_borreguil_en(spec)
        except Exception:                               # noqa: BLE001
            return fn(chart, *args, **kwargs)           # tal cual, antes que romperla
        if vega_fn is None:
            return fn(chart, *args, **kwargs)
        return vega_fn(spec=spec, *args, **kwargs)
    return inner


def _wrap_vega(fn):
    """st.vega_lite_chart, igual: la especificación sin «borreguil»."""
    def inner(*args, **kwargs):
        if isinstance(kwargs.get('spec'), dict):
            kwargs['spec'] = _sin_borreguil_en(kwargs['spec'])
        elif len(args) >= 2 and isinstance(args[1], dict):
            args = (args[0], _sin_borreguil_en(args[1])) + tuple(args[2:])
        elif args and isinstance(args[0], dict) and 'mark' in str(args[0])[:4000]:
            args = (_sin_borreguil_en(args[0]),) + tuple(args[1:])
        return fn(*args, **kwargs)
    return inner


def install(st):
    """Parchea las funciones de texto de Streamlit. Idempotente por ejecución."""
    if getattr(st, '_i18n_installed', False):
        return
    if hasattr(st, 'altair_chart'):
        st.altair_chart = _wrap_altair(st.altair_chart, getattr(st, 'vega_lite_chart', None))
    if hasattr(st, 'vega_lite_chart'):
        st.vega_lite_chart = _wrap_vega(st.vega_lite_chart)
    text_fns = ['title', 'header', 'subheader', 'markdown', 'caption', 'write',
                'info', 'warning', 'error', 'success', 'button', 'download_button',
                'form_submit_button', 'metric', 'text_input', 'number_input',
                'slider', 'checkbox', 'file_uploader', 'expander', 'tabs', 'toggle',
                # el HTML propio (tarjetas, leyendas, explicaciones): solo por
                # sin_borreguil, que no toca clases, rutas ni direcciones (30-11-2026)
                'html', 'popover']
    choice_fns = ['radio', 'selectbox', 'multiselect']
    for name in text_fns:
        if hasattr(st, name):
            setattr(st, name, _wrap_text(getattr(st, name)))
    for name in choice_fns:
        if hasattr(st, name):
            setattr(st, name, _wrap_choice(getattr(st, name)))
    st._i18n_installed = True


# ============================================================
# Traducción de los RESULTADOS (no de la interfaz).
# El pipeline genera sus valores en español ('POSIBLE BORREGUIL', 'ladera',
# 'húmedo'…) y la lógica de la app los compara tal cual, así que NO se cambian
# internamente: se traducen solo al mostrarlos, igual que las opciones de los
# desplegables.
# ============================================================
VALORES = {
    # decisiones
    'BORREGUIL VERIFICADO': 'VERIFIED ALPINE WET MEADOW',
    'NO BORREGUIL VERIFICADO': 'VERIFIED NOT ALPINE WET MEADOW',
    'BORREGUIL PROBABLE': 'LIKELY ALPINE WET MEADOW',
    'POSIBLE BORREGUIL': 'POSSIBLE ALPINE WET MEADOW',
    'NO BORREGUIL': 'NOT AN ALPINE WET MEADOW',
    'INCIERTO': 'UNCERTAIN',
    'DUDOSO (campo)': 'DOUBTFUL (field)',
    'SIN PREDICCIÓN': 'NO PREDICTION',
    # ambiente · humedad · pureza
    'arroyo': 'stream',
    'laguna': 'lake',
    'ladera': 'slope',
    'húmedo': 'wet',
    'seco': 'dry',
    # «homogéneo o heterogéneo» desde el 10-12-2026 (antes «puro / mixto»; el valor
    # guardado sigue siendo 'puro', 'mixto-agua' y 'mixto-roca')
    'puro': 'homogeneous',
    'mixto-agua': 'heterogeneous with water',
    'mixto-roca': 'heterogeneous with rock',
    # etiquetas de la leyenda del mapa
    'Verificado': 'Verified',
    'Probable': 'Likely',
    'Posible': 'Possible',
    'Dudoso': 'Doubtful',
    'Incierto': 'Uncertain',
    'No borreguil': 'Not an alpine wet meadow',
    # clases del mapeo por Random Forest: la presencia (nivel sí o no) y la ausencia
    'borreguil': 'alpine wet meadow',
    'no borreguil': 'not an alpine wet meadow',
}

COLUMNAS = {
    'cuenca_id': 'basin_id',
    'decil': 'decile',
    'source': 'source',
    'origin': 'origin',
    'decision': 'decision',
    'rf_proba': 'RF probability',
    'ambiente': 'topography',
    'humedad': 'moisture',
    'pureza': 'homogeneity',
    'tipo_borreguil': 'type',
    'tipo_revisado': 'reviewed type',
    'ambiente_regla': 'topography (app proposal)',
    'humedad_regla': 'moisture (app proposal)',
    'pureza_regla': 'homogeneity (app proposal)',
    'mat_signature': 'pattern',
    'elev_dem_m': 'elevation_m',
    'slope_deg': 'slope_deg',
    'dist_cauce_m': 'dist_stream_m',
}


# Cómo se ven en español los valores guardados de la homogeneidad del píxel (la autora,
# 10-12-2026: «en vez de pureza de píxel, que se llame homogéneo o heterogéneo»)
VALORES_ES = {
    'puro': 'homogéneo',
    'mixto-agua': 'heterogéneo con agua',
    'mixto-roca': 'heterogéneo con roca',
}
COLUMNAS_ES = {
    'pureza': 'homogeneidad',
    'pureza_regla': 'homogeneidad (propuesta de la app)',
}

def tv(valor):
    """Traduce un VALOR de resultado (decisión, ambiente, humedad, pureza).

    Deja intacto lo que no conozca, y respeta los compuestos separados por ' · '
    (p. ej. 'ladera · seco · puro') traduciendo cada parte.
    """
    if not isinstance(valor, str) or not valor.strip():
        return sin_borreguil(valor)
    if _LANG != 'en':
        # en español solo cambia cómo se ve la homogeneidad del píxel (10-12-2026)
        if valor in VALORES_ES:
            return VALORES_ES[valor]
        if ' · ' in valor:
            return ' · '.join(VALORES_ES.get(p.strip(), p.strip()) for p in valor.split(' · '))
        return sin_borreguil(valor)
    if valor in VALORES:
        return VALORES[valor]
    if ' · ' in valor:
        return ' · '.join(VALORES.get(p.strip(), p.strip()) for p in valor.split(' · '))
    return sin_borreguil(valor)


def frase(texto):
    """Texto normal en lugar de mayúsculas: «BORREGUIL VERIFICADO» → «Borreguil
    verificado». Solo para verlo; el valor guardado no cambia."""
    if not isinstance(texto, str) or not texto:
        return texto
    return sin_borreguil(texto[:1].upper() + texto[1:].lower())


def tv_decision(valor):
    """La decisión de un punto, traducida y en texto normal, para mostrarla. En los
    puntos y las descargas sigue en mayúsculas: la app la lee así."""
    return frase(tv(valor))


def tcol(nombre):
    """Traduce el nombre de una columna de la tabla de resultados."""
    if not isinstance(nombre, str):
        return nombre
    if _LANG != 'en':
        return COLUMNAS_ES.get(nombre, nombre)
    return COLUMNAS.get(nombre, nombre)


# ============================================================
# Diccionario español → inglés de la interfaz (cadenas estáticas).
# Los mensajes con valores dinámicos (f-strings) se traducen aparte, en app.py.
# ============================================================
EN = {
    # --- revisión del tipo de borreguil ---
    "Topografía": "Topography",
    "Ambiente": "Topography",
    "Humedad": "Moisture",
    "Pureza": "Homogeneity",
    "Homogeneidad": "Homogeneity",
    "(sin cambio)": "(no change)",
    "🌿 Revisar el tipo de borreguil de los puntos seleccionados":
        "🌿 Review the alpine wet meadow type of the selected points",
    "✓ Guardar tipo revisado": "✓ Save reviewed type",
    "↩ Deshacer revisión": "↩ Undo review",
    "Devuelve los puntos seleccionados a la propuesta de la app.":
        "Returns the selected points to the app's proposal.",
    "Los puntos seleccionados no están clasificados como borreguil, así que no tienen tipo. Si alguno lo es, márcalo primero como borreguil verificado.":
        "The selected points are not classified as alpine wet meadows, so they have no type. If one of them is, mark it as a verified alpine wet meadow first.",
    "Decide con la ortofoto o con datos de campo, no por lo que propone la app. **Topografía**: dónde está el prado (junto a un arroyo, junto a una laguna o en ladera). **Humedad**: aplica siempre el mismo criterio a todos los puntos. **Pureza**: «mixto-agua» si hay agua dentro del píxel de 10 m, «mixto-roca» si hay roca o suelo desnudo, «puro» si todo es prado. Deja «(sin cambio)» para confirmar la propuesta.":
        "Decide from the orthophoto or from field data, not from what the app proposes. **Topography**: where the meadow sits (by a stream, by a lake, or on a slope). **Moisture**: apply the same criterion to every point. **Purity**: «mixed-water» if there is water inside the 10 m pixel, «mixed-rock» if there is rock or bare soil, «pure» if it is all meadow. Leave «(no change)» to confirm the proposal.",
    "🌿 Borreguil / Wet Meadow Pipeline": "🌿 Borreguil / Wet Meadow Pipeline",
    "📍  Verdad terreno": "📍  Ground truth",
    "🌿  Mapa Modelo RF": "🌿  RF model map",
    "📖  Documentación y recomendaciones": "📖  Documentation & recommendations",
    "## 📖 Documentación y recomendaciones": "## 📖 Documentation & recommendations",
    "Esta herramienta identifica **borreguiles** (cervunales higroturbosos / *mountain wet meadows*) combinando teledetección multi-fuente con un clasificador Random Forest, validado de forma **honesta** (GroupKFold por cuenca: entrena en unas cuencas y evalúa en otras nunca vistas).":
        "This tool identifies **alpine wet meadows** (high-mountain peaty wet meadows) by combining multi-source remote sensing with a Random Forest classifier, validated **honestly** (basin GroupKFold: trains on some basins and evaluates on others it has never seen).",
    "### 🧭 ¿Qué modelo elegir?": "### 🧭 Which model to choose?",
    "Todos los modelos parten de las **mismas variables base** (imagen aérea + topografía + Óptico Sentinel-2 + Radar Sentinel-1); de cada grupo de variables que dicen lo mismo usan una sola (27 en el modelo base). Las variantes añaden una fuente de **muy alta resolución** que sube el AUC. **La app extrae automáticamente la fuente extra** que el modelo elegido necesite — tú solo eliges el modelo.":
        "All models start from the **same base variables** (aerial imagery + topography + Optical Sentinel-2 + Radar Sentinel-1); from each group of variables that say the same thing, only one is used (27 in the base model). The variants add a **very-high-resolution** source that raises the AUC. **The app automatically extracts the extra source** the chosen model needs — you only pick the model.",
    "- **El mejor resultado en Sierra Nevada es el modelo `_cir`, y es gratis** (0,914). Úsalo siempre que trabajes en Andalucía, Cataluña o Canarias.\n- **Fuera de España** (o en CCAA sin ortofoto infrarroja) usa `_planet`: cobertura mundial a 3 m, pero consume cuota de tu suscripción Planet.\n- El modelo `_combo` (66) es el más alto en términos absolutos, pero la mejora sobre `_cir` (+0,004) está dentro del ruido: **no compensa** la doble dependencia salvo casos límite.":
        "- **The best result in Sierra Nevada is the `_cir` model, and it is free** (0.914). Use it whenever you work in Andalusia, Catalonia or the Canary Islands.\n- **Outside Spain** (or in regions without infrared orthophoto) use `_planet`: worldwide coverage at 3 m, but it consumes quota from your Planet subscription.\n- The `_combo` model (66) is the highest in absolute terms, but its gain over `_cir` (+0.004) is within the noise: **not worth** the double dependency except in edge cases.",
    "### 🗺️ Cobertura de la ortofoto infrarroja (modelo `_cir`, gratis)":
        "### 🗺️ Infrared orthophoto coverage (`_cir` model, free)",
    "El IGN tiene PNOA Falso Color Infrarrojo a 0,25 m para **toda España**, pero solo como descarga COG por hojas MTN25 (sin WMS) → conectarlo cubriría también Ordesa, Picos y Guadarrama. El modelo `_cir` se calibró con Andalucía; en otras CCAA las variables IR son comparables pero no idénticas → para máxima precisión, entrena con verdad-terreno local.":
        "The IGN provides PNOA False-Colour Infrared at 0.25 m for **all of Spain**, but only as per-sheet MTN25 COG downloads (no WMS) → wiring it in would also cover Ordesa, Picos and Guadarrama. The `_cir` model was calibrated on Andalusia; in other regions the IR variables are comparable but not identical → for maximum accuracy, train with local ground truth.",
    "### 🔑 Configurar el acceso a Planet (PlanetScope 3 m)":
        "### 🔑 Set up Planet access (PlanetScope 3 m)",
    "**Uso local (tu ordenador):** crea el archivo `borreguil_app/.streamlit/secrets.toml` con este contenido:":
        "**Local use (your computer):** create the file `borreguil_app/.streamlit/secrets.toml` with this content:",
    "Ese archivo **no se sube a git** (está en `.gitignore`), así que tu clave queda privada. Reinicia la app y el acceso a Planet se activa solo.\n\n**Deploy en Streamlit Cloud:** no subas el archivo. En el panel de tu app entra en **Settings → Secrets** y pega ahí la misma línea `PL_API_KEY = \"…\"`.":
        "That file **is not committed to git** (it is in `.gitignore`), so your key stays private. Restart the app and Planet access turns on by itself.\n\n**Deploy on Streamlit Cloud:** do not upload the file. In your app panel go to **Settings → Secrets** and paste the same line `PL_API_KEY = \"…\"` there.",
    "⚠ La clave da acceso a tu cuenta Planet de pago (consume cuota de km²). No la compartas en texto plano ni la subas al repositorio. Si crees que se ha expuesto, rótala en planet.com.":
        "⚠ The key grants access to your paid Planet account (consumes km² quota). Do not share it in plain text or upload it to the repository. If you think it has been exposed, rotate it at planet.com.",
    "### 🛰️ Fuentes de datos y variables del modelo":
        "### 🛰️ Data sources and model variables",
    "Las dos últimas filas son las que usan los modelos `_cir` / `_planet`. La variable más informativa de ambas es la **textura/contraste del NDVI a alta resolución** — justo el borde nítido del borreguil contra el sustrato pétreo, que Sentinel-2 (10 m) promedia y pierde.":
        "The last two rows are those used by the `_cir` / `_planet` models. The most informative variable of both is the **high-resolution NDVI texture/contrast** — precisely the sharp edge of the alpine wet meadow against the rocky substrate, which Sentinel-2 (10 m) averages out and loses.",
    "### 🔑 Qué variables pesan más y cómo leer las gráficas":
        "### 🔑 Which variables matter most and how to read the charts",
    "El modelo es un **Random Forest**: cada variable recibe una **importancia** (0–100 %) según cuánto ayuda a separar *borreguil* de *no-borreguil*. En el panel **📈 Perfil espectral** de cada punto (pestaña **Revisar puntos**) verás este mismo ranking arriba del todo: **léelo de arriba abajo** e interpreta primero las variables con más peso. A la derecha de cada barra está el **rango típico de los borreguiles** (p25–p75): si el valor del punto cae dentro de ese rango, se parece a un borreguil en esa variable.":
        "The model is a **Random Forest**: each variable receives an **importance** (0–100 %) according to how much it helps separate *alpine wet meadow* from *not an alpine wet meadow*. In each point's **📈 Spectral profile** panel (the **Review points** tab) you will see this same ranking at the very top: **read it top to bottom** and interpret the highest-weight variables first. To the right of each bar is the **typical alpine wet meadow range** (p25–p75): if the point's value falls within that range, it resembles an alpine wet meadow in that variable.",
    "### ▶️ Flujo de trabajo": "### ▶️ Workflow",
    "1. **Define el área** (vector, WDPA ID o nombre) o sube tus puntos candidatos.\n2. Elige el **modelo** según la tabla de arriba y la **fuente de imágenes** (PNOA en España, ESRI fuera).\n3. Pulsa **Ejecutar pipeline**. La app descarga cada fuente, extrae las variables y predice.\n4. Revisa el **mapa** y la **tabla** de resultados; ajusta el umbral; descarga Excel/CSV/GeoJSON.\n5. *(Opcional)* marca borreguiles verificados en campo y **reentrena** en tu zona (presence-only, mínimo ~30 positivos) para un modelo propio.":
        "1. **Define the area** (vector, WDPA ID or name) or upload your candidate points.\n2. Choose the **model** according to the table above and the **image source** (PNOA in Spain, ESRI elsewhere).\n3. Click **Run pipeline**. The app downloads each source, extracts the variables and predicts.\n4. Review the results **map** and **table**; adjust the threshold; download Excel/CSV/GeoJSON.\n5. *(Optional)* mark field-verified alpine wet meadows and **retrain** on your area (presence-only, minimum ~30 positives) for your own model.",
    "**1 · Perfil estacional** — inicio→fin de verano frente a la banda de borreguiles (un panel por índice)":
        "**1 · Seasonal profile** — start→end of summer against the alpine wet meadow band (one panel per index)",
    "**2 · Posición vs. distribución de borreguiles** — percentil de cada índice (fin de verano)":
        "**2 · Position vs. alpine wet meadow distribution** — percentile of each index (end of summer)",
    "**3 · Variabilidad multianual** — media (●) y rango mín–máx (│) entre escenas vs. banda de borreguiles":
        "**3 · Multi-year variability** — mean (●) and min–max range (│) across scenes vs. alpine wet meadow band",
    "Inputs": "Inputs",
    "Origen de los puntos": "Point source",
    "📁  Subir archivo (KML/Shp/GeoJSON)": "📁  Upload file (KML/Shp/GeoJSON)",
    "🎲  Generar aleatoriamente en el área": "🎲  Generate randomly within the area",
    "Opcional: verdad-terreno (presencias y/o ausencias)":
        "Optional: ground truth (presences and/or absences)",
    "Usar verdad-terreno solo para entrenar (no mostrarla en el mapa)":
        "Use ground truth only for training (do not show it on the map)",
    "El modelo aprende de tus puntos de campo, pero estos NO se añaden al mapa, la tabla ni las descargas: solo verás tus puntos candidatos. Útil cuando subes muchos borreguiles verificados y no quieres que saturen el resultado. Los candidatos que coincidan (<20 m) con un punto de campo sí se marcan como verificados y se muestran.":
        "The model learns from your field points, but they are NOT added to the map, table or downloads: you will only see your candidate points. Useful when you upload many verified alpine wet meadows and do not want them to swamp the result. Candidates that match (<20 m) a field point are marked as verified and shown.",
    "🌊 Capa de lagunas (opcional, mejora la topografía «laguna»)":
        "🌊 Lakes layer (optional, improves the «lake» topography)",
    "Puntos de lagunas conocidas para la clasificación jerárquica. Si no subes ninguna, se usa la capa incluida de Sierra Nevada. Un borreguil a < 120 m de una laguna se clasifica como topografía «laguna».":
        "Known lake points for the hierarchical classification. If you upload none, the bundled Sierra Nevada layer is used. An alpine wet meadow within 120 m of a lake is classified as the «lake» topography.",
    "Área de estudio": "Study area",
    "Define el alcance espacial. Si no se aporta, se usa la bbox de los puntos.":
        "Defines the spatial extent. If not provided, the bounding box of the points is used.",
    "Modo": "Mode",
    "🗺  Vector (subir KML/Shp/GeoJSON)": "🗺  Vector (upload KML/Shp/GeoJSON)",
    "🆔  WDPA ID (protectedplanet.net)": "🆔  WDPA ID (protectedplanet.net)",
    "🔤  Nombre del área protegida": "🔤  Protected area name",
    "⨯  Sin área (bbox de los puntos)": "⨯  No area (bounding box of the points)",
    "Fuente de datos satelitales": "Satellite data source",
    "Backend": "Backend",
    "🌍  Google Earth Engine — más rápido (cuenta compartida o la tuya)":
        "🌍  Google Earth Engine — faster (shared account or yours)",
    "🛰  Microsoft Planetary Computer (sin cuenta)":
        "🛰  Microsoft Planetary Computer (no account)",
    "Modelo de partida": "Starting model",
    "🧭 ¿Qué modelo elegir según tu zona? Mira la pestaña **📖 Documentación** (arriba) para la guía completa y las recomendaciones por parque.":
        "🧭 Which model to choose for your area? See the **📖 Documentation** tab (above) for the full guide and per-park recommendations.",
    "Opciones": "Options",
    "Años Sentinel-2 (admite rangos, p. ej. 2017-2025)":
        "Sentinel-2 years (accepts ranges, e.g. 2017-2025)",
    "Umbral RF para BORREGUIL": "RF threshold for alpine wet meadow",
    "Automático · Otsu": "Automatic · Otsu",
    "Manual (deslizador)": "Manual (slider)",
    "Automático · verdad-terreno": "Automatic · ground truth",
    "**Otsu (recomendado, por defecto)**: se adapta a cada ejecución. Al aplicar el modelo a una zona nueva las probabilidades se recalibran, así que un umbral manual fijo puede dejar casi todo fuera; Otsu evita ese problema.\n\n**Manual**: eliges el valor con el deslizador.\n\n**Otsu**: calcula el corte automáticamente a partir de la *forma* de la distribución de probabilidades RF (método de Otsu, el clásico para binarizar imágenes). Encuentra el valor que mejor separa los dos grupos —probable no-borreguil vs. borreguil— minimizando la varianza dentro de cada grupo. **No necesita verdad-terreno.**\n\n**Verdad-terreno**: usa tus puntos de campo. Con presencias y ausencias, el corte que maximiza el índice de Youden (sensibilidad + especificidad − 1). Solo con presencias, el corte que captura el 90% de los borreguiles conocidos. Si no hay suficiente verdad-terreno, recurre a Otsu.":
        "**Otsu (recommended, default)**: adapts to each run. When the model is applied to a new area the probabilities recalibrate, so a fixed manual threshold may leave almost everything out; Otsu avoids that problem.\n\n**Manual**: you pick the value with the slider.\n\n**Otsu**: computes the cut automatically from the *shape* of the RF probability distribution (Otsu's method, the classic for binarising images). It finds the value that best separates the two groups —likely not an alpine wet meadow vs. alpine wet meadow— by minimising the variance within each group. **No ground truth needed.**\n\n**Ground truth**: uses your field points. With presences and absences, the cut that maximises Youden's index (sensitivity + specificity − 1). With presences only, the cut that captures 90% of the known alpine wet meadows. If there is not enough ground truth, it falls back to Otsu.",
    "Valor del umbral": "Threshold value",
    "Fuente de imágenes": "Image source",
    "🌐  ESRI World Imagery (global, ~0,5 m)": "🌐  ESRI World Imagery (global, ~0.5 m)",
    "🇪🇸  PNOA IGN + autonómica (España, 0,25 m)":
        "🇪🇸  PNOA IGN + regional (Spain, 0.25 m)",
    "PNOA IGN usa ortofoto autonómica cuando está disponible (Andalucía 2022, Aragón 2024, Cataluña vigente, Cantabria 2023, CyL 2020, Canarias) y cae en el PNOA-MA nacional para el resto de España. Fuera de España usa ESRI.":
        "PNOA IGN uses the regional orthophoto when available (Andalusia 2022, Aragón 2024, Catalonia (current), Cantabria 2023, Castile-León 2020, Canary Islands) and falls back to the national PNOA-MA for the rest of Spain. Outside Spain it uses ESRI.",
    "⚡ Modo rápido (vista previa)": "⚡ Fast mode (preview)",
    "Salta las descargas lentas que se hacen punto a punto en tu ordenador: las imágenes aéreas (y sus texturas) y CIR/Planet. Con Earth Engine, el resto (relieve, Sentinel-2 y radar) se calcula en la nube en segundos. Da resultados APROXIMADOS (sin texturas): sirve para probar rápido y después afinar desmarcando esta casilla.":
        "Skips the slow per-point downloads done on your computer: the aerial images (and their textures) and CIR/Planet. With Earth Engine, the rest (terrain, Sentinel-2 and radar) is computed in the cloud in seconds. Gives APPROXIMATE results (no textures): useful to try things quickly and then refine by unticking this box.",
    "Saltar Sentinel-2 (más rápido, sin NDVI)": "Skip Sentinel-2 (faster, no NDVI)",
    "PlanetScope 3 m (8 bandas SR) — requiere PL_API_KEY":
        "PlanetScope 3 m (8 SR bands) — requires PL_API_KEY",
    "Pide imágenes PlanetScope vía Orders API (clip al área de los puntos). CONSUME CUOTA de tu suscripción Planet (km² pedidos) y tarda 10-30 min extra. Útil con el modelo variante rf_*_planet.joblib (60 variables). Configura PL_API_KEY como variable de entorno o en st.secrets.":
        "Requests PlanetScope imagery via the Orders API (clipped to the points' area). CONSUMES QUOTA from your Planet subscription (km² ordered) and takes 10-30 min extra. Useful with the rf_*_planet.joblib variant model (60 variables). Set PL_API_KEY as an environment variable or in st.secrets.",
    "Acción": "Action",
    "▶ Ejecutar pipeline": "▶ Run pipeline",
    "**✅ Con WMS infrarrojo (0,25 m)**\n\n- **Andalucía** → Sierra Nevada\n- **Cataluña** → Aigüestortes, Pirineos\n- **Canarias** → Teide, Garajonay, Caldera de Taburiente\n- **Portugal** → Peneda-Gerês, Serra da Estrela (DGT 2018; con precaución)":
        "**✅ With infrared WMS (0.25 m)**\n\n- **Andalusia** → Sierra Nevada\n- **Catalonia** → Aigüestortes, Pyrenees\n- **Canary Islands** → Teide, Garajonay, Caldera de Taburiente\n- **Portugal** → Peneda-Gerês, Serra da Estrela (DGT 2018; with caution)",
    "**❌ Sin WMS infrarrojo** (usa `_planet` o el modelo base)\n\n- **Aragón** → Ordesa y Monte Perdido\n- **Cantabria / Castilla y León** → Picos de Europa\n- **Madrid / CyL** → Sierra de Guadarrama":
        "**❌ Without infrared WMS** (use `_planet` or the base model)\n\n- **Aragón** → Ordesa y Monte Perdido\n- **Cantabria / Castile-León** → Picos de Europa\n- **Madrid / Castile-León** → Sierra de Guadarrama",
    "✓ Clave Planet **detectada**. El modelo `_planet` (y `_combo`) extraerá PlanetScope automáticamente al ejecutar el pipeline.":
        "✓ Planet key **detected**. The `_planet` (and `_combo`) model will extract PlanetScope automatically when running the pipeline.",
    "Aún **no hay clave Planet** configurada. Sigue los pasos de abajo.":
        "There is **no Planet key** configured yet. Follow the steps below.",
    "Selecciona un modelo con `ref_stats` (reentrenado con `train_v5.py`) para ver el ranking.":
        "Select a model with `ref_stats` (retrained with `train_v5.py`) to see the ranking.",
    "🔍 **Diagnóstico de extracción** — alguna fuente quedó casi vacía (filas 🔴). Las variables que falten se rellenan con la mediana, así que la predicción puede ser poco fiable. Causas y solución abajo.":
        "🔍 **Extraction diagnostics** — some source came back almost empty (🔴 rows). Missing variables are filled with the median, so the prediction may be unreliable. Causes and fix below.",
    "El modelo seleccionado no trae valores de referencia (`ref_stats`). Reentrena/guarda con `train_v5.py` para activar la comparación. Se muestran solo los valores del punto.":
        "The selected model has no reference values (`ref_stats`). Retrain/save with `train_v5.py` to enable the comparison. Only the point's values are shown.",
    "**🔑 Variables más decisivas del modelo** (guía jerárquica) — de arriba (más peso) a abajo; a la derecha, el **rango típico de borreguil** (p25–p75).":
        "**🔑 Model's most decisive variables** (hierarchical guide) — from top (highest weight) to bottom; on the right, the **typical alpine wet meadow range** (p25–p75).",
    "Lee los gráficos de abajo en este orden de importancia. Altitud, pendiente, SAR y textura de imagen pesan en el modelo pero no son índices espectrales, por eso no aparecen en los perfiles estacionales.":
        "Read the charts below in this order of importance. Elevation, slope, SAR and image texture matter in the model but are not spectral indices, which is why they do not appear in the seasonal profiles.",
    "Sin datos estacionales para este punto.": "No seasonal data for this point.",
    "Sin índices clave disponibles para este punto.": "No key indices available for this point.",
    "Sin índices multianuales disponibles para este punto.":
        "No multi-year indices available for this point.",
    "Puntos candidatos": "Candidate points",
    "Requiere definir el área de estudio (panel siguiente).":
        "Requires defining the study area (next panel).",
    "Nº puntos a generar": "Number of points to generate",
    "Estrategia": "Strategy",
    "stratified_elev: reparto equilibrado por bandas de altitud. uniform: aleatorio puro. poisson_disc: separación mínima entre puntos.":
        "stratified_elev: balanced distribution across elevation bands. uniform: pure random. poisson_disc: minimum spacing between points.",
    "Semilla": "Seed",
    "Polígono del área de estudio": "Study-area polygon",
    "Un único **KML / GeoJSON / GeoPackage**, o un **shapefile** (selecciona .shp + .shx + .dbf + .prj juntos, o sube un .zip).":
        "A single **KML / GeoJSON / GeoPackage**, or a **shapefile** (select .shp + .shx + .dbf + .prj together, or upload a .zip).",
    "Proyecto Google Earth Engine": "Google Earth Engine project",
    "Nombre del proyecto de Google Cloud con la Earth Engine API habilitada.":
        "Name of the Google Cloud project with the Earth Engine API enabled.",
    "Sentinel-2, el radar (Sentinel-1) y el relieve se calculan en los servidores de Google (rápido, sin descargas).":
        "Optical Sentinel-2, Radar Sentinel-1 and the terrain are computed on Google's servers (fast, no downloads).",
    "Modelo base Random Forest": "Base Random Forest model",
    "Modelos .joblib de la carpeta de la app. Se usa para predecir cuando no hay suficiente verdad-terreno local. Tras entrenar en tu zona puedes guardarlo aquí (panel de resultados) para reutilizarlo.":
        ".joblib models from the app folder. Used to predict when there is not enough local ground truth. After training on your area you can save it here (results panel) to reuse it.",
    "No hay modelos .joblib en la carpeta.": "There are no .joblib models in the folder.",
    "⚡ Vista previa: sin imágenes aéreas ni CIR/Planet. Resultados aproximados.":
        "⚡ Preview: no aerial images or CIR/Planet. Approximate results.",
    "Saltar imágenes (más rápido, sin texturas)": "Skip imagery (faster, no textures)",
    "PlanetScope desactivado: no hay PL_API_KEY en el entorno/secrets.":
        "PlanetScope disabled: no PL_API_KEY in the environment/secrets.",
    "Resultados": "Results",
    "Total": "Total",
    "Mapa": "Map",
    "Tabla": "Table",
    "Histograma RF": "RF histogram",
    "Descargas": "Downloads",
    "🔑 Variables": "🔑 Variables",
    "📊 Distribuciones": "📊 Distributions",
    "Sugerencia: reintenta (caídas temporales de los servicios), reduce el nº de puntos, o cambia de backend (MPC ↔ GEE) en el panel lateral.":
        "Tip: retry (temporary service outages), reduce the number of points, or switch backend (MPC ↔ GEE) in the sidebar.",
    "Distancia mínima entre puntos (m)": "Minimum distance between points (m)",
    "Solo en poisson_disc: ningún par de puntos quedará más cerca de esta distancia. Los puntos se ajustan además al centro del píxel Sentinel-2 (10 m).":
        "Only in poisson_disc: no pair of points will be closer than this distance. Points are also snapped to the centre of the Sentinel-2 pixel (10 m).",
    "Elev. mín (m)": "Min elev. (m)",
    "Opcional: filtra por SRTM 30m": "Optional: filter by SRTM 30m",
    "Elev. máx (m)": "Max elev. (m)",
    "Opcional": "Optional",
    "WDPA ID": "WDPA ID",
    "ID numérico de protectedplanet.net.": "Numeric ID from protectedplanet.net.",
    "Token Protected Planet (opcional)": "Protected Planet token (optional)",
    "Gratuito en protectedplanet.net/api. Necesario para IDs fuera del cache, salvo que uses el backend Google Earth Engine (resuelve sin token).":
        "Free at protectedplanet.net/api. Needed for IDs outside the cache, unless you use the Google Earth Engine backend (resolves without a token).",
    "Ejemplos: `555512151` Sierra Nevada · `4514` Picos de Europa · `11` Yellowstone. IDs arbitrarios requieren token o backend GEE.":
        "Examples: `555512151` Sierra Nevada · `4514` Picos de Europa · `11` Yellowstone. Arbitrary IDs require a token or the GEE backend.",
    "🔑 Autenticar GEE": "🔑 Authenticate GEE",
    "✓ Probar conexión": "✓ Test connection",
    "### 💾 Guardar el modelo entrenado": "### 💾 Save the trained model",
    "Mapa interactivo. Haz click en un marcador para ver sus detalles y poder **quitarlo** del análisis. Al seleccionar filas en la pestaña **Revisar puntos**, el mapa se centra en el **último punto seleccionado**. La **leyenda de colores** está abajo a la izquierda.":
        "Interactive map. Click a marker to see its details and **remove it** from the analysis. When selecting rows in the **Review points** tab, the map centres on the **last selected point**. The **colour legend** is at the bottom left.",
    "Capas activables (control ▤ arriba a la derecha): **Píxel S2 (10 m)**, **ventana de muestreo 10 m** (S2 y radar) y **20 m** (S2). Cambia a **Google Satélite** para más zoom.":
        "Toggleable layers (▤ control top right): **S2 pixel (10 m)**, **10 m sampling window** (S2 and radar) and **20 m** (S2). Switch to **Google Satellite** for more zoom.",
    "**Variables más decisivas del modelo Random Forest** usado en esta estimación — de arriba (más peso) a abajo. A la derecha, el **rango típico de borreguil** (p25–p75) cuando el modelo trae valores de referencia.":
        "**Most decisive variables of the Random Forest model** used in this estimate — from top (highest weight) to bottom. On the right, the **typical alpine wet meadow range** (p25–p75) when the model provides reference values.",
    "**Dispersión Altitud × NDVI** — separación entre clases. Pasa el ratón por un punto para ver su ID y probabilidad RF.":
        "**Elevation × NDVI scatter** — separation between classes. Hover over a point to see its ID and RF probability.",
    "**Recuento de puntos por categoría de decisión.**": "**Point count by decision category.**",
    "Nombre del área": "Area name",
    "Búsqueda en Nominatim (OSM). Cuanto más específico, mejor (incluir \"Parque Nacional/Natural\" suele ayudar).":
        "Nominatim (OSM) search. The more specific, the better (including \"Parque Nacional/Natural\" usually helps).",
    "🇪🇸 Usa **PNOA Falso Color IR 0,25 m** (gratis). Cobertura WMS IR en Andalucía, Cataluña y Canarias; se extrae automáticamente (en otras zonas, mejor el modelo base).":
        "🇪🇸 Uses **PNOA False-Colour IR 0.25 m** (free). IR WMS coverage in Andalusia, Catalonia and the Canary Islands; extracted automatically (elsewhere, the base model is better).",
    "Modelo universal (50 variables): no requiere fuentes extra ni claves.":
        "Universal model (50 variables): requires no extra sources or keys.",
    "Para generar puntos hace falta un área de estudio válida.":
        "A valid study area is required to generate points.",
    "El modelo elegido usa PlanetScope 3 m pero no hay PL_API_KEY: esas 10 variables irán vacías y la predicción será menos precisa.":
        "The chosen model uses PlanetScope 3 m but there is no PL_API_KEY: those 10 variables will be empty and the prediction will be less accurate.",
    "Aún no hay un modelo en memoria. Ejecuta el pipeline; para un modelo propio de tu zona, sube borreguiles verificados o marca filas en la tabla como borreguil y reentrena.":
        "There is no model in memory yet. Run the pipeline; for a model of your own area, upload verified alpine wet meadows or mark table rows as alpine wet meadows and retrain.",
    "Nombre del área protegida (será el nombre del fichero)":
        "Protected area name (will be the file name)",
    "Usa el nombre oficial del espacio protegido. Se guarda como rf_<nombre>.joblib en la carpeta de la app.":
        "Use the official name of the protected area. It is saved as rf_<name>.joblib in the app folder.",
    "📤 Cómo publicar el modelo para todos los usuarios online":
        "📤 How to publish the model for all online users",
    "Distribución de probabilidad Random Forest (nº de puntos por intervalo de probabilidad):":
        "Random Forest probability distribution (number of points per probability interval):",
    "Sin probabilidades RF disponibles.": "No RF probabilities available.",
    "El modelo actual no expone importancias de variables (reentrena o usa un modelo guardado con `train_v5.py`).":
        "The current model does not expose variable importances (retrain or use a model saved with `train_v5.py`).",
    "No hay variables numéricas suficientes para los boxplots.":
        "Not enough numeric variables for the boxplots.",
    "Autenticación lanzada (revisa el navegador).": "Authentication launched (check your browser).",
    "🌍 Usa **PlanetScope 3 m**. Key detectada; se extrae automáticamente (consume cuota Planet).":
        "🌍 Uses **PlanetScope 3 m**. Key detected; extracted automatically (consumes Planet quota).",
    "🌍 Este modelo necesita **PlanetScope 3 m**, pero no hay `PL_API_KEY`. Sin ella, esas variables van vacías (predicción degradada). Configúrala o elige otro modelo.":
        "🌍 This model needs **PlanetScope 3 m**, but there is no `PL_API_KEY`. Without it, those variables are empty (degraded prediction). Set it up or choose another model.",
    "El modelo en memoria es **preentrenado** (no se ha reentrenado con tu verdad-terreno). Puedes guardarlo igualmente con otro nombre, aunque para tu zona conviene marcar borreguiles verificados y reentrenar antes de guardar.":
        "The model in memory is **pretrained** (it has not been retrained with your ground truth). You can still save it under another name, though for your area it is best to mark verified alpine wet meadows and retrain before saving.",
    "💾 Guardar en la carpeta (local + git)": "💾 Save to the folder (local + git)",
    "✓ Marcar como borreguil verificado y reentrenar": "✓ Mark as verified alpine wet meadow and retrain",
    "🗑 Quitar del análisis": "🗑 Remove from the analysis",
    "Elimina los puntos seleccionados del mapa, la tabla y las descargas (no reentrena el modelo).":
        "Removes the selected points from the map, table and downloads (does not retrain the model).",
    "📈 Perfil espectral del punto vs. borreguiles de referencia":
        "📈 Spectral profile of the point vs. reference alpine wet meadows",
    "✕ Quitar selección": "✕ Clear selection",
    "Recuento por **combinación completa** (topografía · humedad · pureza):":
        "Count by **full combination** (topography · moisture · purity):",
    "Para mejor precisión en tu zona, sube borreguiles verificados en campo (presence-only) y vuelve a ejecutar.":
        "For better accuracy in your area, upload field-verified alpine wet meadows (presence-only) and run again.",
    "⬇ Descargar .joblib": "⬇ Download .joblib",
    "Alternativa robusta al guardado en carpeta: descarga el fichero y cópialo a borreguil_app/ (o súbelo al repo).":
        "Robust alternative to saving in the folder: download the file and copy it to borreguil_app/ (or upload it to the repo).",
    "🗑 Quitar este punto del análisis": "🗑 Remove this point from the analysis",
    "Probabilidad RF": "RF probability",
    "No se pudo resolver el WDPA ID. Para IDs fuera del cache hace falta un **token de Protected Planet** o el **backend GEE**. Alternativa: busca por nombre o sube un vector. Se usará bbox de los puntos.":
        "The WDPA ID could not be resolved. IDs outside the cache require a **Protected Planet token** or the **GEE backend**. Alternative: search by name or upload a vector. The points' bounding box will be used.",
    "**Modo: entrenado con tu verdad-terreno (presence-only)**":
        "**Mode: trained with your ground truth (presence-only)**",
    "No puedes quitar todos los puntos.": "You cannot remove all the points.",
    "No se encontró un polígono para ese nombre. Prueba a ser más específico (incluye \"Parque Nacional/Natural\") o sube un vector. Se usará bbox de los puntos.":
        "No polygon was found for that name. Try being more specific (include \"Parque Nacional/Natural\") or upload a vector. The points' bounding box will be used.",
    "No se pudo resolver el área. Se usará bbox de los puntos.":
        "The area could not be resolved. The points' bounding box will be used.",
    "⚠ No se pudo obtener la altitud del área (¿zona de agua, fuera de cobertura SRTM, o fallo temporal de la API de elevación?). Prueba sin filtro de altitud o repite en unos minutos.":
        "⚠ Could not get the area's elevation (is it a water body, outside SRTM coverage, or is the elevation API temporarily failing?). Try without an elevation filter or retry in a few minutes.",
    "⚠ No se generaron puntos. Revisa el área y los filtros de altitud.":
        "⚠ No points were generated. Check the area and the elevation filters.",
    "⚠ Pocos positivos (< 30). Recomendado: 30–150 para un modelo fiable en tu zona.":
        "⚠ Few positives (< 30). Recommended: 30–150 for a reliable model in your area.",
    "El fichero no se creó. Usa **⬇ Descargar .joblib**.":
        "The file was not created. Use **⬇ Download .joblib**.",
}
