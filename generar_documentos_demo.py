"""Generador reproducible del corpus documental universitario ampliado (8 documentos).

Crea en documentos/:
  1. Reglamento_Admisiones_y_Homologaciones.docx                 (Word con títulos y tabla)
  2. Guia_Matricula_Financiera_y_Credito.pdf                     (PDF digital con pie de página)
  3. Resolucion_042_Calendario_2027_escaneado.pdf                (PDF 100% imagen sin texto -> OCR)
  4. Afiche_Convocatoria_Becas_STEM_2027.png                     (Imagen escaneada/afiche -> OCR)
  5. Reglamento_Practicas_Pasantias_y_Grado.docx                 (Word: prácticas, grado e inglés)
  6. Manual_Bienestar_Salud_y_Movilidad_Internacional.pdf        (PDF digital: salud, bonos, intercambios)
  7. Circular_019_Parqueaderos_Biblioteca_y_Horarios_escaneado.pdf (PDF 100% imagen sin texto -> OCR)
  8. Guia_Soporte_TI_Plataforma_LMS_y_Carne.docx                 (Word: Canvas LMS, correo y beneficios TI)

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


def _dibujar_pdf_digital(ruta: Path, paginas: list[tuple[str, list[str]]]) -> Path:
    c = canvas.Canvas(str(ruta), pagesize=letter)
    _ancho, alto = letter
    for num_pag, (titulo, parrafos) in enumerate(paginas, start=1):
        c.setFont("Helvetica-Bold", 14.5)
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
    c.save()
    return ruta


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
    for i, texto in enumerate(["Tipo de trámite", "Nota o requisito mínimo", "Tiempo de respuesta"]):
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
    return _dibujar_pdf_digital(
        ruta,
        [
            (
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
            ),
            (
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
            ),
        ],
    )


def crear_pdf_escaneado_resolucion() -> Path:
    """Crea un PDF 100% imagen (0 caracteres en pypdf) simulando la Resolución 042 escaneada."""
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

    d1.rectangle([1050, 1960, 1510, 2140], outline=(160, 30, 30), width=4)
    d1.text((1085, 1995), "COPIA ESCANEADA", fill=(160, 30, 30), font=f_sello)
    d1.text((1085, 2040), "SECRETARÍA GENERAL", fill=(160, 30, 30), font=f_sello)
    d1.text((1085, 2085), "ORIGINAL FIRMADO", fill=(160, 30, 30), font=f_sello)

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


def crear_docx_practicas_y_grado() -> Path:
    ruta = CARPETA / "Reglamento_Practicas_Pasantias_y_Grado.docx"
    doc = Document()
    doc.add_heading("Reglamento de Prácticas Profesionales, Opciones de Grado e Inglés", level=1)
    doc.add_paragraph(
        "Normativa académica vigente para estudiantes de pregrado y posgrado de la Universidad Multicampus."
    )

    doc.add_heading("Requisitos para Iniciar Práctica Profesional", level=2)
    doc.add_paragraph(
        "Para postularse a práctica profesional empresarial o social, el estudiante debe haber aprobado "
        "como mínimo el 75% de los créditos totales de su plan de estudios, contar con un promedio "
        "acumulado mínimo de 3.5 sobre 5.0 y haber cursado el taller obligatorio de preparación laboral "
        "dictado por la Oficina de Egresados y Prácticas."
    )

    doc.add_heading("Modalidades de Opción de Grado", level=2)
    tabla = doc.add_table(rows=5, cols=3)
    for i, texto in enumerate(["Modalidad de grado", "Duración o condición", "Requisito de aprobación"]):
        tabla.rows[0].cells[i].text = texto
    filas = [
        ("Pasantía empresarial", "6 meses en empresa con convenio vigente", "Evaluación empresa y tutor >= 3.8/5.0"),
        ("Proyecto de investigación", "1 o 2 semestres en semillero o grupo", "Sustentación pública ante jurados"),
        ("Diplomado de profundización", "120 horas académicas", "Nota definitiva mínima de 4.0 sobre 5.0"),
        ("Opción coterminal en posgrado", "Cursar 12 créditos de especialización o maestría", "Aprobar cada materia con mínimo 3.8/5.0"),
    ]
    for idx, fila in enumerate(filas, start=1):
        for col, valor in enumerate(fila):
            tabla.rows[idx].cells[col].text = valor

    doc.add_heading("Requisito de Inglés y Segunda Lengua para Graduación", level=2)
    doc.add_paragraph(
        "Todos los estudiantes de pregrado deben certificar como mínimo el nivel B1 de inglés según el "
        "Marco Común Europeo (MCER) para obtener su título. Para los programas de Ingeniería de Datos "
        "e Inteligencia Artificial y Maestría en Ciencia de Datos se exige nivel B2 de inglés. "
        "El requisito puede validarse presentando una vez el examen institucional gratuito del Centro "
        "de Idiomas o entregando un certificado internacional vigente (TOEFL, IELTS o Cambridge)."
    )
    doc.save(ruta)
    return ruta


def crear_pdf_bienestar_y_movilidad() -> Path:
    ruta = CARPETA / "Manual_Bienestar_Salud_y_Movilidad_Internacional.pdf"
    return _dibujar_pdf_digital(
        ruta,
        [
            (
                "Manual de Bienestar Universitario, Salud y Apoyo Socioeconómico",
                [
                    "1. Atención psicológica y salud mental: Todos los estudiantes matriculados tienen "
                    "derecho a acompañamiento psicológico gratuito hasta por ocho (8) sesiones por semestre. "
                    "Las citas se agendan escribiendo a bienestar@unimulticampus.edu.co o en la enfermería de cada campus.",
                    "2. Deporte, cultura y estímulos: El acceso al gimnasio universitario y a las selecciones "
                    "deportivas y grupos culturales es gratuito. Los estudiantes que representen oficialmente "
                    "a la universidad en torneos regionales o nacionales reciben un estímulo del 5% de descuento "
                    "en su matrícula semestral.",
                    "3. Bono de alimentación estudiantil: Los estudiantes de estratos 1 y 2 pueden postularse "
                    "al bono de almuerzo subsidiado al 70%, pagando únicamente $4.500 COP por almuerzo completo "
                    "en las cafeterías de los campus presenciales.",
                ],
            ),
            (
                "Programa de Movilidad Académica e Intercambios Internacionales",
                [
                    "1. Convenios internacionales vigentes: La Universidad Multicampus tiene acuerdos activos "
                    "de intercambio presencial de uno o dos semestres con universidades aliadas en España, "
                    "México, Chile y Alemania.",
                    "2. Requisitos de postulación a intercambio: Haber cursado y aprobado al menos cuatro (4) "
                    "semestres del programa académico, mantener un promedio acumulado mínimo de 4.0 sobre 5.0 "
                    "y no tener sanciones disciplinarias vigentes.",
                    "3. Condiciones financieras del intercambio: El estudiante paga únicamente su matrícula "
                    "ordinaria en la Universidad Multicampus y queda totalmente exento de pagar matrícula en "
                    "la universidad extranjera de destino.",
                ],
            ),
        ],
    )


def crear_pdf_escaneado_circular_019() -> Path:
    """Crea un 2do PDF 100% imagen (0 chars nativos) con horarios, parqueaderos y biblioteca."""
    ruta = CARPETA / "Circular_019_Parqueaderos_Biblioteca_y_Horarios_escaneado.pdf"
    f_titulo = _cargar_fuente(FUENTE_NEGRITA, 32)
    f_sub = _cargar_fuente(FUENTE_NEGRITA, 25)
    f_texto = _cargar_fuente(FUENTE_REGULAR, 23)
    f_sello = _cargar_fuente(FUENTE_NEGRITA, 21)

    img = Image.new("RGB", (1654, 2339), (249, 248, 244))
    d = ImageDraw.Draw(img)
    d.rectangle([70, 70, 1584, 2269], outline=(55, 65, 80), width=3)

    d.text((130, 120), "DIRECCIÓN ADMINISTRATIVA Y DE CAMPUS - CIRCULAR 019", fill=(20, 45, 95), font=f_titulo)
    d.text((130, 175), "Horarios de Atención, Biblioteca y Tarifas de Parqueadero Estudiantil 2027", fill=(130, 25, 25), font=f_sub)
    d.line([(130, 230), (1520, 230)], fill=(40, 40, 40), width=3)

    d.text((130, 270), "1. HORARIOS DE CAMPUS Y BIBLIOTECA GENERAL (2027)", fill=(20, 45, 95), font=f_sub)
    horarios = [
        "- Lunes a viernes: 6:30 a.m. a 9:30 p.m. (jornada continua).",
        "- Sábados: 7:00 a.m. a 4:00 p.m.",
        "- Semanas de exámenes finales: la biblioteca extiende su horario hasta las 11:00 p.m.",
        "- Préstamo de portátiles en biblioteca: gratuito hasta por 4 horas diarias con carné.",
        "- Multa por mora en devolución de libros de colección general: $2.500 por día.",
    ]
    y = 330
    for linea in horarios:
        d.text((135, y), linea, fill=(25, 25, 25), font=f_texto)
        y += 52

    d.text((130, 640), "2. TARIFAS DE PARQUEADERO ESTUDIANTIL 2027 (CON CARNÉ VIGENTE)", fill=(20, 45, 95), font=f_sub)
    filas_parq = [
        "Tipo de vehículo                  Tarifa plana por día        Mensualidad estudiantil",
        "Automóvil                         $3.500                      $58.000",
        "Motocicleta                       $1.800                      $30.000",
        "Bicicleta o patineta eléctrica    $0 (Gratuito)               $0 (Gratuito con registro)",
    ]
    y = 710
    for idx, linea in enumerate(filas_parq):
        if idx == 0:
            d.rectangle([120, y - 10, 1520, y + 38], fill=(225, 234, 246))
            d.text((135, y), linea, fill=(10, 25, 60), font=f_sub)
        else:
            d.text((135, y), linea, fill=(25, 25, 25), font=f_texto)
        d.line([(120, y + 46), (1520, y + 46)], fill=(190, 190, 190), width=1)
        y += 66

    d.text((130, 1060), "Nota: Para usar el biciparqueadero gratuito basta registrar el candado en portería.", fill=(40, 40, 40), font=f_texto)

    d.rectangle([1010, 1920, 1510, 2110], outline=(150, 30, 30), width=4)
    d.text((1045, 1955), "COPIA ESCANEADA", fill=(150, 30, 30), font=f_sello)
    d.text((1045, 2000), "DIRECCIÓN ADMINISTRATIVA", fill=(150, 30, 30), font=f_sello)
    d.text((1045, 2045), "VIGENCIA 2027", fill=(150, 30, 30), font=f_sello)

    img = img.rotate(0.4, resample=Image.Resampling.BICUBIC, fillcolor=(245, 243, 236))
    img.save(ruta, "PDF", resolution=150.0)
    return ruta


def crear_docx_soporte_ti() -> Path:
    ruta = CARPETA / "Guia_Soporte_TI_Plataforma_LMS_y_Carne.docx"
    doc = Document()
    doc.add_heading("Guía de Soporte TI, Correo Institucional, Canvas LMS y Carné Digital", level=1)
    doc.add_paragraph(
        "Instructivo tecnológico para estudiantes nuevos y antiguos de la Universidad Multicampus."
    )

    doc.add_heading("Activación de Correo Institucional y Campus Virtual (Canvas LMS)", level=2)
    doc.add_paragraph(
        "El correo institucional con dominio @estudiante.unimulticampus.edu.co y el acceso a la "
        "plataforma de clases Canvas LMS se activan automáticamente 24 horas después de que el pago "
        "de la matrícula queda legalizado en el sistema financiero. El ingreso inicial se realiza con "
        "el número de documento como contraseña temporal."
    )

    doc.add_heading("Beneficios Tecnológicos Gratuitos para Estudiantes", level=2)
    doc.add_paragraph(
        "Con la cuenta institucional activa, cada estudiante recibe sin costo adicional: licencia "
        "oficial de Microsoft 365 (Word, Excel, PowerPoint y Teams), verificación para el paquete "
        "GitHub Student Developer Pack y 50 GB de almacenamiento en la nube académica."
    )

    doc.add_heading("Mesa de Ayuda TI y Carné Digital", level=2)
    tabla = doc.add_table(rows=4, cols=3)
    for i, texto in enumerate(["Servicio TI", "Canal oficial", "Tiempo de respuesta"]):
        tabla.rows[0].cells[i].text = texto
    filas = [
        ("Restablecer contraseña", "Portal cuenta.unimulticampus.edu.co", "Inmediato (autoservicio)"),
        ("Soporte técnico y Canvas LMS", "soporte.ti@unimulticampus.edu.co", "Máximo 2 horas hábiles"),
        ("Carné estudiantil digital", "App UniMulticampus (iOS y Android)", "Descarga gratuita e inmediata"),
    ]
    for idx, fila in enumerate(filas, start=1):
        for col, valor in enumerate(fila):
            tabla.rows[idx].cells[col].text = valor

    doc.save(ruta)
    return ruta


def generar_todos() -> list[Path]:
    CARPETA.mkdir(exist_ok=True)
    return [
        crear_docx_reglamento(),
        crear_pdf_guia_financiera(),
        crear_pdf_escaneado_resolucion(),
        crear_afiche_png_becas(),
        crear_docx_practicas_y_grado(),
        crear_pdf_bienestar_y_movilidad(),
        crear_pdf_escaneado_circular_019(),
        crear_docx_soporte_ti(),
    ]


if __name__ == "__main__":
    archivos = generar_todos()
    print(f"Corpus universitario generado en '{CARPETA}/' ({len(archivos)} documentos):")
    for a in archivos:
        print(f"  - {a.name:62s} ({a.stat().st_size / 1024:.1f} KB)")
