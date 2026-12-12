# Carpeta de documentos

Los documentos no se guardan en este repositorio: viven en Google Drive y el
proyecto se conecta a esa carpeta para traerlos. Aquí queda la copia que lee.

Para traerlos, desde la carpeta del proyecto:

    python -m rag.drive

`python indexar.py` también lo hace, antes de cargar la base vectorial. Cuando
cambie un documento en Drive, basta con correr de nuevo `python indexar.py`.

## Usar su propia carpeta de Drive

1. Cree una carpeta en su Drive y suba sus archivos Word o PDF.
2. Pulse **Compartir** y, en "Acceso general", elija **Cualquier persona con el
   enlace**.
3. Copie el enlace y péguelo en `config.py`, en la línea `CARPETA_DRIVE`.
4. Corra `python indexar.py`.

Los archivos que estén aquí y no estén en la carpeta de Drive se mueven a
`documentos_anteriores/`; no se borran.

## Si no hay conexión

El proyecto usa los archivos que ya estén en esta carpeta. También se pueden
copiar a mano.
