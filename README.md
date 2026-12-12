# Asistente SuperFresco: documentos, base vectorial y RAG en Telegram

SuperFresco atiende a sus clientes con información que vive en documentos: la
política de cambios, los términos del Club de puntos, las tarifas de domicilio,
los horarios de las 40 tiendas. Son archivos Word y PDF, es decir, datos no
estructurados: no tienen filas ni columnas que se puedan consultar con SQL.

Este repositorio convierte esos documentos en una base de datos vectorial y la
pone a responder preguntas de clientes por Telegram. El asistente se llama
Fresi. Todo corre en su computador: el modelo de lenguaje lo ejecuta Ollama y la
base vectorial es ChromaDB, sin servicios pagos ni llaves de nube.

La técnica se llama RAG (Retrieval-Augmented Generation, generación aumentada
por recuperación). El modelo de lenguaje no responde de memoria: primero se
buscan en la base vectorial los fragmentos de documento que se parecen a la
pregunta, y el modelo redacta la respuesta leyendo solo esos fragmentos.

## El recorrido completo

```
 SE HACE UNA VEZ (indexar.py)
 Google Drive ──► 0. conectar ──► 1. extraer ──► 2. fragmentar ──► 3. vectorizar ──► 4. guardar
 Word y PDF       copia en        texto plano    trozos de         cada trozo se     ChromaDB
                  documentos/                    ~600 caracteres   vuelve un vector  (base_vectorial/)

 SE HACE EN CADA PREGUNTA (preguntar.py o bot_telegram.py)
 pregunta ──► se vectoriza ──► 4. buscar los 4 ──► 5. el modelo redacta ──► respuesta
 del cliente                   fragmentos más      con esos fragmentos      + fuente
                               parecidos
```

Cada número corresponde a un archivo de la carpeta `rag/`, y cada archivo se
puede correr solo para ver qué produce ese paso.

## Estructura del repositorio

```
asistente_superfresco/
├── documentos/            copia de los Word y PDF que están en Drive
├── rag/
│   ├── drive.py           paso 0: conectarse a Google Drive
│   ├── extraer.py         paso 1: Word y PDF a texto
│   ├── fragmentar.py      paso 2: texto a fragmentos
│   ├── vectorizar.py      paso 3: fragmentos a vectores (embeddings)
│   ├── base_vectorial.py  paso 4: guardar y buscar en ChromaDB
│   └── responder.py       paso 5: RAG = buscar + redactar con el modelo
├── config.py              enlace de Drive, modelos y parámetros
├── indexar.py             corre los pasos 0 a 4 de una vez
├── preguntar.py           conversación con Fresi en la consola
├── ver_vector.py          ver una palabra o una frase convertida en vector
├── ver_base.py            ver las filas guardadas en la base vectorial
├── comparar_modelos.py    la misma pregunta contestada por varios modelos
├── comparar_busquedas.py  búsqueda por palabra contra búsqueda por significado
├── bot_telegram.py        Fresi en Telegram
├── requirements.txt       librerías de Python
└── .env.example           plantilla para el token de Telegram
```

## Requisitos

1. [Git](https://git-scm.com/downloads/win), que en Windows trae la terminal Git Bash.
2. [Visual Studio Code](https://code.visualstudio.com/download), para ver y editar los archivos.
3. [Python 3.12](https://www.python.org/downloads/release/python-31210/). En el
   instalador, marque la casilla "Add python.exe to PATH".
4. [Ollama](https://ollama.com/download). Después de instalarlo, descargue los
   dos modelos (unos 4 GB en total, una sola vez):

   ```
   ollama pull embeddinggemma
   ollama pull gemma3:4b
   ```

   `embeddinggemma` convierte texto en vectores y `gemma3:4b` es el modelo de
   lenguaje que redacta las respuestas. Según la memoria RAM de su computador
   puede usar otro (ver "Elegir el modelo según la memoria").

5. Una cuenta de GitHub y una de Telegram.

## Obtener su copia del proyecto

1. Con la sesión de GitHub iniciada, pulse **Fork** arriba a la derecha de esta
   página. Desmarque la casilla "Copy the main branch only", para llevarse
   también la rama con base de datos, y pulse **Create fork**.
2. En Git Bash, clone su copia (cambie `SU-USUARIO` por su usuario de GitHub):

   ```
   mkdir -p /c/curso
   cd /c/curso
   git clone https://github.com/SU-USUARIO/asistente-superfresco.git
   cd asistente-superfresco
   code .
   ```

## Instalación

Todos los comandos se escriben en Git Bash, dentro de la carpeta del proyecto.
Se trabaja en un entorno virtual, igual que en el proyecto ETL del Módulo 3:

```
python -m venv .venv             # 1. crear el entorno (carpeta .venv)
source .venv/Scripts/activate    # 2. activarlo (aparece (.venv) en la terminal)
pip install -r requirements.txt  # 3. instalar las librerías
cp .env.example .env             # 4. crear el archivo de configuración
```

En Mac o Linux el paso 2 es `source .venv/bin/activate`.

Los documentos no vienen en el repositorio: el proyecto se conecta a una carpeta
de Google Drive y los trae (paso 0).

## Paso a paso

Todos los comandos se corren desde la carpeta `asistente_superfresco`, con el
entorno virtual activo.

### Paso 0. Conectar con Google Drive

```
python -m rag.drive
```

```
0. Drive:      conectando... (puede tardar medio minuto)
0. Drive:      7 documentos copiados en documentos/
```

`drive.py` entra a la carpeta de Drive indicada en `config.py` (`CARPETA_DRIVE`)
y deja una copia de sus Word y PDF en `documentos/`. No pide usuario ni
contraseña porque la carpeta está compartida como "Cualquier persona con el
enlace". Si no hay conexión, usa los archivos que ya estén en `documentos/`.

### Paso 1. Extraer el texto

```
python -m rag.extraer
```

Lee cada documento de `documentos/` y lo convierte en bloques de texto con su
procedencia. Un PDF entrega un bloque por página, porque el PDF solo guarda
texto dibujado y no sabe qué es un título. Un Word entrega un bloque por
sección, porque sus títulos tienen estilo (Título 1, Título 2) y el programa
los reconoce. Las tablas de Word se convierten en líneas del tipo
`Ciudad: Pasto | Costo del domicilio: $5.000`.

```
  AVISO: Volante_Promociones_escaneado.pdf no tiene texto (¿es un escaneo?). Necesitaría OCR.

37 bloques extraídos

- Club_SuperFresco_Terminos.pdf          página 1                                  2094 caracteres
- Domicilios_SuperFresco.docx            Pedido mínimo y costo del domicilio       1211 caracteres
- Preguntas_Frecuentes.docx              ¿Puedo entrar con mi mascota?              163 caracteres
...
```

El aviso es intencional. El volante de promociones es una foto escaneada
guardada como PDF: no tiene texto, solo píxeles. Para leerlo haría falta OCR
(reconocimiento óptico de caracteres), que este proyecto no incluye. La
consecuencia se ve más adelante: las promociones de diciembre solo están en ese
volante, así que Fresi no sabe responder "¿Qué promociones hay en diciembre?".

### Paso 2. Fragmentar

```
python -m rag.fragmentar
```

Un bloque puede ser largo y hablar de varias cosas. Se parte en fragmentos de
hasta 600 caracteres, sin cortar líneas a la mitad. Cada fragmento repite la
última línea del anterior (solapamiento), para que una idea partida en dos no
se pierda, y lleva un encabezado con su origen, por ejemplo
`[Club SuperFresco Terminos - página 1]`.

```
72 fragmentos · entre 110 y 653 caracteres
```

### Paso 3. Vectorizar

```
python -m rag.vectorizar
```

Un embedding es una lista de números que representa el significado de un
texto. Frases que dicen lo mismo con otras palabras quedan con vectores
parecidos. La prueba compara tres frases con la similitud del coseno (1 es
idéntico, 0 es sin relación):

```
Cada frase se convierte en un vector de 768 números.

Frase 1 vs frase 2 (mismo tema, otras palabras): 0.640
Frase 1 vs frase 3 (otro tema):                  0.319
```

Para probar con sus propias palabras:

```
python ver_vector.py
```

```
Texto: casa
  Tokens:      3  (pedazos del texto, más una marca de inicio y otra de fin)
  Dimensiones: 768
  Vector:      [-0.219, -0.009, -0.011, 0.011, -0.004, 0.032, ... ]

Texto: hogar
  ...
  Parecido con "casa": 0.91

Texto: caza
  ...
  Parecido con "casa": 0.68
```

El modelo no convierte letras en números. Primero parte el texto en tokens
(pedazos de palabra) y con todos ellos calcula un solo vector de 768
dimensiones que representa el significado. Por eso "casa" se parece más a
"hogar", que no comparte casi letras, que a "caza". Un texto largo o uno de una
sola palabra producen un vector del mismo tamaño.

### Paso 4. Indexar y buscar

```
python indexar.py
```

Trae los documentos de Drive, corre los pasos 1 a 3 sobre todos y guarda
fragmentos y vectores en ChromaDB, en la carpeta `base_vectorial/`. Se vuelve a
correr cada vez que cambian los documentos: borra la colección y la crea de
nuevo.

```
0. Drive:      conectando... (puede tardar medio minuto)
0. Drive:      7 documentos copiados en documentos/
1. Extraer:    37 bloques de texto
2. Fragmentar: 72 fragmentos
3. Vectorizar: 72 vectores de 768 números cada uno
4. Guardar:    72 fragmentos en la base vectorial
Listo en 22.9 segundos.
```

Para ver lo que quedó guardado, todas las filas con el comienzo de su texto y de
su vector:

```
python ver_base.py
```

```
id         documento         texto                              vector
-----------------------------------------------------------------------------------------------
frag-0000  Club_SuperFresco  Club SuperFresco Términos y co...  [-0.0438, -0.0491, -0.0517, ...]
frag-0001  Club_SuperFresco  La inscripción es gratuita e i...  [-0.0342, -0.0173, -0.0294, ...]
frag-0002  Club_SuperFresco  Si el socio olvidó dar su cédu...  [-0.0232, -0.0240, -0.0060, ...]
```

Y una fila completa, con su id, texto, metadatos y vector:

```
python ver_base.py frag-0016
```

Con la base creada, se puede buscar sin modelo de lenguaje:

```
python -m rag.base_vectorial "¿Cuánto cuesta el domicilio en Pasto?"
```

```
1. distancia 0.394 · Domicilios_SuperFresco.docx · Pedido mínimo y costo del domicilio
2. distancia 0.417 · Domicilios_SuperFresco.docx · Pedido mínimo y costo del domicilio
3. distancia 0.443 · Domicilios_SuperFresco.docx · Pedido mínimo y costo del domicilio
4. distancia 0.628 · Preguntas_Frecuentes.docx · ¿Cobran las bolsas?
```

La distancia es 1 menos la similitud: entre más pequeña, más se parece el
fragmento a la pregunta. Observe que la búsqueda es por significado y no por
palabras exactas: los tres primeros fragmentos hablan de tarifas de domicilio,
aunque no todos mencionan a Pasto.

La diferencia con una búsqueda por palabras se ve mejor así:

```
python comparar_busquedas.py
```

```
Pregunta del cliente: Quiero regresar un yogur que huele feo

1. Por palabra exacta (como LIKE '%regresar%' en SQL):
   0 de 72 fragmentos contienen la palabra 'regresar'

2. Por significado (base vectorial), los tres fragmentos más cercanos:
   distancia 0.557  Politica_Cambios_Devoluciones.pdf (página 1)
   distancia 0.573  Politica_Cambios_Devoluciones.pdf (página 1)
   distancia 0.575  Domicilios_SuperFresco.docx (Si algo sale mal)
```

### Paso 5. Responder con RAG

```
python -m rag.responder "¿Hasta cuándo puedo devolver una leche dañada?"
```

`responder.py` busca los cuatro fragmentos más cercanos, los pone en el mensaje
como CONTEXTO y le pide al modelo que responda solo con esa información. Si el
fragmento más cercano está demasiado lejos (`DISTANCIA_MAXIMA`), no se le
pregunta al modelo y Fresi remite a servicio al cliente. Sin ese filtro, ante
"¿Venden licor?" los modelos pequeños inventan un "sí".

```
Fresi: Para productos lácteos dañados, se deben devolver dentro de las 48 horas
siguientes a la compra, siempre que presenten un problema de calidad como mal
olor, empaque inflado o fecha de vencimiento cumplida. ...

Fuentes consultadas:
  - Politica_Cambios_Devoluciones.pdf (página 1)
```

### Paso 6. Conversar en la consola

```
python preguntar.py
```

Un ciclo de preguntas y respuestas. Se escribe `salir` para terminar. Sirve para
probar el asistente antes de conectarlo a Telegram.

### Paso 7. Fresi en Telegram

1. En Telegram, busque `@BotFather` (tiene la marca de verificación azul).
2. Envíele `/newbot`. Le pedirá un nombre visible (por ejemplo, `Fresi
   SuperFresco`) y un nombre de usuario que termine en `bot` (por ejemplo,
   `fresi_superfresco_ana_bot`).
3. BotFather responde con un token, una cadena del tipo `123456789:AAF...`.
4. Abra el archivo `.env` y pegue el token en la línea `TELEGRAM_TOKEN=`.
   Guarde el archivo.
5. Corra el bot:

   ```
   python bot_telegram.py
   ```

6. Abra el enlace que le dio BotFather (`t.me/su_bot`) y envíe `/start`.

El bot muestra botones con preguntas de ejemplo, indica "escribiendo..."
mientras el modelo redacta y cita el documento de donde salió la respuesta.
Funciona por sondeo (polling): el programa le pregunta a Telegram cada pocos
segundos si hay mensajes nuevos. Por eso no se necesita un servidor público,
pero el bot solo responde mientras `bot_telegram.py` esté corriendo en su
equipo.

## Parámetros para experimentar

Todos están en `config.py`:

| Parámetro | Valor | Qué cambia |
|---|---|---|
| `CARPETA_DRIVE` | enlace del curso | La carpeta de Google Drive de donde salen los documentos. |
| `TAMANO_FRAGMENTO` | 600 | Fragmentos más grandes dan más contexto, pero mezclan temas. Después de cambiarlo, corra de nuevo `indexar.py`. |
| `FRAGMENTOS_A_RECUPERAR` | 4 | Cuántos fragmentos lee el modelo antes de responder. |
| `DISTANCIA_MAXIMA` | 0.62 | Si Fresi dice "no encuentro" ante preguntas válidas, súbalo; si inventa respuestas, bájelo. |
| `MODELO_LLM` | gemma3:4b | El modelo que redacta. Ver la sección siguiente. |

## Elegir el modelo según la memoria

| Memoria RAM del equipo | Modelo | Descarga |
|---|---|---|
| 8 GB o menos | `llama3.2:3b` | 2 GB |
| De 9 a 15 GB | `gemma3:4b` (el de la clase) | 3,4 GB |
| 16 o 24 GB | `gemma4:12b` | 8 GB |
| 32 GB o más | `gemma4:26b` | 18 GB |

Se descarga con `ollama pull` y se activa con una línea en el archivo `.env`:

```
ollama pull gemma4:12b
```

```
MODELO_LLM=gemma4:12b
```

Un modelo más grande entiende mejor, pero ocupa más memoria y tarda más,
sobre todo en un equipo sin tarjeta gráfica. Para comparar los que tenga
descargados:

```
python comparar_modelos.py
```

Hace la misma pregunta a cada uno: "Vivo en Pasto y voy a pedir un domicilio de
$130.000. ¿Cuánto pago de envío?". La respuesta correcta es que nada, porque en
Pasto el domicilio es gratis desde $120.000. En las pruebas, `gemma3:4b`
respondió que $5.000 y `gemma4:12b` respondió bien.

## Rama `con-base-de-datos`: documentos y precios

Esta rama principal (`main`) responde solo con documentos. En la rama
`con-base-de-datos`, Fresi además consulta los precios de 40 productos en una
base PostgreSQL. Para verla:

```
git switch con-base-de-datos     # cambiar a la rama
git switch main                  # volver
```

Las instrucciones para correrla están en el README de esa rama.

## Usar sus propios documentos

1. Suba sus archivos Word o PDF a una carpeta de su Google Drive.
2. Compártala como "Cualquier persona con el enlace".
3. Pegue el enlace en `config.py`, en la línea `CARPETA_DRIVE`.
4. Corra `python indexar.py`.

Comparta solo documentos que puedan ser públicos: quien tenga el enlace puede
leerlos. Dos recomendaciones:

- En Word, use los estilos de título (Título 1, Título 2) en lugar de poner el
  texto en negrita: así el programa sabe dónde empieza cada sección.
- Si sus PDF tienen un pie de página que se repite en todas las hojas, ponga
  ese texto en `PIE_DE_PAGINA` (en `config.py`) para que no se mezcle con el
  contenido.

## Límites que conviene conocer

- Un PDF escaneado no tiene texto. Necesita OCR antes de entrar a este flujo.
- Las tablas de un PDF salen una celda por línea y pierden la relación entre
  columnas. Las de Word se conservan mejor.
- Un modelo de 3 o 4 mil millones de parámetros se equivoca a veces, sobre todo
  con cálculos ("¿cuántas compras necesito para...?"). Por eso Fresi cita la
  fuente: la respuesta siempre se puede verificar contra el documento.
- En un computador sin tarjeta gráfica, cada respuesta puede tardar entre 10 y
  30 segundos. La primera pregunta tarda más porque Ollama carga el modelo en
  memoria.

## De Telegram a WhatsApp

`responder.py` no sabe nada de Telegram: recibe una pregunta y devuelve la
respuesta con sus fuentes. Para llevar a Fresi a WhatsApp, la carpeta `rag/` no
cambia. Cambia solo el canal, es decir, se escribe un `bot_whatsapp.py` en lugar
de `bot_telegram.py`. Lo que cambia en ese archivo:

- WhatsApp no tiene un BotFather. Se usa la plataforma de WhatsApp Business de
  Meta (Cloud API): cuenta de desarrollador de Meta, una aplicación de negocio y
  un número de teléfono dedicado.
- WhatsApp no trabaja por sondeo. Meta envía cada mensaje a una URL pública del
  programa (un webhook), así que el bot debe correr en un servidor accesible
  desde internet y no solo en el portátil.
- Meta exige verificar el negocio y cobra ciertos tipos de conversación. Revise
  las condiciones vigentes antes de ponerlo en producción.

## Seguridad

- El archivo `.env` no se sube a GitHub: ya está en `.gitignore`. Quien tenga el
  token controla el bot. Si se filtra, en BotFather use `/revoke` para
  invalidarlo y generar uno nuevo.
- Cualquier persona que encuentre el bot en Telegram puede escribirle. Indexe
  solo documentos públicos, pensados para clientes; nunca datos personales,
  contratos ni información interna.
