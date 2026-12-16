# Tutorial — primera detección de pastos húmedos de alta montaña paso a paso

Este tutorial te lleva desde cero (sin nada instalado) hasta tu primer mapa de
pastos húmedos de alta montaña detectados. **No necesitas saber programar ni instalar Python.**

Tiempo estimado: **40–60 minutos**, de los cuales ~30 son la espera del alta en
Google Earth Engine (que se hace una sola vez).

> ¿Prefieres una referencia completa de cada opción? → [MANUAL.md](MANUAL.md)

---

## Índice

1. [Qué es un pasto húmedo de alta montaña y qué hace este programa](#1-qué-es-un-pasto-húmedo-de-alta-montaña-y-qué-hace-este-programa)
2. [Instalar el programa](#2-instalar-el-programa)
3. [Darte de alta en Google Earth Engine](#3-darte-de-alta-en-google-earth-engine)
4. [Conectar el programa con Earth Engine](#4-conectar-el-programa-con-earth-engine)
5. [Tu primera detección](#5-tu-primera-detección)
6. [Interpretar los resultados](#6-interpretar-los-resultados)
7. [Descargar y guardar el trabajo](#7-descargar-y-guardar-el-trabajo)
8. [Siguientes pasos](#8-siguientes-pasos)

---

## 1. Qué es un pasto húmedo de alta montaña y qué hace este programa

Un **pasto húmedo de alta montaña** (o cervunal higroturboso) es un prado húmedo de alta montaña:
vegetación densa y verde alimentada por agua permanente, rodeada de roca o pasto
seco. Son hábitats singulares, pequeños y sensibles al cambio climático, y están
poco cartografiados.

El programa los busca automáticamente:

1. Toma **puntos** sobre el terreno (los tuyos, o generados al azar).
2. Para cada punto descarga **datos de satélite y de terreno**: índices de
   vegetación y humedad (Óptico Sentinel-2), Radar Sentinel-1, altitud, pendiente,
   curvatura del terreno y textura de la imagen aérea.
3. Un modelo de **inteligencia artificial** (Random Forest), entrenado con 769
   puntos revisados en campo en Sierra Nevada, estima para cada punto la
   **probabilidad de ser pasto húmedo de alta montaña**.
4. Te lo muestra en un **mapa**, con tablas y gráficas, y te lo deja descargar.
5. Revisas los puntos y, con ellos, haces el **mapa de pastos húmedos de alta montaña** de tu zona.

---

## 2. Instalar el programa

> No hay instalación como tal: se descarga, se descomprime y se ejecuta.

### 2.1 Descargar

Descarga el archivo de tu sistema:

- **Si hay una versión publicada** en la página de
  [**Releases**](https://github.com/monitoreo-obsnev/borreguil-detector/releases),
  descárgala de ahí. No hace falta cuenta.
- **Si Releases está vacía**, descárgalo de la última compilación.
  Hace falta una cuenta de GitHub (es gratis) y haber entrado con ella: abre la
  [lista de compilaciones](https://github.com/monitoreo-obsnev/borreguil-detector/actions/workflows/build-standalone.yml?query=is%3Asuccess),
  entra en la primera (la más reciente), baja hasta **Artifacts** y pulsa el de tu
  sistema. Se descarga un `.zip` que tiene **otro dentro**: descomprime los dos. Cada
  compilación se puede descargar durante 30 días.

| Tu ordenador | Archivo a descargar |
|---|---|
| Windows 10/11 | `Borreguil-windows.zip` |
| macOS (Apple Silicon o Intel) | Nada: se instala con una línea en la app Terminal (2.2) |
| Linux (Ubuntu, Debian…) | `Borreguil-linux.tar.gz` |

> Ocupa bastante (varios cientos de MB) porque **lleva dentro todo lo necesario**:
> Python, las librerías científicas y los modelos ya entrenados.

### 2.2 Descomprimir y ejecutar

#### 🪟 Windows

1. Clic derecho en el `.zip` → **Extraer todo…**
2. Entra en la carpeta `Borreguil` y haz doble clic en **`Borreguil.exe`**.
3. Windows puede mostrar un aviso azul: **«Windows protegió su PC»**. Es normal en
   programas científicos sin firma comercial de pago. Pulsa **Más información** →
   **Ejecutar de todas formas**.

#### 🍎 macOS

En Mac no se descarga un programa: un instalador, como los de MonitorEO y eHabitat+,
prepara la app en tu cuenta. Sirve para Apple Silicon (M1-M4) e Intel, con **Safari
16.4 o posterior** (macOS 13.3 o posterior, o macOS 11 y 12 con Safari al día), porque
la ventana de la app usa su motor web. Tu versión de Safari: Safari → Acerca de Safari.
Si es anterior, actualiza macOS antes (Ajustes del Sistema → General → Actualización de
software); el instalador lo comprueba y, si hace falta, te lo dice antes de descargar
nada.

1. Abre la app **Terminal** (está en *Aplicaciones → Utilidades*; o pulsa **Cmd +
   Espacio** y escribe «Terminal»).
2. Copia esta línea, pégala en la Terminal y pulsa **Intro**:

   ```bash
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/monitoreo-obsnev/borreguil-detector/main/instalador/macos/instalar.command)"
   ```

3. Espera a que termine. La primera vez tarda unos minutos: descarga unos 0,3 GB
   (Python y las librerías científicas) y ocupa 1,4 GB. Si macOS pregunta si la Terminal
   puede acceder al Escritorio, pulsa **Permitir**.
4. Al acabar, la app se abre sola y queda **Borreguil** en el Escritorio. Para abrirla
   otro día: doble clic en ella. No sale ningún aviso de seguridad, porque la app la crea
   tu propio Mac.

Todo va a la carpeta **`Borreguil`** de tu cuenta (la de tus datos, ver la sección 7), sin
permisos de administrador. Para reinstalar o reparar, vuelve a pegar la misma línea:
si Python y las librerías ya están bien, solo pone al día la app (unos segundos). Si
tenías la versión anterior de Mac (la carpeta `Borreguil` descomprimida de
`Borreguil-macos-arm64.zip`), puedes borrar esa carpeta: tus modelos guardados siguen en
la carpeta `Borreguil` de tu cuenta.

**Sin Terminal**: descarga `Borreguil-macos.zip` de
[Releases](https://github.com/monitoreo-obsnev/borreguil-detector/releases),
descomprímelo y haz doble clic en **`Instalar Borreguil.command`**. Como no está
firmado, la primera vez macOS no lo deja abrir: pulsa **OK**, ve a **Ajustes del Sistema
→ Privacidad y seguridad**, baja hasta el final, pulsa **«Abrir igualmente»** y vuelve a
hacer doble clic. Se abre la Terminal y sigue como arriba, desde el paso 3.

#### 🐧 Linux

```bash
tar -xzf Borreguil-linux.tar.gz
cd Borreguil
./Borreguil
```

### 2.3 Qué debe ocurrir

Se abre una **ventana negra de consola** (no la cierres: es el motor del programa)
y, a los pocos segundos, la **ventana de la app**. Para cerrar el programa, cierra la
ventana de la app. En Mac, la app del Escritorio no abre consola: lo que escribiría va
al fichero `salida.log` de la carpeta `Borreguil`.

Si la ventana no se puede abrir (en Windows, si falta el motor de Edge), la app se abre
en tu **navegador**. Si tampoco, entra en la dirección que muestra la consola,
normalmente **http://localhost:8501**.

Al abrirse, el programa mira también si hay una **versión nueva de la app**. Si la hay,
la descarga, la comprueba y arranca con ella; la ventana dice «App actualizada» mientras
se abre. Sin internet, abre con la que ya tenía. No hace falta volver a descargar el
programa. Solo si una versión nueva necesita un programa nuevo (pasa muy pocas veces),
la app lo dice en un cuadro al abrirse y te lleva a las instrucciones.

Al abrirse, la app trae de GitHub los modelos nuevos o actualizados; en **Ayuda**, la
tarjeta **Esta instalación** dice si están al día. Todo lo que hace por internet va por HTTPS
(puerto 443).

> ⏳ El primer arranque puede tardar **30-60 segundos**. Los siguientes son rápidos.

---

## 3. Darte de alta en Google Earth Engine

**¿Por qué?** Earth Engine es el servicio de Google que procesa las imágenes de
satélite *en sus servidores*. Sin él, tu ordenador tendría que descargar gigabytes
de imágenes y una ejecución pasaría de segundos a decenas de minutos.

Es **gratuito para uso académico y de investigación**.

> 💡 **Para empezar no hace falta.** De entrada, la app calcula con la **cuenta
> compartida de MonitorEO**, sin cuenta propia (ver el paso 4). Date de alta si vas a
> usarla mucho, si quieres hacer mapas grandes o si se acaban las horas de cálculo de
> la cuenta compartida.

### 3.1 Crear el proyecto

1. Necesitas una **cuenta de Google** (vale la institucional).
2. Entra en **https://earthengine.google.com/** y pulsa **Get Started** (o
   *Sign Up*).
3. Regístrate indicando el uso **no comercial / académico** y describe brevemente
   tu investigación (p. ej. *"Mapping high-mountain wet meadows in Sierra Nevada,
   University of Granada"*).
4. Google te pedirá crear o elegir un **proyecto de Google Cloud**. Anota su
   **identificador**, con la forma `ee-tunombre`. **Lo necesitarás en el paso 4.**
5. La aprobación suele llegar en **minutos**, a veces en 24-48 h. Recibirás un
   correo.

### 3.2 Comprobar que está activo

Entra en **https://code.earthengine.google.com/**. Si te aparece un editor de
código, ya tienes acceso.

---

## 4. Conectar el programa con Earth Engine

**Con la cuenta compartida de MonitorEO no hay nada que hacer.** En **1 · Analizar**,
apartado **Datos de satélite**, viene elegida **Cuenta compartida**: la app calcula con
Earth Engine con la cuenta de MonitorEO, sin iniciar sesión. En **Ayuda**, la tarjeta
**Esta instalación** dice cuántas horas de cálculo te quedan este mes.

**Con tu propia cuenta** (después del paso 3). Esto se hace **una sola vez** por
ordenador:

1. En **Datos de satélite**, elige **Mi cuenta**.
2. En **Tu proyecto de Google Cloud**, escribe tu identificador (`ee-tunombre`).
3. Pulsa **Entrar con Google**. Se abre el navegador: elige tu cuenta de Google y
   **acepta los permisos**. Copia el código que te da y pégalo si te lo pide la consola.
4. Pulsa **Probar conexión**. Debe salir un mensaje de éxito.

Cuando la conexión funciona, la app recuerda el proyecto y la próxima vez arranca en
**Mi cuenta**. Para volver a la cuenta compartida, elige **Cuenta compartida**.

> 🔐 **Sobre los permisos:** con tu cuenta, autorizas a *tu propio programa, en tu
> ordenador*, a usar *tu* cuota de Earth Engine. Las credenciales se guardan solo en
> tu equipo. Nadie más las recibe. Con la cuenta compartida no das ningún permiso: la
> app pide al servicio de MonitorEO un permiso de una hora, y tus cálculos se cuentan
> con un identificador anónimo de tu ordenador.

---

## 5. Tu primera detección

La app va en tres pasos, que están siempre arriba: **1 · Analizar**, **2 · Revisar** y
**3 · Hacer el mapa**. A la derecha, **Sugerencias y errores**, **Ayuda** y el idioma
(**ES** / **EN**), que cambia toda la app al instante.

### Lo más rápido: el ejemplo

En la pantalla de inicio, pulsa **Prueba un ejemplo** (20 puntos de Sierra Nevada:
12 pastos húmedos de alta montaña y 8 no). La app los analiza sin preguntar nada más y,
en un minuto, abre los resultados (apartado 6).

### Con puntos al azar en Sierra Nevada

Vamos a buscar pastos húmedos de alta montaña en **Sierra Nevada** sin aportar datos
propios. En la pantalla de inicio, pulsa **Analiza mis puntos**: se abre **1 · Analizar**,
con las opciones en un panel que se sigue **de arriba abajo**.

### Paso 1 · Tu zona de estudio

Elige **Áreas protegidas** y, en **Buscar el área**, **Por nombre (OpenStreetMap)**.
Escribe `Sierra Nevada` y elige en la lista **Parque Nacional de Sierra Nevada ·
Andalucía, España**.

> También puedes buscarla **Por código WDPA** (`389011`, el Parque Nacional de Sierra
> Nevada), **subir o dibujar un polígono**, o usar **Alrededor de los puntos** (el
> rectángulo que engloba tus puntos). Para generar puntos al azar hace falta un área.

### Paso 2 · Tus puntos

En **Origen de los puntos**, elige **Generar puntos aleatorios** y configura:

| Opción | Valor para esta prueba | Por qué |
|---|---|---|
| Cuántos puntos | **150** | Suficiente para ver resultados; rápido. |
| Cómo se reparten | **Al azar, estratificados por altitud** | Reparte los puntos por franjas de altitud. |
| Altitud mínima y máxima (m) | **2000** y *(vacía)* | Los pastos húmedos de alta montaña son de alta montaña; sin límite superior. |
| Semilla (para repetirlo igual) | **42** (la que viene) | Con la misma semilla salen los mismos puntos. |

> En Sierra Nevada y en otros 13 espacios protegidos aparece también **Al azar, por
> clase de probabilidad**: los puntos caen en las áreas donde es probable el pasto
> húmedo de alta montaña. La «?» de **Cómo se reparten** explica cada opción.
>
> ¿Tienes tus propios puntos? Elige **Subir un archivo** y súbelos en **Puntos
> pendientes de verificar** (KML, GeoJSON, Shapefile o CSV con `lon` y `lat`; la
> plantilla está en la pantalla de inicio y en **Plantilla de datos de puntos**).

### Paso 3 · Modelo

En **Modelos para obtener puntos de entrenamiento candidatos**, deja el **Modelo 5 ·
ESRI** (sirve en cualquier sitio, AUC 0,847) y, en **¿Usar tus puntos para entrenar el
modelo?**, **No, usar el modelo como está**.

> **Comparar los modelos y cuál usar** abre la tabla de los seis. En Andalucía, Cataluña
> y Canarias el más preciso es el **Modelo 1** (PNOA + infrarrojo, AUC 0,948); en el
> resto de España, el **Modelo 4** (PNOA); en Portugal, el **Modelo 2**. Al analizar, la
> app comprueba que el modelo vale en tu zona y te dice cuál se recomienda.

### Paso 4 · Umbral

En **Umbral de presencia de pasto húmedo de alta montaña**, deja **Automático (Otsu)**
(viene por defecto).

> ⚠️ **Importante**: no lo pongas en *Manual* al trabajar en zonas nuevas. Un
> umbral fijo puede dejar fuera casi todo, porque las probabilidades se
> recalibran en cada región.

### Paso 5 · Datos de satélite e imágenes aéreas

Deja lo que viene: **Cuenta compartida** (Earth Engine, apartado 4), los **años de las
imágenes de satélite** de 2017 a la actualidad y, en **Imágenes aéreas**, **Mundial ·
ESRI World Imagery**.

> Sin Earth Engine, elige **Microsoft Planetary Computer**: no pide cuenta, pero es más
> lento y sin radar; la app usa sola la versión del modelo sin radar (AUC 0,833 frente a
> 0,847).

### Paso 6 · Analizar

Pulsa **Analizar y ver los resultados**, al final del panel. A la derecha, el mapa
enseña tu zona y tus puntos antes de empezar: comprueba que todo cae donde esperas.

Verás el progreso por fases. La nota del modelo dice cuánto tarda: con el Modelo 5 y
Earth Engine, unos **1,6 minutos por cada 100 puntos** (con 150, unos 2-3 minutos). Con
Microsoft Planetary Computer tarda bastante más.

---

## 6. Interpretar los resultados

Al terminar, la app abre **Resultados**. Arriba:

- **Análisis terminado**, con el número de puntos, y **Revisa la lectura**: en cuántos
  puntos se pudo leer cada fuente (imagen aérea, relieve, Óptico Sentinel-2 y Radar
  Sentinel-1).
- Cuatro tarjetas: cuántos puntos son **pastos húmedos de alta montaña** según el modelo,
  cuántos **no**, cuántos son **inciertos**, y el **acierto con tus puntos** (si traen
  etiquetas de campo).
- **Modelo usado**: qué modelo ha dado las probabilidades. Al pulsarla se abre **Modelo
  usado y acierto con tus puntos de campo**.
- **Quién revisa** y **Perfil** (estudiante, gestor/a o investigador/a), los dos
  opcionales: se apuntan en cada punto que revises o añadas y salen en las descargas.

Debajo hay cinco vistas: **Mapa**, **Tabla**, **Tipos**, **El modelo** y **Descargas**. A la
derecha, **Siguiente paso** dice qué hacer después; al final de la pantalla,
**Siguiente → 2 · Revisar**.

### Mapa

Los puntos sobre la ortofoto: **verde**, pasto húmedo de alta montaña (lo dice el modelo
o tu revisión); **rojo**, no lo es (y gris, sin predicción). La leyenda está abajo a la
izquierda. Pincha en un punto para ver su globo; el aro blanco marca el punto elegido.
Las capas del mapa salen plegadas: se abren desde el icono ▤ de arriba a la derecha.

Con **Añadir puntos pinchando en el mapa** puedes añadir sitios que conoces: pinchas,
contestas debajo si hay pasto húmedo de alta montaña y el punto entra como un dato de
campo más (borde blanco).

### Tabla

Cada punto con sus cifras: probabilidad, resultado, tipo y las 3 variables que más pesan
en el modelo. Pincha en el nombre de una columna para ordenar; al pasar el ratón por él,
se explica. Selecciona filas y pulsa **Revisar** para llevarlas a **2 · Revisar**.

### Tipos

1. **Reparto de las probabilidades.** **Lo ideal son dos "montañas"** separadas: una
   baja (los que no son pasto húmedo de alta montaña) y otra alta (los que sí). Si sale
   una sola masa central, el modelo no está distinguiendo bien en esa zona. La raya
   marca el umbral; los puntos cerca de ella son los primeros que conviene revisar.
2. **Puntos por resultado** (la columna «Resultado» de la tabla):

| Resultado | Qué significa |
|---|---|
| Pasto húmedo de alta montaña verificado | Una persona lo dio por pasto húmedo de alta montaña (fichero de campo, 2 · Revisar o añadido en el mapa). |
| Pasto húmedo de alta montaña probable | Probabilidad **≥ 0,700**. Los más fiables. |
| Posible pasto húmedo de alta montaña | Entre el umbral y 0,700. Merecen revisión. |
| Incierto | Entre 0,200 y el umbral. Zona dudosa. |
| Dudoso (campo) | Marcado como dudoso en campo: no entrena. |
| No es pasto húmedo de alta montaña (verificado) | Probabilidad ≤ 0,200, o una persona lo dio por no pasto húmedo de alta montaña. |

3. **Tipos de pasto húmedo de alta montaña**: cuántos hay de cada categoría, cada una
   con su color (el mismo en toda la app: arroyo verde, laguna azul, ladera amarillo
   verdoso), según la **clasificación jerárquica del tipo**:

- **Topografía**: arroyo · laguna · ladera
- **Humedad**: húmedo · seco
- **Homogeneidad del píxel**: homogéneo · heterogéneo con agua · heterogéneo con roca

> La *homogeneidad* se propone como en el mapa: cuánto verde hay en el píxel de 10 m del
> punto, según su NDVI de inicio de verano. Es **homogéneo** si llega al 75 %; si no,
> **heterogéneo con agua** si el píxel es agua o toca agua, y **heterogéneo con roca** si no. Necesita
> Earth Engine; sin él, la homogeneidad se queda sin propuesta (—).

### El modelo

**En qué se fija el modelo: lo que más pesa** (léelo de arriba abajo) y, debajo, **Las
que más pesan, grupo a grupo**: cómo son esas variables en cada grupo de puntos (pasto
húmedo de alta montaña frente a no, por humedad o por topografía), en **Cajas**,
**Curvas de distribución**, **Diferencia estandarizada de medianas** o **Dos variables a
la vez**. Al pasar el ratón por una barra, una caja o un punto, el globo dice también
**qué mide** esa variable.

### Descargas

**Los puntos**: Excel con todos los puntos y sus variables, CSV (para R, Python o QGIS),
`puntos.geojson` (para volver a cargar tu trabajo), el mapa para abrir sin la app (HTML)
y el área de estudio (GeoJSON). Si has reentrenado el modelo o has hecho uno desde cero,
también **Guardar modelo entrenado** (apartado 8).

### 2 · Revisar

Aquí miras cada punto sobre la ortofoto y dices si es pasto húmedo de alta montaña.
Arriba, cuántos llevas revisados y la lista de puntos: encima eliges cuáles salen y en
qué orden (*Sin revisar*, *Dudosos primero*, *Todos*, o por probabilidad, de menos a
más o de más a menos).

- **Mapa de todos los puntos**: pincha en un punto para abrirlo; el aro blanco marca el
  que tienes abierto. Dentro del mapa, **Deseleccionar el punto** lo cierra (o
  **Deseleccionar puntos**, si has marcado varios en la tabla). Las capas salen plegadas
  (icono ▤).
- **La ficha del punto**: el valor de las variables que más pesan, la gráfica **📈 Este
  punto frente a los pastos húmedos de alta montaña verdaderos** (dónde cae el punto
  entre los pastos húmedos de alta montaña con los que se entrenó el modelo; al pasar el
  ratón, dice qué mide cada variable) y el mapa del punto: la ortofoto con el píxel de
  10 m en amarillo.
- **La revisión, en dos pasos:**
  1. **¿Es pasto húmedo de alta montaña?** Sí, No o No estoy seguro/a, y **¿Cuánta
     certeza tienes?** (alta, media o baja; opcional).
  2. **Tipo**, solo si es sí: la app propone **Topografía**, **Humedad** y **Píxel
     homogéneo o heterogéneo**, y tú los aceptas, los corriges o eliges «No lo he podido
     ver». La «?» de cada uno explica sus categorías.

**Guardar y siguiente punto** guarda las dos cosas a la vez; **Deshacer** deshace la
última, y **Quitar del análisis** quita los puntos. Abajo, la tabla **Todos los puntos**
permite marcar varios (la casilla de la izquierda de cada fila) y revisarlos juntos. Si
en «¿Usar tus puntos para entrenar el modelo?» has elegido «Sí», al cambiar el sí o el
no el modelo se vuelve a entrenar al momento. Con todos los puntos revisados, debajo del
formulario sale **Siguiente → 3 · Hacer el mapa**.

---

## 7. Descargar y guardar el trabajo

1. Ve a **Resultados → Descargas**.
2. Recomendado: **`puntos.geojson`** (para QGIS/ArcGIS) y **Excel** (para revisar).
3. El **mapa HTML** se abre en cualquier navegador sin el programa: ideal para
   enviarlo a alguien.

> 💡 `puntos.geojson` guarda lo que has hecho a mano: los puntos verificados y los
> tipos revisados. Para seguir otro día, cárgalo en **Tus puntos** al
> empezar y no tendrás que repetirlo.

Los ficheros del análisis **no se guardan solos**: descárgalos en **Descargas**. En
esta carpeta quedan los modelos guardados con «Guardar en la app», los modelos
nuevos de GitHub y el proyecto de Earth Engine:

| Sistema | Carpeta |
|---|---|
| Windows | `C:\Users\TU_USUARIO\Borreguil` |
| macOS / Linux | `~/Borreguil` |

---

## 8. Siguientes pasos

### Mejorar la precisión en TU zona

El modelo aprendió en Sierra Nevada; mejora si le enseñas ejemplos locales:

1. Descarga la **plantilla de datos de puntos** (pantalla de inicio). Una fila por
   punto: `lon`, `lat` (grados) y `presence` (**1** pasto húmedo de alta montaña, **0** no; `doubtful`
   = 1 si no lo sabes). **Incluye ausencias**: la app no se las inventa.
2. Guárdala como CSV y súbela en **Tus puntos** («Puntos pendientes de verificar») o,
   aparte, en **Puntos ya verificados para validación externa**.
3. Analiza. Por defecto se usa el modelo tal cual, y **Modelo usado y acierto con
   tus puntos de campo** dice cuántos acierta.
4. En **¿Usar tus puntos para entrenar el modelo?** elige **Sí, sumar mis puntos a los
   del modelo (reentrenar)**: se reentrena con sus 769 puntos **más** todos los tuyos con
   etiqueta (fichero, **2 · Revisar** y los añadidos en el mapa). Si tienes muchos
   (al menos 15 de pasto húmedo y 15 sin él; mejor 100), también puedes elegir **Sí,
   hacer un modelo nuevo solo con mis puntos (desde cero)**, con las variables del
   modelo elegido. Desde entonces, cada punto verificado o añadido lo vuelve a entrenar
   al momento. El acierto en tus puntos se mide por zonas.
5. Guárdalo en Resultados → **Descargas** → **Guardar modelo entrenado**: «Guardar en la app» o «Descargar el modelo». Guarda también tus puntos:
   si otro día lo eliges y lo vuelves a reentrenar, se suman a los nuevos.

### Hacer el mapa de pastos húmedos de alta montaña

**3 · Hacer el mapa** (necesita Earth Engine) entrena otro modelo con tus puntos
revisados y lo aplica a cada píxel de 10 m. Eliges qué cartografiar (**Pasto húmedo de
alta montaña sí o no**, **Por topografía**, **Por humedad** o **Por topografía y
humedad**) y sigues cinco pasos:

1. **Datos**: «¿Está todo listo para hacer mi mapa?», «¿Son bastantes puntos?» (mínimo
   100 puntos con 33 pastos húmedos de alta montaña y 67 ausencias; recomendado 250 con
   83 y 167), «Elige las variables predictoras del mapa» y «Quitar las variables
   correlacionadas» (ninguna, con VIF o con PCA, que se aplican con su botón y dicen qué
   variables se quedan y por qué).
2. **Tabla de entrenamiento**: lee el valor de cada variable en el píxel de 10 m de cada
   muestra, en Earth Engine.
3. **Modelo**: «Entrenar y validar» (validación por zonas) y «Calcular la curva de
   rendimiento», que dice si más puntos mejorarían el mapa en tu zona.
4. **Mapa**: el mapa de tu zona, para descargar en GeoTIFF. Pincha en un píxel para ver
   su categoría y su probabilidad.
5. **Peso**: cuánto pesa cada variable en el modelo del mapa.

Ver el [manual, sección 10](MANUAL.md#10-clasificación-jerárquica-del-tipo).

---

## Problemas frecuentes

| Síntoma | Solución |
|---|---|
| Windows bloquea el programa | **Más información** → **Ejecutar de todas formas**. |
| macOS no deja abrir `Instalar Borreguil.command` («no se puede comprobar», «no se puede abrir») | Instálalo con la línea de la Terminal (2.2), que no lo pide, o **Ajustes del Sistema → Privacidad y seguridad → «Abrir igualmente»**. «Clic derecho → Abrir» ya no sirve desde macOS 15. |
| El instalador de Mac dice «ERROR» | Lee lo que dice encima. Casi siempre es la conexión: vuelve a pegar la línea. Si dice que la Terminal no tiene permiso para entrar en el Escritorio: **Ajustes del Sistema → Privacidad y seguridad → Archivos y carpetas → Terminal**, activa **Escritorio** y vuelve a pegarla. |
| En Mac, la app del Escritorio no se abre | Mira las últimas líneas de `Borreguil/salida.log` en tu carpeta personal. Vuelve a pegar la línea del instalador (2.2): repara lo que falte. |
| En Mac, la ventana sale en blanco o dice «Este Mac necesita una actualización» | Tu Safari es anterior a la 16.4 (macOS 13.0-13.2 sin actualizar, por ejemplo). Actualiza macOS en **Ajustes del Sistema → General → Actualización de software**: basta con la última versión del tuyo. Mientras, con la app abierta, entra con Chrome o Firefox en la dirección que da la ventana, normalmente **http://localhost:8501** (en Safari tampoco se ve). |
| La ventana de la app no se abre o sale en blanco | El programa abre entonces el navegador; si tampoco, entra en la dirección que da la consola, normalmente **http://localhost:8501**. También puedes abrirlo con `Borreguil --navegador`. |
| **Solo detecta 1 o 2 puntos** | Casi seguro tienes el umbral en **Manual**. Cámbialo a **Automático (Otsu)**. |
| Va lentísimo | En **Datos de satélite**, usa Earth Engine (**Cuenta compartida** o **Mi cuenta**) en vez de **Microsoft Planetary Computer**. |
| Error de Earth Engine | Con **Mi cuenta**: revisa el identificador del proyecto y vuelve a **Entrar con Google**. Con la **Cuenta compartida**: prueba más tarde o usa tu proyecto. |
| «Has gastado las horas de cálculo de este mes» | Se han acabado las de la cuenta compartida de MonitorEO: usa tu propio proyecto (paso 4) o espera al día 1. |
| El radar (Sentinel-1) sale «omitida» | Solo se lee con Earth Engine; con Microsoft Planetary Computer la app usa sola la versión del modelo sin radar. |
| Sin texturas de la imagen aérea | Windows puede bloquear scikit-image; la app avisa y rellena las texturas con un valor típico (probabilidad menos fiable). |
| «Sin conexión con GitHub» o red con cortafuegos (aula) | Todo va por HTTPS, puerto 443: hay que dejarlo salir hacia Earth Engine y `raw.githubusercontent.com`. |

¿Sigue sin funcionar? **Sugerir un cambio o informar de un error** (en **Ayuda**, o
arriba, **Sugerencias y errores**; también al final del panel de **1 · Analizar**) abre
una *issue* o, sin cuenta de GitHub, un formulario anónimo. Para que
el equipo vea qué pasó, pulsa ahí **→ Enviar los
registros de este ordenador** (o **Enviar los registros**, debajo del error): enseña las
últimas líneas de lo que hizo la app, sin tu nombre, correo ni carpetas, y las envía con
el formulario anónimo. Manual en la
[wiki](https://github.com/monitoreo-obsnev/borreguil-detector/wiki).
