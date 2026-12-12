"""Paso 0. Conectarse opcionalmente a Google Drive y validar documentos descargados.

Si CARPETA_DRIVE está vacío en .env/config.py, se usan directamente los
documentos locales de documentos/ (ideal para el corpus universitario local).

Prueba:  python -m rag.drive
"""
import shutil
import tempfile
from pathlib import Path

import gdown

from config import CARPETA_DOCUMENTOS, CARPETA_DRIVE, MAX_ARCHIVO_INDEX_MB
from rag.seguridad import obtener_logger, validar_archivo

logger = obtener_logger("drive")

TIPOS = (".pdf", ".docx", ".png", ".jpg", ".jpeg")
CARPETA_ANTERIORES = "documentos_anteriores"


def descargar(carpeta_temporal: str) -> list[Path]:
    """Baja la carpeta de Drive y devuelve los archivos admitidos."""
    gdown.download_folder(url=CARPETA_DRIVE, output=carpeta_temporal, quiet=True)
    return sorted(r for r in Path(carpeta_temporal).rglob("*") if r.suffix.lower() in TIPOS)


def apartar_sobrantes(destino: Path, nombres_en_drive: set[str]) -> None:
    """Mueve a documentos_anteriores/ lo que ya no está en Drive."""
    for archivo in destino.iterdir():
        if archivo.suffix.lower() in TIPOS and archivo.name not in nombres_en_drive:
            Path(CARPETA_ANTERIORES).mkdir(exist_ok=True)
            shutil.move(str(archivo), str(Path(CARPETA_ANTERIORES) / archivo.name))
            print(f"  {archivo.name} no está en Drive: se movió a {CARPETA_ANTERIORES}/")


def sincronizar() -> None:
    """Sincroniza documentos/ desde Drive si CARPETA_DRIVE está configurado."""
    destino = Path(CARPETA_DOCUMENTOS)
    destino.mkdir(exist_ok=True)
    if not CARPETA_DRIVE:
        print("0. Drive:      modo local activo, se usan los archivos de documentos/")
        return

    print("0. Drive:      conectando... (puede tardar medio minuto)", flush=True)
    with tempfile.TemporaryDirectory() as temporal:
        try:
            archivos = descargar(temporal)
        except Exception as error:
            logger.warning("No se pudo sincronizar Drive: %s", str(error)[:160])
            print("0. Drive:      no se pudo conectar, se usan los archivos locales de documentos/")
            return
        if not archivos:
            print("0. Drive:      la carpeta no tiene archivos compatibles, se usan los de documentos/")
            return

        validos = []
        for archivo in archivos:
            try:
                validar_archivo(archivo, archivo.name, max_mb=MAX_ARCHIVO_INDEX_MB)
                validos.append(archivo)
            except ValueError as err:
                logger.warning("Archivo de Drive rechazado (%s): %s", archivo.name, err)

        apartar_sobrantes(destino, {a.name for a in validos})
        for archivo in validos:
            shutil.copy(archivo, destino / archivo.name)
    print(f"0. Drive:      {len(validos)} documentos validados y copiados en documentos/")


if __name__ == "__main__":
    sincronizar()
    for archivo in sorted(Path(CARPETA_DOCUMENTOS).iterdir()):
        if archivo.suffix.lower() in TIPOS:
            print(f"   - {archivo.name}")
