# Carpeta de documentos (`documentos/`)

Aquí se almacenan los documentos institucionales universitarios que indexa `indexar.py` en la base vectorial (`base_vectorial/`).

## Tipos de archivos soportados

- **Documentos Word (`.docx`):** reglamentos, guías de homologación y manuales con títulos estructurados (`Título 1`, `Título 2`) y tablas.
- **Documentos PDF digitales (`.pdf`):** estatutos, resoluciones y guías financieras con texto seleccionable.
- **Documentos escaneados e imágenes (`.pdf` escaneado, `.png`, `.jpg`):** *(en implementación en la Fase 2)* actas, resoluciones firmadas y afiches de convocatorias procesados mediante OCR / visión multimodal antes de fragmentar y vectorizar.

## Sincronización o carga local

- **Desde Google Drive:** configure `CARPETA_DRIVE` en `.env` o `config.py` con una carpeta compartida como *"Cualquier persona con el enlace"* y ejecute:
  ```bash
  python -m rag.drive
  ```
- **En local (sin Drive):** deje `CARPETA_DRIVE=""` en `.env` o coloque los archivos directamente en esta carpeta y ejecute `python indexar.py`.

Los archivos que se retiren de Drive se mueven automáticamente a `documentos_anteriores/` para evitar pérdida accidental.

## Privacidad y seguridad documental

> **Importante:** Indexe únicamente documentos institucionales públicos o datos sintéticos de demostración para el curso. **Nunca** suba ni indexe listados reales con cédulas, datos personales de estudiantes, contraseñas o documentos confidenciales.
