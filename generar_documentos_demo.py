"""Genera el corpus sintético y reproducible de Unicomfacauca Popayán."""
from pathlib import Path

from docx import Document
from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from config import CARPETA_DOCUMENTOS, PIE_DE_PAGINA
from generar_datos_sinteticos_dw import (
    BECAS, MODALIDADES, OFERTA_BASE, PERIODOS, PROGRAMAS, SEDES, valor_matricula,
)

CARPETA = Path(CARPETA_DOCUMENTOS)
AVISO = "Unicomfacauca Popayán · Material sintético de demostración académica"
PERIODO_ACTIVO = next(periodo for periodo in PERIODOS if periodo[-1])

FUENTE_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FUENTE_NEGRITA = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _cargar_fuente(ruta: str, tamano: int):
    if Path(ruta).exists():
        return ImageFont.truetype(ruta, tamano)
    return ImageFont.load_default()


def _dibujar_pdf_digital(ruta: Path, paginas: list[tuple[str, list[str]]]) -> Path:
    c = canvas.Canvas(str(ruta), pagesize=letter, invariant=True)
    _ancho, alto = letter
    for num_pag, (titulo, parrafos) in enumerate(paginas, start=1):
        c.setFont("Helvetica-Bold", 14.5)
        c.drawString(50, alto - 60, titulo)
        c.setFont("Helvetica-Oblique", 9)
        c.drawString(50, alto - 77, AVISO)
        c.setFont("Helvetica", 10.5)
        y = alto - 95
        for parrafo in parrafos:
            palabras = parrafo.split()
            linea = ""
            for p in palabras:
                prueba = f"{linea} {p}".strip()
                if c.stringWidth(prueba, "Helvetica", 10.5) > 512:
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


def _nuevo_word() -> Document:
    doc = Document()
    doc.sections[0].footer.paragraphs[0].text = AVISO
    return doc


def _pagina_word(doc, titulo: str, *parrafos: str) -> None:
    if doc.paragraphs:
        doc.add_page_break()
    doc.add_heading(titulo, level=1)
    for parrafo in parrafos:
        doc.add_paragraph(parrafo)


def crear_docx_reglamento() -> Path:
    ruta = CARPETA / "Reglamento_Admisiones_y_Homologaciones.docx"
    doc = _nuevo_word()
    doc.add_heading("Reglamento de Admisiones, Homologaciones y Devoluciones", level=1)
    doc.add_paragraph(
        "Unicomfacauca Popayán. Reglamento de demostración para los periodos 2026 y 2027."
    )

    doc.add_heading("Requisitos de Inscripción a Pregrado y Posgrado", level=2)
    doc.add_paragraph(
        "Para inscribirse a un programa de pregrado el aspirante debe presentar: documento de "
        "identidad ampliado al 150%, diploma o acta de grado de bachiller y resultados oficiales "
        "de la prueba Saber 11 (ICFES). Para especializaciones y maestrías se requiere título "
        "profesional universitario, hoja de vida y entrevista académica con la coordinación del programa."
    )

    _pagina_word(doc, "Homologación de Materias y Transferencia Externa")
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

    _pagina_word(doc, "Transferencia interna",
        "El cambio interno de programa exige un promedio acumulado mínimo de 3.5/5.0 y ausencia de sanciones. "
        "Radique la solicitud en el portal académico con un historial de asignaturas. La coordinación del programa "
        "revisa equivalencias y disponibilidad. El plazo de respuesta es de tres días hábiles.")
    _pagina_word(doc, "Validación por suficiencia",
        "El estudiante presenta un examen teórico-práctico con la coordinación de la asignatura y necesita una nota "
        "mínima de 4.0/5.0 para aprobar. La coordinación comunica el resultado en ocho días hábiles.")
    _pagina_word(doc, "Política de Aplazamiento y Devolución de Matrícula")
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
                    "pueden diferir el valor de su semestre en tres (3) cuotas directamente con la "
                    "Unicomfacauca Popayán sin intereses corrientes: 40% al momento de la matrícula, 30% en "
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
                    "2. Descuento por certificado electoral: En este escenario académico, el beneficio del 10% es "
                    "acumulable y se aplica al saldo después de la beca. El certificado debe estar vigente. La Ley 403 "
                    "de 1997 es la referencia del estímulo electoral para instituciones oficiales.",
                    "3. Renovación semestral de becas: Para conservar una beca en el semestre siguiente, el "
                    "estudiante debe matricular al menos el 80% de los créditos del periodo, no reprobar "
                    "ninguna asignatura y mantener el promedio mínimo exigido por su beca.",
                ],
            ),
            ("Conciliación del recibo", [
                "El recibo de matrícula se genera en el portal académico después de confirmar el programa y la jornada. "
                "Revise que el periodo, la tarifa y los descuentos coincidan con la liquidación antes de pagar.",
                "Conserve el comprobante de la transacción. Si el pago no aparece en el portal, solicite una conciliación en Tesorería "
                "con el número de recibo y la referencia del banco.",
            ]),
            ("Solicitud de crédito directo", [
                "Diligencie la solicitud en Tesorería antes del vencimiento de la matrícula ordinaria. Anexe la constancia de estrato "
                "y los soportes de ingresos del avalista. Tesorería envía el plan de pagos al correo institucional.",
                "La primera cuota habilita la legalización de matrícula una vez aceptado el acuerdo.",
            ]),
            ("Convenios con ICETEX", [
                "Verifique la convocatoria de la línea de crédito, los requisitos de admisión y la legalización de garantías. "
                "La oficina de financiación emite la constancia de admisión y el recibo para tramitar el desembolso.",
                "El estudiante consulta su estado de desembolso directamente en el portal de ICETEX.",
            ]),
            ("Orden de aplicación de beneficios", [
                "Tesorería calcula primero la beca institucional aplicable de mayor valor. Si el estudiante presenta el certificado "
                "electoral vigente, aplica el descuento del 10% sobre el saldo. El plan de pagos se calcula sobre el monto neto.",
            ]),
            ("Renovación de crédito y becas", [
                "El trámite de renovación incluye consultar el estado del beneficio, actualizar los soportes y revisar el recibo ajustado. "
                "En caso de beca, el comité verifica la carga académica y el cumplimiento del promedio mínimo antes de emitir la renovación.",
            ]),
            ("Canales de atención financiera", [
                "Tesorería de la Sede Principal Centro atiende discrepancias de liquidación. El portal académico recibe solicitudes de "
                "conciliación, soportes de beca y documentos del avalista. Conserve el número de radicado para consultar el estado.",
            ]),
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
    d1.text((130, 120), "UNICOMFACAUCA POPAYÁN - RECTORÍA", fill=(20, 40, 90), font=f_titulo)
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
        f"Cierre de inscripciones ordinarias 2027-1          {int(PERIODO_ACTIVO[5][-2:])} de enero de {PERIODO_ACTIVO[2]}",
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
    d1.text((1085, 2085), "MUESTRA ACADÉMICA", fill=(160, 30, 30), font=f_sello)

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
    d2.text((130, 1160), "Material sintético de demostración académica", fill=(20, 20, 20), font=f_sub)
    d2.text((130, 1200), "Rectora General - Unicomfacauca Popayán", fill=(50, 50, 50), font=f_texto)

    d1.text((130, 2200), AVISO, fill=(60, 60, 70), font=f_texto)
    d2.text((130, 2200), AVISO, fill=(60, 60, 70), font=f_texto)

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
    d.text((70, 108), "Facultad de Ingeniería y Tecnología - Unicomfacauca Popayán", fill=(210, 228, 255), font=f_h2)

    d.rectangle([60, 215, 1340, 930], outline=(18, 52, 110), width=4, fill=(255, 255, 255))
    lineas = [
        f"Beneficio: {BECAS[3][3]:.0f}% de descuento en el valor de la matrícula semestral.",
        "Aplica para: Ingeniería de Datos e IA, Ingeniería de Sistemas,",
        "Ingeniería Industrial, Ciberseguridad y Ciencia de Datos.",
        "",
        "Requisitos de postulación:",
        "- Puntaje Saber 11 mínimo de 310 puntos (aspirantes nuevos)",
        f"  o promedio universitario mínimo de {BECAS[3][4]:.1f} sobre 5.0.",
        "- Código oficial de convocatoria: CONV-STEM-27.",
        "- Fecha límite de envío de documentos: 20 de enero de 2027.",
        "- Enviar soporte y formulario F-BEC-01 a: becas@unicomfacauca.example",
    ]
    y = 260
    for linea in lineas:
        if linea:
            d.text((100, y), linea, fill=(25, 30, 40), font=f_body)
        y += 58

    d.text((100, 962), AVISO, fill=(25, 30, 40), font=f_body)
    img.save(ruta, "PNG")
    return ruta


def crear_docx_practicas_y_grado() -> Path:
    ruta = CARPETA / "Reglamento_Practicas_Pasantias_y_Grado.docx"
    doc = _nuevo_word()
    doc.add_heading("Reglamento de Prácticas Profesionales, Opciones de Grado e Inglés", level=1)
    doc.add_paragraph(
        "Normativa académica vigente para estudiantes de pregrado y posgrado de la Unicomfacauca Popayán."
    )

    doc.add_heading("Requisitos para Iniciar Práctica Profesional", level=2)
    doc.add_paragraph(
        "Para postularse a práctica profesional empresarial o social, el estudiante debe haber aprobado "
        "como mínimo el 75% de los créditos totales de su plan de estudios, contar con un promedio "
        "acumulado mínimo de 3.5 sobre 5.0 y haber cursado el taller obligatorio de preparación laboral "
        "dictado por la Oficina de Egresados y Prácticas."
    )

    _pagina_word(doc, "Modalidades de Opción de Grado")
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

    _pagina_word(doc, "Requisito de Inglés y Segunda Lengua para Graduación")
    doc.add_paragraph(
        "Todos los estudiantes de pregrado deben certificar como mínimo el nivel B1 de inglés según el "
        "Marco Común Europeo (MCER) para obtener su título. Para los programas de Ingeniería de Datos "
        "e Inteligencia Artificial y Maestría en Ciencia de Datos se exige nivel B2 de inglés. "
        "El requisito puede validarse presentando una vez el examen institucional gratuito del Centro "
        "de Idiomas o entregando un certificado internacional vigente (TOEFL, IELTS o Cambridge)."
    )
    _pagina_word(doc, "Cierre de práctica y trámite de graduación",
        "El tutor valida el informe y registra la calificación de práctica. El estudiante adjunta la constancia de aprobación, "
        "la certificación de idioma y el paz y salvo de biblioteca para radicar su solicitud de grado.")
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
                    "Las citas se agendan escribiendo a bienestar@unicomfacauca.example o en la enfermería de cada campus.",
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
                    "1. Convenios internacionales vigentes: La Unicomfacauca Popayán tiene acuerdos activos "
                    "de intercambio presencial de uno o dos semestres con universidades aliadas en España, "
                    "México, Chile y Alemania.",
                    "2. Requisitos de postulación a intercambio: Haber cursado y aprobado al menos cuatro (4) "
                    "semestres del programa académico, mantener un promedio acumulado mínimo de 4.0 sobre 5.0 "
                    "y no tener sanciones disciplinarias vigentes.",
                    "3. Condiciones financieras del intercambio: El estudiante paga únicamente su matrícula "
                    "ordinaria en la Unicomfacauca Popayán y queda totalmente exento de pagar matrícula en "
                    "la universidad extranjera de destino.",
                ],
            ),
            ("Ruta de acompañamiento psicológico", [
                "Solicite valoración inicial por el canal de Bienestar del portal estudiantil. En la primera cita se acuerdan "
                "los objetivos de seguimiento y se asignan las siguientes sesiones. Es posible solicitar un cambio de horario.",
            ]),
            ("Participación en deporte y cultura", [
                "La oficina de Bienestar publica las inscripciones al inicio de cada semestre. El estudiante confirma su horario de "
                "entrenamiento con el entrenador. Para tramitar el estímulo, Bienestar certifica la representación de la institución.",
            ]),
            ("Postulación al bono de alimentación", [
                "La convocatoria se publica en el portal. Presente la constancia de estrato y verifique que su matrícula esté activa. "
                "La oficina de Bienestar confirma la activación del subsidio y las cafeterías habilitadas.",
            ]),
            ("Preparación de un intercambio", [
                "Antes de viajar, acuerde con la coordinación qué asignaturas se reconocerán al regreso. El estudiante prepara un "
                "plan de estudios, seguro internacional y presupuesto para viaje y alojamiento.",
            ]),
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

    d.text((130, 270), "1. HORARIOS DE CAMPUS Y BIBLIOTECA EN POPAYÁN (2027)", fill=(20, 45, 95), font=f_sub)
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

    d.text((130, 1130), "Aplica a Sede Principal Centro, Campus Norte y Edificio de Ingenierías.", fill=(40, 40, 40), font=f_texto)
    d.text((130, 1060), "Nota: Para usar el biciparqueadero gratuito basta registrar el candado en portería.", fill=(40, 40, 40), font=f_texto)

    d.rectangle([1010, 1920, 1510, 2110], outline=(150, 30, 30), width=4)
    d.text((1045, 1955), "COPIA ESCANEADA", fill=(150, 30, 30), font=f_sello)
    d.text((1045, 2000), "DIRECCIÓN ADMINISTRATIVA", fill=(150, 30, 30), font=f_sello)
    d.text((1045, 2045), "VIGENCIA 2027", fill=(150, 30, 30), font=f_sello)

    d.text((130, 2200), AVISO, fill=(60, 60, 70), font=f_texto)
    img = img.rotate(0.4, resample=Image.Resampling.BICUBIC, fillcolor=(245, 243, 236))
    img.save(ruta, "PDF", resolution=150.0)
    return ruta


def crear_docx_soporte_ti() -> Path:
    ruta = CARPETA / "Guia_Soporte_TI_Plataforma_LMS_y_Carne.docx"
    doc = _nuevo_word()
    doc.add_heading("Guía de Soporte TI, Correo Institucional, Canvas LMS y Carné Digital", level=1)
    doc.add_paragraph(
        "Instructivo tecnológico para estudiantes nuevos y antiguos de la Unicomfacauca Popayán."
    )

    doc.add_heading("Activación de Correo Institucional y Campus Virtual (Canvas LMS)", level=2)
    doc.add_paragraph(
        "El correo institucional con dominio @estudiante.unicomfacauca.example y el acceso a la "
        "plataforma de clases Canvas LMS se activan automáticamente 24 horas después de que el pago "
        "de la matrícula queda legalizado en el sistema financiero. El ingreso inicial se realiza con "
        "una contraseña temporal entregada en el portal de ingreso."
    )

    _pagina_word(doc, "Beneficios Tecnológicos Gratuitos para Estudiantes")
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
        ("Restablecer contraseña", "Portal cuenta.unicomfacauca.example", "Inmediato (autoservicio)"),
        ("Soporte técnico y Canvas LMS", "soporte.ti@unicomfacauca.example", "Máximo 2 horas hábiles"),
        ("Carné estudiantil digital", "App Unicomfacauca (iOS y Android)", "Descarga gratuita e inmediata"),
    ]
    for idx, fila in enumerate(filas, start=1):
        for col, valor in enumerate(fila):
            tabla.rows[idx].cells[col].text = valor

    doc.save(ruta)
    return ruta


PERFILES = {
    1: "Diseño de flujos de datos, aprendizaje automático y soluciones responsables de inteligencia artificial.",
    2: "Desarrollo de software, administración de sistemas y diseño de soluciones informáticas para organizaciones.",
    3: "Optimización de procesos, logística, calidad y mejora de sistemas productivos.",
    4: "Gestión de organizaciones, liderazgo, emprendimiento y análisis financiero.",
    5: "Información financiera, auditoría, tributación y control de organizaciones.",
    6: "Construcción, pruebas y despliegue de aplicaciones web y móviles.",
    7: "Producción audiovisual, investigación periodística y comunicación para organizaciones.",
    8: "Evaluación e intervención psicológica en contextos educativos, sociales y organizacionales.",
    9: "Fundamentos jurídicos, solución de conflictos, litigio y análisis de políticas públicas.",
    10: "Inteligencia de negocios, visualización y análisis para la toma de decisiones.",
    11: "Gestión del riesgo informático, protección de infraestructura y respuesta a incidentes.",
    12: "Modelado estadístico, ciencia de datos aplicada e investigación en analítica avanzada.",
}


def crear_portafolio() -> Path:
    ruta = CARPETA / "Portafolio_Programas_y_Tarifas_2027.pdf"
    sedes = {sede[0]: sede for sede in SEDES}
    modalidades = {mod[0]: mod[1:] for mod in MODALIDADES}
    tarifas = [
        f"{pr[2]} | Matrícula semestral {PERIODO_ACTIVO[1]}: "
        f"${valor_matricula(pr[8], PERIODO_ACTIVO[2]):,}".replace(",", ".") + " COP."
        for pr in PROGRAMAS
    ]
    paginas = [
        ("Tarifas de matrícula 2027-1 · Programas 1 a 6", tarifas[:6]),
        ("Tarifas de matrícula 2027-1 · Programas 7 a 12", tarifas[6:]),
    ]
    for inicio in range(0, len(PROGRAMAS), 2):
        fichas = []
        for pr in PROGRAMAS[inicio:inicio + 2]:
            ubicaciones = [
                f"{sedes[sede][2]} ({' · '.join(modalidades[modalidad])})"
                for sede, modalidad in OFERTA_BASE[pr[0]]
            ]
            fichas.extend([
                f"{pr[2]} | {pr[1]} simulado | {pr[4]} | {pr[5]} créditos | {pr[6]} semestres.",
                f"Facultad: {pr[3]}. Perfil: {PERFILES[pr[0]]}",
                f"Oferta 2027-1: {'; '.join(ubicaciones)}.",
            ])
        paginas.append((f"Fichas académicas · Programas {inicio + 1} y {inicio + 2}", fichas))
    paginas.extend([
        ("Sedes y modalidades de Unicomfacauca Popayán", [
            f"{sede[2]} ({sede[1]}): {sede[5]}." for sede in SEDES
        ]),
        ("Cómo consultar el portafolio y las tarifas", [
            "La matrícula de referencia corresponde a un semestre completo. Consulte las dos primeras páginas para encontrar "
            "la tarifa base de su programa en 2027-1 y las fichas para confirmar sede, jornada y modalidad.",
            "Para comparar programas, identifique el nivel de formación, los créditos y el perfil de egreso. "
            "Las tarifas y los códigos SNIES de este catálogo se crearon para una simulación académica.",
        ]),
    ])
    return _dibujar_pdf_digital(ruta, paginas)


def generar_todos() -> list[Path]:
    CARPETA.mkdir(parents=True, exist_ok=True)
    return [
        crear_portafolio(),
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
    paginas_digitales = 0
    for archivo in archivos:
        match archivo.suffix:
            case ".pdf":
                paginas = PdfReader(archivo).pages
                seleccionables = sum(bool((pagina.extract_text() or "").strip()) for pagina in paginas)
                paginas_digitales += seleccionables
                detalle = f"{len(paginas)} páginas PDF ({seleccionables} seleccionables)"
            case ".docx":
                saltos = Document(archivo)._element.xpath(".//w:br[@w:type='page']")
                detalle = f"{1 + len(saltos)} páginas Word estimadas por saltos explícitos"
            case _:
                detalle = "1 imagen"
        print(f"  - {archivo.name}: {detalle}")
    print(f"Total de páginas PDF con texto seleccionable: {paginas_digitales}")
