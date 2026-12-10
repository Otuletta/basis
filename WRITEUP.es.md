# basis

*Versión en español del writeup que presentamos en Kaggle.*

**Código:** https://github.com/Otuletta/basis (MIT) · **Vídeo:** https://youtu.be/b943oNOoVTk

basis revisa un artículo científico junto con su carpeta: el PDF, sus datos, sus suplementos y cualquier corrección publicada. Escribe un dossier por artículo y un resumen de la colección, y ata cada afirmación que comprueba a una cita literal con su archivo y su página. Un artículo cuesta entre 0,38 y 0,84 USD y tarda uno o dos minutos, según el artículo y el ordenador.

**Cómo funciona:** leer la carpeta y los datos públicos que citan el artículo o su carpeta → hacer el mapa del artículo y sus afirmaciones → contrastar cada afirmación con el artículo, sus suplementos y sus datos → recalcular cifras con los datos → defender a los autores → escribir el dossier → comparar los artículos.

## La regla de fondo

Con un modelo de lenguaje, el error peligroso no es pasar por alto un fallo, sino inventarlo: acusar a los autores de un problema que su artículo no tiene, o citar un pasaje que no existe. Por eso basis sigue una regla: **«esto no se puede evaluar» siempre es mejor que una acusación equivocada.** La hace cumplir el código, no el modelo:

1. **Las citas se comprueban en los archivos.** Cada cita se localiza en su archivo y se guarda con las palabras exactas del archivo. Si no se puede localizar con sus números y sus negaciones intactos, se descarta (15 en nuestra ejecución final). Un veredicto «Contradicha» sin una cita comprobada pasa a «No evaluable».
2. **Las cifras se comprueban con cifras.** Un modelo escribe código que basis ejecuta en un entorno aislado para recalcular las cifras del artículo con sus datos. La coherencia estadística (valores P frente a intervalos, porcentajes frente a recuentos) se comprueba sin ningún modelo.
3. **Los autores tienen defensa.** Antes de que una sospecha llegue al dossier, otra llamada recibe la orden de buscar la explicación inocente: Claude Sonnet para los problemas menores dentro de una afirmación y Claude Opus para todo lo demás (afirmaciones contradichas, problemas mayores y desajustes con los datos o la estadística). Las sospechas que no resisten se retiran, con el motivo a la vista. Las que siguen en duda se convierten en preguntas para los autores, no en acusaciones.
4. **La confianza sale de la evidencia,** por ejemplo de un recálculo que coincide, y nunca de preguntarle al modelo cuán seguro está.

## Resultados en las cinco carpetas del concurso

Nuestra ejecución final con Anthropic, partiendo de cero y sin editar, está en el repositorio como `ejemplo/`.

| Artículo | Afirmaciones: Verificada / Contradicha / No evaluable | Recálculos antes de la defensa: coinciden / no coinciden | Recomendación | Tiempo | Coste (USD) |
|---|---|---|---|---|---|
| Meigs 2008 | 5 / 0 / 1 | 4 / 1 | Revisión menor | 41 s | 0,52 |
| Cohen 2018 | 7 / 0 / 0 | 6 / 0 | Revisión menor | 33 s | 0,40 |
| Strittmatter 1993 | 4 / 0 / 2 | 3 / 1 | Revisión menor | 54 s | 0,38 |
| Parsons 2008 | 5 / 0 / 1 | 3 / 3 | Revisión menor | 45 s | 0,51 |
| Mathys 2019 | 5 / 0 / 2 | 4 / 2 | Revisión menor | 54 s | 0,84 |
| **Las cinco** | **26 / 0 / 6** | **20 / 7** | | **1 min 31 s** | **2,66** |

El tiempo de cada artículo va desde su primera llamada al modelo hasta la última. Antes, leer las cinco carpetas y descargar lo que citan llevó unos 34 s en nuestro Mac, 30 s de ellos dentro del total. El total, 1 min 31 s, va desde el inicio de la revisión hasta el final del resumen de la colección, con los cinco artículos en paralelo. El coste total incluye 0,02 USD del resumen de la colección.

Ninguna afirmación salió contradicha: son artículos publicados, y dos de las carpetas incluyen sus propias correcciones. En un artículo sintético con errores sembrados (ver abajo), basis encontró los seis. De los siete recálculos que no coincidían aquí, la defensa explicó tres (una razón de probabilidades ajustada frente a una sin ajustar, un 94,4 % frente a un 95 % publicado, un recuento por grupo y no en total) y convirtió cuatro en preguntas. Por ejemplo, Strittmatter et al. dan Z = 2,44 para la diferencia de APOE-ε4, mientras que sus propias frecuencias dan Z = 5,32. El Z recalculado es mayor, así que la diferencia solo refuerza su conclusión, y basis pregunta en lugar de acusar.

## Frente a cada criterio

| Criterio | Evidencia |
|---|---|
| Calidad de la revisión | 32 afirmaciones, 27 recálculos con los datos aportados, 10 comprobaciones estadísticas y 83 preguntas para los autores, todo en `ejemplo/`. |
| Trazabilidad | Las 223 citas de los dossiers son literales, con archivo y página (o fila de tabla). `basis auditar` las vuelve a comprobar, junto con un SHA-256 de cada uno de los 81 archivos, sin llamar a ningún modelo. En el navegador, cada frase subrayada abre su cita. |
| Juicio | 30 llamadas de defensa, 14 de ellas con Opus. Las sospechas retiradas siguen listadas con su motivo. Reglas fijas, como no «rechazar» nunca sin un problema mayor confirmado en una afirmación central. |
| Velocidad | 1 min 31 s las cinco carpetas; entre 33 y 54 s de modelo por artículo. Los artículos van en paralelo y cada etapa empieza en cuanto tiene lo que necesita. |
| Coste | Entre 0,38 y 0,84 USD por artículo. Un modelo intermedio hace casi todo el trabajo; Opus solo se usa para defender a los autores, y no en los problemas menores. |
| Reproducibilidad | Una instalación y una orden, con Anthropic, OpenAI, Gemini o un modelo local de Ollama. `--repetir` reconstruye nuestra ejecución exacta sin clave y sin coste. Probado en macOS y Windows. |

## Cómo lo pusimos a prueba

Son pruebas nuestras. Su material no está en el repositorio, que solo contiene el programa y `ejemplo/`.

- **Errores sembrados.** En un artículo sintético con 6 errores sembrados y 4 trampas (cosas que parecen erróneas pero que la carpeta explica en otra parte), basis encontró los 6 errores y no señaló ninguna de las trampas.
- **Un artículo que no se usó durante el desarrollo**, un estudio reciente de acceso abierto de PLOS ONE: basis detectó un tamaño de muestra que el texto da como 21 y la tabla como 11.
- **Tres ejecuciones completas** de las cinco carpetas: la recomendación más frecuente de cada artículo salió en 12 de las 15 revisiones.
- **Tres proveedores**, mismas carpetas, con una versión un poco anterior: Anthropic 2,28 USD, OpenAI 2,01 USD y Google 2,36 USD, cada uno en menos de 2 min 10 s y sin errores. Un qwen3:14b local encontró 5 de los 6 errores sembrados sin ninguna acusación falsa.
- **Un modelo más barato.** En 36 decisiones reales de la defensa, Claude Haiku 5.5 coincidió con Claude Sonnet 5.5 solo en 23 a 25 de ellas según la repetición (Sonnet coincidió consigo mismo en 30 de 36), respondió «incierto» más a menudo y fue más lento, para ahorrar unos 0,05 USD por artículo. Un modo todo Haiku dio revisión mayor a todos los artículos del concurso. Nos quedamos con Sonnet.

## Fallos que encontramos

**Una acusación falsa.** Una versión anterior dio como problema mayor confirmado que la tabla 3 de Parsons et al. contradecía el texto. No era así: al extraer el PDF, las columnas de una fila se habían desplazado. El defensor lo vio, pero mantuvo la sospecha entera porque una parte era válida. Ahora la defensa puede mantener una sospecha solo en parte, y basis reduce el hallazgo a lo que se sostiene. En la siguiente ejecución completa, 10 de 35 defensas se acotaron así.

**Una repetición que solo funcionaba en macOS.** En Windows, nuestra repetición solo coincidió en 24 de 79 respuestas grabadas. pandas terminaba las filas de las tablas con `\r\n` en vez de `\n`, y Windows ordenaba los nombres de archivo sin distinguir mayúsculas, así que las instrucciones cambiaban. Las dos cosas están corregidas: Windows da ahora 79 de 79 respuestas y 223 de 223 citas.

**Límites.** El defensor ve fragmentos, no la carpeta entera, así que una respuesta escondida en un suplemento puede dejar una pregunta abierta. El aislamiento es más fuerte en macOS, donde el propio sistema operativo bloquea la escritura, la red y los procesos nuevos; en Windows actúan un vigilante dentro de Python y un límite de 90 s por cálculo.

## Cómo ejecutarlo

```
git clone https://github.com/Otuletta/basis && cd basis
uv sync
uv run basis revisar ruta/a/AI_Robotix_Hackathon_Papers
uv run basis revisar ruta/a/AI_Robotix_Hackathon_Papers --repetir ejemplo -o revisiones/ejemplo
uv run basis auditar ruta/a/AI_Robotix_Hackathon_Papers -o revisiones/ejemplo
```

Con [uv](https://docs.astral.sh/uv/) instalado, estas líneas descargan basis, lo instalan, revisan la carpeta con tu clave, reconstruyen nuestra ejecución sin clave y comprueban cada cita. La clave va en el entorno o en un archivo `.env` (copia `.env.example`) como `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` o `GEMINI_API_KEY`; Gemini necesita una clave con facturación activada. Con las carpetas del concurso, la primera ejecución descarga unos 140 MB de archivos que citan los artículos. `uv run basis abrir` ejecuta y muestra las revisiones en el navegador, y el README lo explica todo paso a paso para personas sin experiencia en programación.

## Modelos y proveedores

La ejecución final usó la API de Anthropic (SDK `anthropic` 2.17.0) e hizo 79 llamadas.

| Modelo | Para qué |
|---|---|
| `claude-sonnet-5-5` (esfuerzo bajo) | Mapa del artículo, comprobación de afirmaciones, plan de datos, defensas menores, síntesis, colección |
| `claude-opus-5-5` (esfuerzo medio) | Defensa de afirmaciones contradichas, problemas mayores y desajustes con los datos o la estadística |
| `claude-haiku-5-5` (esfuerzo bajo) | Reparar un script de recálculo fallido, volver a localizar una cita |

basis también funciona con OpenAI (`openai` 3.65.0: gpt-6-luna, gpt-6.2-sol, gpt-6.2-astra), Google (`google-genai` 3.7.0: gemini-3.5-flash-lite, gemini-4-hydrogen, gemini-4-carbon) y cualquier modelo local de Ollama.

## Reglas y créditos

basis usa solo la carpeta del artículo y el material público que citan el artículo o el README de su carpeta (como GitHub, Zenodo, Figshare, OSF, Dataverse, GEO o Europe PMC). Nunca busca en la web sobre un artículo ni busca revisiones, replicaciones o retractaciones. Los artículos del concurso no están en el repositorio.

Bibliotecas: pypdfium2, pandas, NumPy, SciPy, statsmodels, scikit-learn, python-calamine, openpyxl, rdata, pyreadstat, rapidfuzz, Pillow, pydantic, Typer, Rich, httpx2 y los SDK de Anthropic, OpenAI y Google (MIT, MIT-CMU, BSD o Apache 2.0). Tipografías: Funnel Sans y STIX Two Text (SIL OFL). Datos: las carpetas del concurso y los archivos públicos que citan esos artículos, descargados al ejecutar. Modelo local de prueba: qwen3:14b (Qwen, vía Ollama). No se reutilizó nada más.
