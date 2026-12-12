"""Paso 0. Conectarse a Google Drive y traer los documentos.

El proyecto lee una carpeta de Drive y deja una copia en documentos/. Cuando
alguien cambia un documento en Drive, basta con correr de nuevo indexar.py.

La carpeta debe estar compartida como "Cualquier persona con el enlace": por eso
no hay que iniciar sesión ni crear llaves. El enlace está en config.py
(CARPETA_DRIVE) y se puede cambiar en el archivo .env.

Prueba:  python -m rag.drive
"""
import shutil
import tempfile
from pathlib import Path

import gdown

from config import CARPETA_DOCUMENTOS, CARPETA_DRIVE

TIPOS = (".pdf", ".docx")                     # los archivos que el proyecto sabe leer
CARPETA_ANTERIORES = "documentos_anteriores"  # aquí queda lo que ya no está en Drive


def descargar(carpeta_temporal):
    """Baja la carpeta de Drive y devuelve la lista de Word y PDF que traía."""
    gdown.download_folder(url=CARPETA_DRIVE, output=carpeta_temporal, quiet=True)
    return sorted(r for r in Path(carpeta_temporal).rglob("*") if r.suffix.lower() in TIPOS)


def apartar_sobrantes(destino, nombres_en_drive):
    """Mueve a otra carpeta lo que está en documentos/ pero ya no está en Drive."""
    for archivo in destino.iterdir():
        if archivo.suffix.lower() in TIPOS and archivo.name not in nombres_en_drive:
            Path(CARPETA_ANTERIORES).mkdir(exist_ok=True)
            shutil.move(str(archivo), str(Path(CARPETA_ANTERIORES) / archivo.name))
            print(f"  {archivo.name} no está en Drive: se movió a {CARPETA_ANTERIORES}/")


def sincronizar():
    """Deja en documentos/ los mismos Word y PDF que hay en la carpeta de Drive."""
    if not CARPETA_DRIVE:                      # sin enlace: se usa lo que ya está en la carpeta
        print("0. Drive:      sin enlace configurado, se usan los archivos de documentos/")
        return
    destino = Path(CARPETA_DOCUMENTOS)
    destino.mkdir(exist_ok=True)
    print("0. Drive:      conectando... (puede tardar medio minuto)", flush=True)
    with tempfile.TemporaryDirectory() as temporal:
        try:
            archivos = descargar(temporal)
        except Exception as error:             # sin internet, carpeta privada o enlace mal escrito
            print("0. Drive:      no se pudo conectar, se usan los archivos de documentos/")
            print(f"               Motivo: {str(error)[:160]}")
            return
        if not archivos:
            print("0. Drive:      la carpeta no tiene Word ni PDF, se usan los de documentos/")
            return
        apartar_sobrantes(destino, {a.name for a in archivos})
        for archivo in archivos:
            shutil.copy(archivo, destino / archivo.name)
    print(f"0. Drive:      {len(archivos)} documentos copiados en documentos/")


if __name__ == "__main__":
    sincronizar()
    for archivo in sorted(Path(CARPETA_DOCUMENTOS).iterdir()):
        if archivo.suffix.lower() in TIPOS:
            print(f"   - {archivo.name}")
