"""Generador reproducible del corpus documental universitario para UniBot.

Crea en documentos/:
  1. Reglamento_Admisiones_y_Homologaciones.docx  (Word con títulos y tabla)
  2. Guia_Matricula_Financiera_y_Credito.pdf      (PDF digital con pie de página)
  3. Resolucion_042_Calendario_2027_escaneado.pdf (PDF 100% imagen sin capa de texto -> OCR)
  4. Afiche_Convocatoria_Becas_STEM_2027.png      (Imagen escaneada/afiche -> OCR/Visión)

Uso:
    python generar_documentos_demo.py
"""
from pathlib import Path

from docx import Document
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from config import CARPETA_DOCUMENTOS, PIE_DE_PAGINA

CARPETA = Path(CARPETA_DOCUMENTOS)

FUENTE_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FUENTE_NEGRITA = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _cargar_fuente(ruta: str, tamano: int):
    if Path(ruta).exists():
        return ImageFont.truetype(ruta, tamano)
    return ImageFont.load_default()


def crear_docx_reglamento() -> Path:
    ruta = CARPETA / "Reglamento_Admisiones_y_Homologaciones.docx"
    doc = Document()
    doc.add_heading("Reglamento de Admisiones, Homologaciones y Devoluciones", level=1)
    doc.add_paragraph(
        "Universidad Multicampus de Colombia. Documento oficial vigente para los periodos "
        "académicos 2026 y 2027 en todas las sedes (Cali, Popayán, Pasto, Bogotá y Campus Virtual)."
    )

    doc.add_heading("Requisitos de Inscripción a Pregrado y Posgrado", level=2)
    doc.add_paragraph(
        "Para inscribirse a un programa de pregrado el aspirante debe presentar: documento de "
        "identidad ampliado al 150%, diploma o acta de grado de bachiller y resultados oficiales "
        "de la prueba Saber 11 (ICFES). Para especializaciones y maestrías se requiere título "
        "profesional universitario, hoja de vida y entrevista académica con la coordinación del programa."
    )

    doc.add_heading("Homologación de Materias y Transferencia Externa", level=2)
    doc.add_paragraph(
        "Los estudiantes provenientes de otras instituciones de educación superior reconocidas por "
        "el Ministerio de Educación pueden solicitar homologación de asignaturas cumpliendo las "
        "siguientes condiciones: nota definitiva mínima de 3.8 sobre 5.0 en la asignatura cursada, "
        "antigüedad máxima de cinco (5) años desde su aprobación y equivalencia de al menos el 80% "
        "en los contenidos programáticos. Se puede homologar hasta un máximo del 60% de los créditos "
        "totales del plan de estudios. El estudio de homologación no tiene costo para transferencias "
        "externas y su respuesta se entrega en 5 días hábiles."
    )

    tabla = doc.add_table(rows=4, cols=3)
    encabezados = ["Tipo de trámite", "Nota o requisito mínimo", "Tiempo de respuesta"]
    for i, texto in enumerate(encabezados):
        tabla.rows[0].cells[i].text = texto
    datos = [
        ("Homologación externa", "Nota mínima 3.8/5.0 y máximo 5 años de antigüedad", "5 días hábiles"),
        ("Cambio interno de programa", "Promedio acumulado mínimo 3.5/5.0 sin sanción", "3 días hábiles"),
        ("Validación por suficiencia", "Examen teórico-práctico aprobado con mínimo 4.0/5.0", "8 días hábiles"),
    ]
    for idx, fila in enumerate(datos, start=1):
        for col, valor in enumerate(fila):
            tabla.rows[idx].cells[col].text = valor

    doc.add_heading("Política de Aplazamiento y Devolución de Matrícula", level=2)
    doc.add_paragraph(
        "Si un estudiante matriculado solicita retiro antes del inicio oficial de clases, la "
        "universidad reembolsa el 90% del valor pagado de matrícula. Si la solicitud se radica "
        "durante la primera semana de clases, se reembolsa el 50% o se permite congelar el 100% "
        "del saldo para el periodo académico inmediatamente siguiente. Después de la segunda semana "
        "de clases no procede devolución, salvo calamidad médica certificada."
    )

    doc.save(ruta)
    return ruta


def crear_pdf_guia_financiera() -> Path:
    ruta = CARPETA / "Guia_Matricula_Financiera_y_Credito.pdf"
    c = canvas.Canvas(str(ruta), pagesize=letter)
    ancho, alto = letter

    def dibujar_pagina(titulo: str, parrafos: list[str], num_pag: int):
        c.setFont("Helvetica-Bold", 15)
        c.drawString(50, alto - 60, titulo)
        c.setFont("Helvetica", 10.5)
        y = alto - 95
        for parrafo in parrafos:
            palabras = parrafo.split()
            linea = ""
            for p in palabras:
                prueba = f"{linea} {p}".strip()
                if len(prueba) > 86:
                    c.drawString(50, y, linea)
                    y -= 16
                    linea = p
                else:
                    linea = prueba
            if linea:
                c.drawString(50, y, linea)
                y -= 24
        c.setFont("Helvetica-Oblique", 8.5)
        c.drawString(50, 32, f"{PIE_DE_PAGINA} - Página {num_pag}")
        c.showPage()

    dibujar_pagina(
        "Guía de Matrícula Financiera, Pagos y Crédito Directo",
        [
            "1. Medios de pago habilitados: Los recibos de matrícula se pueden pagar en línea "
            "mediante botón PSE, tarjeta de crédito o de forma presencial en Bancolombia y Banco "
            "de Bogotá presentando el código de barras generado en el portal estudiantil.",
            "2. Plan de Pago Fraccionado Directo (0% interés): Los estudiantes de estratos 1, 2 y 3 "
            "pueden diferir el valor de su semestre en tres (3) cuotas iguales directamente con la "
            "Universidad Multicampus sin intereses corrientes: 40% al momento de la matrícula, 30% en "
            "el segundo mes de clases y 30% antes de exámenes finales. Requiere un codeudor o avalista "
            "con ingresos demostrables.",
            "3. Financiación externa: La universidad mantiene convenios vigentes con ICETEX (líneas "
            "Tú Eliges 0%, 25% y 100%) y cooperativas educativas regionales.",
        ],
        1,
    )
    dibujar_pagina(
        "Reglas de Acumulación de Becas y Descuentos Institucionales",
        [
            "1. No acumulación entre becas institucionales: Las becas institucionales (Beca Excelencia "
            "Académica del 50%, Beca Talento STEM del 40%, Beca Liderazgo Regional del 30% y Convenio "
            "Egresados del 15%) no son acumulables entre sí. En caso de que un aspirante cumpla "
            "requisitos para más de un beneficio, se aplica automáticamente el descuento de mayor valor.",
            "2. Descuento por certificado electoral: De conformidad con la Ley 403 de 1997, el "
            "descuento del 10% por presentar el certificado electoral vigente SÍ es acumulable con "
            "cualquier beca institucional o convenio.",
            "3. Renovación semestral de becas: Para conservar una beca en el semestre siguiente, el "
            "estudiante debe matricular al menos el 80% de los créditos del periodo, no reprobar "
            "ninguna asignatura y mantener el promedio mínimo exigido por su beca.",
        ],
        2,
    )
    c.save()
    return ruta


def crear_pdf_escaneado_resolucion() -> Path:
    """Crea un PDF 100% imagen (0 caracteres en pypdf) simulando una resolución escaneada."""
    ruta = CARPETA / "Resolucion_042_Calendario_2027_escaneado.pdf"
    f_titulo = _cargar_fuente(FUENTE_NEGRITA, 34)
    f_sub = _cargar_fuente(FUENTE_NEGRITA, 26)
    f_texto = _cargar_fuente(FUENTE_REGULAR, 24)
    f_sello = _cargar_fuente(FUENTE_NEGRITA, 22)

    def nueva_hoja() -> tuple[Image.Image, ImageDraw.ImageDraw]:
        img = Image.new("RGB", (1654, 2339), (250, 248, 242))
        draw = ImageDraw.Draw(img)
        draw.rectangle([70, 70, 1584, 2269], outline=(60, 60, 70), width=3)
        return img, draw

    # Página 1: Calendario Académico 2027-1
    p1, d1 = nueva_hoja()
    d1.text((130, 120), "UNIVERSIDAD MULTICAMPUS DE COLOMBIA - RECTORÍA", fill=(20, 40, 90), font=f_titulo)
    d1.text((130, 180), "RESOLUCIÓN RECTORAL No. 042 DE DICIEMBRE DE 2026", fill=(140, 20, 20), font=f_sub)
    d1.text(
        (130, 235),
        "Por la cual se fija el Calendario Académico y Derechos Pecuniarios del Periodo 2027-1",
        fill=(30, 30, 30),
        font=f_texto,
    )
    d1.line([(130, 290), (1520, 290)], fill=(40, 40, 40), width=3)

    d1.text((130, 330), "ARTÍCULO 1. FECHAS OFICIALES DEL PERIODO ACADÉMICO 2027-1", fill=(20, 40, 90), font=f_sub)
    filas_cal = [
        "Actividad académica 2027-1                         Fecha límite oficial",
        "Cierre de inscripciones ordinarias 2027-1          25 de enero de 2027",
        "Publicación de lista de admitidos                  26 de enero de 2027",
        "Pago de matrícula ordinaria sin recargo            Hasta el 29 de enero de 2027",
        "Matrícula extraordinaria (recargo del 8%)          Del 30 de enero al 5 de febrero de 2027",
        "Inducción a estudiantes nuevos                     6 de febrero de 2027",
        "Inicio oficial de clases periodo 2027-1            8 de febrero de 2027",
        "Finalización del semestre académico 2027-1         12 de junio de 2027",
    ]
    y = 410
    for idx, linea in enumerate(filas_cal):
        if idx == 0:
            d1.rectangle([120, y - 10, 1520, y + 40], fill=(225, 232, 245))
            d1.text((135, y), linea, fill=(10, 25, 60), font=f_sub)
        else:
            d1.text((135, y), linea, fill=(25, 25, 25), font=f_texto)
        d1.line([(120, y + 48), (1520, y + 48)], fill=(190, 190, 190), width=1)
        y += 68

    d1.text((130, 1020), "ARTÍCULO 2. REQUISITOS PARA POSTULACIÓN A BECAS 2027-1", fill=(20, 40, 90), font=f_sub)
    req_lines = [
        "Los aspirantes a Beca Excelencia Académica (50%), Beca Liderazgo Regional (30%)",
        "o Beca Talento STEM (40%) deberán radicar antes del 20 de enero de 2027:",
        "1. Formulario oficial F-BEC-01 debidamente firmado.",
        "2. Certificado oficial de notas o resultados Saber 11.",
        "3. Carta de motivación dirigida al Comité de Bienestar Universitario.",
        "4. Copia del recibo de servicio público para validación de estrato.",
    ]
    y = 1090
    for linea in req_lines:
        d1.text((135, y), linea, fill=(25, 25, 25), font=f_texto)
        y += 52

    # Sello simulado de escáner
    d1.rectangle([1050, 1960, 1510, 2140], outline=(160, 30, 30), width=4)
    d1.text((1085, 1995), "COPIA ESCANEADA", fill=(160, 30, 30), font=f_sello)
    d1.text((1085, 2040), "SECRETARÍA GENERAL", fill=(160, 30, 30), font=f_sello)
    d1.text((1085, 2085), "ORIGINAL FIRMADO", fill=(160, 30, 30), font=f_sello)

    # Página 2: Derechos pecuniarios 2027
    p2, d2 = nueva_hoja()
    d2.text((130, 120), "RESOLUCIÓN RECTORAL No. 042 - CONTINUACIÓN (PÁGINA 2)", fill=(20, 40, 90), font=f_sub)
    d2.text((130, 200), "ARTÍCULO 3. DERECHOS PECUNIARIOS VIGENTES PARA EL AÑO 2027", fill=(20, 40, 90), font=f_sub)
    pecuniarios = [
        "Concepto de derecho pecuniario 2027                Valor en COP",
        "Formulario de inscripción Pregrado                 $145.000",
        "Formulario de inscripción Posgrado                 $210.000",
        "Certificado oficial de calificaciones              $28.000",
        "Constancia de estudio y matrícula                  $18.000",
        "Derechos de grado (ceremonia ordinaria)            $680.000",
        "Examen de validación por suficiencia               $195.000",
        "Carné estudiantil duplicado                        $35.000",
    ]
    y = 285
    for idx, linea in enumerate(pecuniarios):
        if idx == 0:
            d2.rectangle([120, y - 10, 1520, y + 40], fill=(225, 232, 245))
            d2.text((135, y), linea, fill=(10, 25, 60), font=f_sub)
        else:
            d2.text((135, y), linea, fill=(25, 25, 25), font=f_texto)
        d2.line([(120, y + 48), (1520, y + 48)], fill=(190, 190, 190), width=1)
        y += 68

    d2.text((130, 960), "COMUNÍQUESE Y CÚMPLASE.", fill=(20, 20, 20), font=f_sub)
    d2.line([(130, 1140), (680, 1140)], fill=(30, 30, 30), width=3)
    d2.text((130, 1160), "Dra. Elena Patricia Morales", fill=(20, 20, 20), font=f_sub)
    d2.text((130, 1200), "Rectora General - Universidad Multicampus", fill=(50, 50, 50), font=f_texto)

    # Ligera rotación tipo escáner físico (0.5 grados)
    p1 = p1.rotate(0.4, resample=Image.Resampling.BICUBIC, fillcolor=(245, 243, 236))
    p2 = p2.rotate(-0.4, resample=Image.Resampling.BICUBIC, fillcolor=(245, 243, 236))
    p1.save(ruta, "PDF", resolution=150.0, save_all=True, append_images=[p2])
    return ruta


def crear_afiche_png_becas() -> Path:
    ruta = CARPETA / "Afiche_Convocatoria_Becas_STEM_2027.png"
    img = Image.new("RGB", (1400, 1000), (242, 247, 255))
    d = ImageDraw.Draw(img)

    f_h1 = _cargar_fuente(FUENTE_NEGRITA, 42)
    f_h2 = _cargar_fuente(FUENTE_NEGRITA, 28)
    f_body = _cargar_fuente(FUENTE_REGULAR, 25)

    d.rectangle([0, 0, 1400, 175], fill=(18, 52, 110))
    d.text((70, 42), "CONVOCATORIA BECA TALENTO STEM 2027-1", fill=(255, 255, 255), font=f_h1)
    d.text((70, 108), "Facultad de Ingeniería y Tecnología - Universidad Multicampus", fill=(210, 228, 255), font=f_h2)

    d.rectangle([60, 215, 1340, 930], outline=(18, 52, 110), width=4, fill=(255, 255, 255))
    lineas = [
        "Beneficio: 40% de descuento en el valor de la matrícula semestral.",
        "Aplica para: Ingeniería de Datos e IA, Ingeniería de Sistemas,",
        "Ingeniería Industrial, Ciberseguridad y Ciencia de Datos.",
        "",
        "Requisitos de postulación:",
        "- Puntaje Saber 11 mínimo de 310 puntos (aspirantes nuevos)",
        "  o promedio universitario mínimo de 4.2 sobre 5.0.",
        "- Código oficial de convocatoria: CONV-STEM-27.",
        "- Fecha límite de envío de documentos: 20 de enero de 2027.",
        "- Enviar soporte y formulario F-BEC-01 a: becas@unimulticampus.edu.co",
    ]
    y = 260
    for linea in lineas:
        if linea:
            d.text((100, y), linea, fill=(25, 30, 40), font=f_body)
        y += 58

    img.save(ruta, "PNG")
    return ruta


def generar_todos() -> list[Path]:
    CARPETA.mkdir(exist_ok=True)
    creados = [
        crear_docx_reglamento(),
        crear_pdf_guia_financiera(),
        crear_pdf_escaneado_resolucion(),
        crear_afiche_png_becas(),
    ]
    return creados


if __name__ == "__main__":
    archivos = generar_todos()
    print(f"Corpus universitario generado en '{CARPETA}/':")
    for a in archivos:
        print(f"  - {a.name:48s} ({a.stat().st_size / 1024:.1f} KB)")
