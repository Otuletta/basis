# basis

*[English version](README.en.md) · [Vídeo](https://youtu.be/b943oNOoVTk)*

basis revisa artículos científicos. Lee el artículo junto con sus datos, su código y sus suplementos, extrae sus afirmaciones principales y comprueba cada una con la evidencia de la carpeta. Cuando hay datos, rehace los cálculos. Al final escribe un informe por artículo, al que llamamos *dossier*, con una recomendación: aceptar, revisión menor, revisión mayor o rechazar.

Todo lo que dice basis va acompañado de la frase exacta del artículo o del archivo que lo respalda, con su página. Además, un comando aparte vuelve a comprobar todas esas citas sin llamar a ningún modelo de IA.

Hay una regla que ha guiado el diseño: acusar a unos autores de un error que no existe es peor que decir «no se puede saber». Por eso, antes de que una sospecha llegue al dossier, basis le pide a un modelo, en una consulta aparte, que defienda a los autores. Lo que no resiste esa defensa se retira, y lo que queda en duda se convierte en una pregunta para los autores, no en una acusación.

## Lo que necesitas

- **Un equipo con macOS o Windows** y conexión a internet. basis se ha probado en los dos.
- **Una clave de API** de Anthropic, OpenAI o Google (Gemini), con saldo. Revisar un artículo cuesta alrededor de 0,50 USD. Más abajo se explica cómo conseguirla.
- **Si no tienes clave**, puedes repetir gratis nuestra revisión de las cinco carpetas del concurso (sección [Repetir nuestra revisión sin clave](#repetir-nuestra-revisión-sin-clave)) o usar un modelo que funcione en tu propio equipo (sección [Sin clave: un modelo en tu equipo](#sin-clave-un-modelo-en-tu-equipo)).

No hace falta tener Python instalado: los pasos 2 y 5 lo instalan todo.

## Instalación (una sola vez)

### 1. Abre una terminal

La terminal es una ventana en la que se escriben órdenes. Cada orden se escribe (o se pega) y se ejecuta pulsando Intro.

- **macOS:** pulsa Cmd + Espacio, escribe `Terminal` y pulsa Intro.
- **Windows:** abre el menú Inicio, escribe `PowerShell` y pulsa Intro.

### 2. Instala uv

[uv](https://docs.astral.sh/uv/) es la herramienta que descarga Python y todo lo que basis necesita. Copia en la terminal la orden de tu sistema y pulsa Intro.

En macOS:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

En Windows:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Cuando termine, **cierra la terminal y abre una nueva**; si no, la terminal todavía no encontrará uv. Para comprobar que está instalado, escribe `uv --version`: debe aparecer un número de versión.

### 3. Descarga basis

En la página de este repositorio en GitHub, pulsa el botón verde **Code** y luego **Download ZIP**. Descomprime el archivo donde quieras, por ejemplo en tu carpeta de Documentos. Obtendrás una carpeta llamada `basis-main`. En Windows puede quedar una carpeta `basis-main` dentro de otra: usa la interior, la que contiene `pyproject.toml`.

Si usas Git, también puedes clonarlo:

```bash
git clone https://github.com/Otuletta/basis.git
```

### 4. Entra en la carpeta de basis desde la terminal

Escribe `cd` seguido de un espacio, arrastra la carpeta de basis desde el explorador de archivos hasta la ventana de la terminal (así su ruta se escribe sola) y pulsa Intro.

### 5. Instala basis

```bash
uv sync
```

La primera vez tarda unos minutos, porque descarga Python 3.12 y las bibliotecas que usa basis. Las versiones son exactamente las del archivo `uv.lock`, las mismas con las que se hicieron nuestras pruebas.

## Consigue una clave de API

Basta con una de estas tres. Cada proveedor cobra por uso, así que necesitas una cuenta con saldo.

| Proveedor | Dónde se crea la clave | Nombre de la variable |
|---|---|---|
| Anthropic | [platform.claude.com/settings/keys](https://platform.claude.com/settings/keys) | `ANTHROPIC_API_KEY` |
| OpenAI | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) | `OPENAI_API_KEY` |
| Google | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) | `GEMINI_API_KEY` |

Dos avisos:

- **Gemini necesita una clave con facturación activada.** La gratuita no incluye el modelo más potente que usa basis y sus límites diarios no alcanzan para revisar un artículo.
- **Con OpenAI, las cuentas nuevas o con poco gasto acumulado** tienen un límite de uso por minuto más bajo. basis espera y reintenta solo, pero la revisión tarda más.

No hace falta configurar nada todavía: la forma más fácil de darle la clave a basis es pegarla en la página, como se explica a continuación.

## Revisar artículos en el navegador

Es la forma más sencilla de usar basis.

1. En la terminal, dentro de la carpeta de basis, escribe:

   ```bash
   uv run basis abrir
   ```

   Se abrirá basis en tu navegador. Si no se abre, copia en el navegador la dirección que aparece en la terminal (normalmente `http://127.0.0.1:8765`).

2. **Pon tu clave.** Pulsa **APIs**, arriba a la derecha. Elige tu proveedor, pega la clave y pulsa **Comprobar y usar**. Si dejas marcada la casilla «Recordarla en este equipo», basis la guarda en un archivo llamado `.env`, dentro de su carpeta, y no tendrás que volver a ponerla. La clave no sale de tu equipo salvo para ir a su proveedor.

3. **Añade los artículos.** Arrastra a la página la carpeta de un artículo, varias carpetas o una carpeta que contenga varias; también puedes pulsar **Elegir PDF**. Conviene que cada artículo vaya en su propia carpeta, con sus datos, su código y sus suplementos, como las carpetas del concurso: cuanta más evidencia tenga basis, más cosas puede comprobar.

4. basis muestra cuánto costará y cuánto tardará. Pulsa **Revisar**. Verás la revisión mientras se escribe; un artículo tarda alrededor de un minuto.

5. Al terminar, pulsa **Abrir la revisión**. Cada frase subrayada abre a un lado sus detalles y la cita que la respalda.

Las revisiones se guardan en la carpeta `revisiones`, dentro de la carpeta de basis. Para volver a ver una revisión anterior, pulsa **Abrir una revisión** en la portada.

Para cerrar basis, vuelve a la terminal y pulsa Ctrl + C.

## Revisar desde la terminal

Si prefieres no usar el navegador, basis también funciona solo desde la terminal. En ese caso, la clave se le da en el archivo `.env`:

1. Haz una copia del archivo `.env.example` y llámala `.env` (en macOS: `cp .env.example .env`; en Windows: `copy .env.example .env`).
2. Abre `.env` con un editor de texto (en macOS: `open -e .env`; en Windows: `notepad .env`) y pega tu clave justo después del signo `=` de su línea, sin espacios. Por ejemplo: `ANTHROPIC_API_KEY=sk-ant-...`
3. Guarda el archivo.

Si ya guardaste la clave desde la página, este paso está hecho.

Después, para revisar una carpeta:

```bash
uv run basis revisar ruta/a/la/carpeta
```

En lugar de escribir la ruta, puedes arrastrar la carpeta a la terminal. Acepta un PDF suelto, la carpeta de un artículo o una carpeta que contenga varias.

Al terminar, en `revisiones/` encontrarás:

- una carpeta por artículo, con su `dossier.md` (el informe, que se puede leer con cualquier editor de texto) y su `dossier.json` (los mismos datos para un programa);
- `coleccion.md` y `coleccion.json`, con un resumen de todos los artículos juntos;
- `ejecucion.json`, con cada llamada a un modelo: cuál fue, cuánto costó y cuánto tardó;
- `respuestas.json`, la grabación de todas las respuestas de los modelos, que permite repetir la revisión idéntica;
- `entrada/`, una copia de los PDF para que el navegador muestre sus páginas.

Algunas opciones útiles:

- `--idioma en` escribe la revisión en inglés (`es` para español). Por defecto se usa el idioma del sistema.
- `--proveedor openai` elige el proveedor si tienes varias claves. Sin esta opción se usa el que elegiste en la página o, si no elegiste ninguno, el primero con clave en este orden: Anthropic, OpenAI y Google. Sus valores son `anthropic`, `openai`, `gemini` y `local`.
- `-o otra/carpeta` guarda la revisión en otra carpeta en lugar de `revisiones/`.

Para ver todas las opciones: `uv run basis revisar --help`.

Para comprobar después que cada cita de una revisión está, palabra por palabra, en su archivo y en la página indicada, y que los archivos no han cambiado desde entonces:

```bash
uv run basis auditar ruta/a/la/carpeta -o revisiones
```

Esta comprobación no llama a ningún modelo y no cuesta nada.

## Repetir nuestra revisión sin clave

La carpeta `ejemplo` contiene la grabación de nuestra revisión de las cinco carpetas del concurso (`AI_Robotix_Hackathon_Papers`). Con ella, basis rehace esa revisión completa sin llamar a ningún modelo: no necesita clave ni cuesta nada. Los dossiers de esa revisión también se pueden leer directamente en GitHub, por ejemplo `ejemplo/02_Cohen_2018_CancerSEEK/dossier.md`, y `ejemplo/ejecucion.json` detalla las 79 llamadas con su modelo, su coste y su tiempo.

```bash
uv run basis revisar ruta/a/AI_Robotix_Hackathon_Papers --repetir ejemplo -o revisiones/ejemplo
```

Tarda unos segundos (hasta un minuto en un ordenador lento), más lo que tarde la descarga de la primera vez (ver abajo). Las respuestas de los modelos salen de la grabación, pero todo lo demás se vuelve a ejecutar de verdad: la búsqueda de cada cita en sus archivos, el código de los recálculos, las comprobaciones estadísticas, la aplicación de la defensa de los autores y la recomendación final. El resultado son los mismos dossiers que obtuvimos nosotros.

Dos cosas que conviene saber:

- **Necesita internet la primera vez.** La revisión original usó archivos que los artículos citan, como el repositorio de código de CancerSEEK, y basis los vuelve a descargar (unos 140 MB) y comprueba que sean idénticos byte a byte. Después quedan guardados en `~/.cache/basis/descargas`.
- **Los dossiers están en inglés,** porque esa revisión se hizo en inglés. Una repetición conserva siempre el idioma de su grabación.

Para verla en el navegador, escribe `uv run basis abrir` y pulsa **Abrir una revisión**. Para comprobar sus citas:

```bash
uv run basis auditar ruta/a/AI_Robotix_Hackathon_Papers -o revisiones/ejemplo
```

## Cómo leer una revisión

**La recomendación** es una de estas cuatro: aceptar, revisión menor, revisión mayor o rechazar. Lleva una confianza (alta, media o baja) y una explicación de lo que la decide.

**Cada afirmación** del artículo recibe uno de tres veredictos:

- **Verificada:** la evidencia de la carpeta la respalda.
- **Contradicha:** hay evidencia en la carpeta que la contradice, y esa evidencia ha resistido la defensa.
- **No evaluable:** la carpeta no contiene lo necesario para saberlo. No es un juicio contra el artículo.

La confianza de cada veredicto depende del tipo de evidencia: es más alta si basis rehízo el cálculo con los datos, y más baja si solo pudo leer el texto. Nunca depende de lo seguro que se declare el modelo.

**Los hallazgos** son los problemas concretos. Los que la defensa confirmó aparecen como problemas; los que dejó en duda, como dudas sin confirmar, y generan preguntas para los autores. Las sospechas que la defensa desmontó no desaparecen sin más: se listan aparte, como sospechas retiradas, junto con el motivo. La información que falta no pasa por la defensa, porque no acusa a nadie de un error.

**Datos y código** muestra cada cálculo que basis rehízo con los datos de la carpeta, el código que usó, la cifra del artículo y la que obtuvo.

## Cómo funciona

1. **Lectura.** basis lee el PDF y también Word, LaTeX, HTML, Markdown y texto; tablas en CSV, Excel, OpenDocument, SPSS, Stata y R; código y archivos comprimidos. Distingue el artículo de sus suplementos y de las correcciones publicadas. Además descarga lo que el propio artículo cita y es público (repositorios de GitHub, Zenodo, Figshare, OSF, Dataverse, GEO o los suplementos del artículo en Europe PMC), con límites de tamaño y de tiempo. Nunca busca opiniones de otros sobre el artículo.
2. **Mapa.** Un modelo lee la carpeta completa y extrae entre tres y siete afirmaciones, las centrales primero, cada una con su frase literal. También describe el diseño del estudio, escribe un resumen de menos de 150 palabras y anota lo que el artículo no informa.
3. **Comprobación de cada afirmación.** Para cada afirmación, un modelo busca la evidencia a favor y en contra. Cada cita que devuelve se busca en los archivos. Si aparece palabra por palabra, o casi (con sus números y negaciones intactos, y entonces marcada como cita casi literal), basis guarda las palabras del propio archivo; si no, se descarta. Un veredicto «contradicha» sin una cita comprobada que lo contradiga pasa a «no evaluable».
4. **Números.** Lo que se puede comprobar sin un modelo se comprueba sin modelo: intervalos de confianza descentrados, valores P que no encajan con su intervalo, porcentajes que no salen de sus recuentos. Si la carpeta trae datos, un modelo escribe código para recalcular cifras concretas del artículo, y basis lo ejecuta en un entorno aislado y compara el resultado con la cifra publicada, teniendo en cuenta el redondeo.
5. **Defensa.** Cada sospecha que acusa a los autores pasa por una consulta aparte con la instrucción contraria: buscar la explicación benigna (unidades, redondeo, subgrupos, una errata ya corregida). Si la sospecha cae, se retira; si queda en duda, se convierte en pregunta; si solo se sostiene en parte, se conserva únicamente esa parte. La hace el modelo más potente, salvo los problemas menores dentro de una afirmación, que van al modelo medio.
6. **Recomendación.** Un modelo la redacta a partir de todo lo anterior, dentro de unas reglas fijas: no se recomienda rechazar sin un problema mayor confirmado en una afirmación central, y un problema así impide recomendar solo una revisión menor.
7. **Colección.** Si se revisan varios artículos a la vez, basis escribe además un resumen conjunto: tensiones entre artículos, datos o recursos que comparten y qué evidencia adicional haría falta.

Los artículos se revisan en paralelo, y cada etapa empieza en cuanto tiene lo que necesita.

## Modelos, tiempo y coste

basis usa tres modelos de cada proveedor: uno rápido para tareas pequeñas, uno medio para la mayor parte del trabajo y uno alto para la mayor parte de la defensa.

| Proveedor | Rápido | Medio | Alto |
|---|---|---|---|
| Anthropic | Claude Haiku 5.5 | Claude Sonnet 5.5 | Claude Opus 5.5 |
| OpenAI | GPT-6 Luna | GPT-6.2 Sol | GPT-6.2 Astra |
| Google | Gemini 3.5 Flash-Lite | Gemini 4 Hydrogen | Gemini 4 Carbon |

Los identificadores exactos de los modelos son `claude-haiku-5-5`, `claude-sonnet-5-5` y `claude-opus-5-5`; `gpt-6-luna`, `gpt-6.2-sol` y `gpt-6.2-astra`; y `gemini-3.5-flash-lite`, `gemini-4-hydrogen` y `gemini-4-carbon`. El esfuerzo de razonamiento es bajo en los modelos rápido y medio, y medio en el alto.

Nuestra revisión de las cinco carpetas del concurso con Anthropic, partiendo de cero (sin respuestas guardadas de ejecuciones anteriores):

| | Tiempo | Coste |
|---|---|---|
| Las cinco carpetas | 1 min 31 s | 2,66 USD |
| Cada artículo | entre 33 y 54 s | entre 0,38 y 0,84 USD |

El tiempo de cada artículo cuenta desde que basis empieza a consultar al modelo. Antes hay una parte que se hace en tu ordenador (leer los PDF y las tablas, y descargar y comprobar lo que el artículo cita), y esa parte depende de lo rápido que sea el equipo: en nuestro Mac llevó unos 34 s para las cinco carpetas a la vez. En un PC con Windows bastante más lento, revisar solo Cohen et al. (2018) tardó 1 min 35 s: 67 s preparando sus archivos y 28 s con el modelo. Costó 0,40 USD y salió revisión menor, igual que en el Mac.

El artículo más caro es el de Mathys et al. (2019), porque su carpeta es la más grande, con unos 137 000 caracteres de texto. Ese mismo día, otras revisiones completas partiendo de cero, con esta versión o con otras muy parecidas, costaron entre 2,28 y 2,87 USD. Antes de empezar, basis estima el coste y el tiempo de cada carpeta según su tamaño, y ajusta la estimación con tus propias revisiones. Es una orientación, no un tope: lo que más encarece una revisión es cuántas sospechas llegan a la defensa, y eso no se sabe de antemano. En una prueba con Gemini, un artículo estimado en 0,30 USD costó 0,77 USD.

Las mismas cinco carpetas con cada proveedor, también partiendo de cero, con una versión de basis de unas horas antes:

| Proveedor | Tiempo | Coste |
|---|---|---|
| Anthropic | 1 min 27 s | 2,28 USD |
| OpenAI | 2 min 05 s | 2,01 USD |
| Google | 1 min 42 s | 2,36 USD |

Los tres terminaron sin errores. OpenAI fue más severo: recomendó revisión mayor en tres de los cinco artículos. Gemini fue más indulgente y envió menos sospechas a la defensa.

## Sin clave: un modelo en tu equipo

Si tienes [Ollama](https://ollama.com) instalado, basis puede usar uno de sus modelos sin clave y sin coste. Descarga antes el modelo con `ollama pull qwen3:14b`, y luego:

```bash
uv run basis revisar ruta/a/la/carpeta --local qwen3:14b
```

En la página, el mismo modelo se elige en **APIs**, pestaña **Local**. Es bastante más lento y menos fiable que los modelos de pago. En un artículo de prueba con seis errores sembrados a propósito, qwen3:14b encontró cinco sin acusar en falso ninguno, pero tardó 32 minutos. Recomendamos modelos de unos 14 000 millones de parámetros o más, con un contexto amplio. Si un artículo no cabe en el contexto del modelo, basis lo dice en lugar de recortarlo.

## Seguridad

El código que escriben los modelos para recalcular cifras se ejecuta en tu equipo, así que basis lo aísla. En macOS, el propio sistema le impide escribir en el disco, conectarse a internet, lanzar otros programas y leer tus carpetas personales; además, un vigilante dentro de Python y unos límites de recursos lo frenan. En Windows solo funciona el vigilante, más un límite de 90 s por cálculo, así que ahí recomendamos ejecutar basis dentro de una máquina virtual sin tus datos personales ni tus claves.

## Si algo falla

- **La terminal dice que no encuentra `uv`.** Cierra la terminal, abre una nueva y vuelve a intentarlo. Si sigue sin encontrarlo, repite el paso 2.
- **En Windows, `uv sync` falla al instalar Python** (por ejemplo, con el mensaje «Missing expected target directory for Python minor version link»). Es un fallo conocido de uv. Vuelve a ejecutar `uv sync`. Si sigue fallando y ya tienes instalado Python 3.12 o 3.13, usa `uv sync --python 3.13 --no-python-downloads` (o `3.12`) y añade esas dos mismas opciones justo después de `uv run` en cada orden, por ejemplo `uv run --python 3.13 --no-python-downloads basis abrir`.
- **basis dice que no encuentra ninguna clave de API.** Ponla desde la página (botón **APIs**) o en el archivo `.env`, como se explica más arriba.
- **El navegador no se abre solo.** Copia en el navegador la dirección que aparece en la terminal.
- **Un artículo muestra incidencias.** La revisión las detalla: por ejemplo, un archivo que no se pudo leer o un cálculo que no se pudo ejecutar. El resto de la revisión sigue siendo válido.
- **El proveedor rechaza la clave o avisa de que no queda saldo.** Comprueba la clave y el saldo en la página del proveedor.

## Límites conocidos y un fallo documentado

**La recomendación puede variar entre ejecuciones.** Cuando un artículo está en el límite entre revisión menor y mayor, dos ejecuciones pueden no coincidir. En tres revisiones completas de las cinco carpetas, la recomendación más frecuente de cada artículo apareció en 12 de las 15 revisiones. Por eso existe `--repetir`: para que una revisión concreta pueda reproducirse exactamente.

**La defensa no ve la carpeta entera.** Para contener el coste, el modelo que defiende a los autores recibe la afirmación, la sospecha, sus citas y un fragmento del texto que las rodea, pero no la carpeta completa. A veces deja una sospecha en duda porque la respuesta estaba en un suplemento que no vio. El error va en la dirección segura: la sospecha queda como pregunta, no como acusación.

**Un fallo que encontramos.** En una de nuestras revisiones, basis confirmó como problema mayor en Parsons et al. (2008) que la tabla 3 contradecía el texto. No era cierto: al extraer el texto del PDF, una fila de la tabla se había aplanado y sus columnas se leían desplazadas. El modelo de la defensa lo detectó y lo explicó, pero su veredicto global fue mantener la sospecha, porque otra parte sí era válida, y esa parte arrastró a la otra. Desde entonces la defensa puede mantener una sospecha solo en parte: basis reescribe el hallazgo con lo que se sostiene y rebaja su gravedad si lo que queda es un detalle. En la revisión siguiente, diez de las treinta y cinco defensas se acotaron de esta forma.

## Créditos y licencia

basis usa, entre otras, estas bibliotecas de código abierto: pypdfium2 (lectura de PDF); pandas, NumPy, SciPy, statsmodels y scikit-learn (cálculos); python-calamine y openpyxl (Excel); rdata y pyreadstat (R, SPSS y Stata); rapidfuzz (búsqueda de citas); Pillow (imágenes); pydantic, Typer y Rich; httpx2; y los SDK oficiales de Anthropic, OpenAI y Google. Todas tienen licencias permisivas (MIT, MIT-CMU, BSD o Apache 2.0) que permiten el uso comercial. Las fuentes Funnel Sans y STIX Two Text de la página del navegador se distribuyen con la licencia SIL Open Font License 1.1.

Los artículos de la colección del concurso no están en este repositorio y no deben redistribuirse.

basis se publica con la licencia MIT.
