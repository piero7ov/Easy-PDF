from flask import Flask, render_template, request, send_file
from PyPDF2 import PdfMerger, PdfReader, PdfWriter
import os
import zipfile
import subprocess
from uuid import uuid4
from werkzeug.utils import secure_filename

app = Flask(__name__)

# Carpetas para ficheros temporales
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
OUTPUT_FOLDER = os.path.join(BASE_DIR, "outputs")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# Ruta al ejecutable de LibreOffice en Windows
SOFFICE_CMD = r"C:\Program Files\LibreOffice\program\soffice.exe"

ALLOWED_PDF_EXTENSIONS = {"pdf"}
ALLOWED_DOC_EXTENSIONS = {"doc", "docx", "odt"}
ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png"}


def allowed_pdf(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_PDF_EXTENSIONS


def allowed_doc(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_DOC_EXTENSIONS


def allowed_image(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS


def parse_page_ranges(ranges_str: str, total_pages: int) -> list[int]:
    """
    Convierte un string tipo '1-3,5,8-10' en una lista de índices (0-based).
    Ignora valores inválidos o fuera de rango.
    """
    pages: set[int] = set()
    if not ranges_str:
        return []

    for part in ranges_str.split(","):
        part = part.strip()
        if not part:
            continue

        if "-" in part:
            try:
                start_str, end_str = part.split("-", 1)
                start = int(start_str)
                end = int(end_str)
            except ValueError:
                continue

            if start > end:
                start, end = end, start

            for p in range(start, end + 1):
                if 1 <= p <= total_pages:
                    pages.add(p - 1)
        else:
            try:
                p = int(part)
            except ValueError:
                continue

            if 1 <= p <= total_pages:
                pages.add(p - 1)

    return sorted(pages)


def convert_office_to_pdf(input_path: str, output_dir: str) -> str:
    """
    Usa LibreOffice en modo headless para convertir .doc / .docx / .odt a PDF.
    """
    cmd = [
        SOFFICE_CMD,
        "--headless",
        "--convert-to",
        "pdf",
        "--outdir",
        output_dir,
        input_path,
    ]

    result = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    if result.returncode != 0:
        raise RuntimeError(
            "Error al convertir con LibreOffice (DOC/ODT a PDF):\n"
            f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        )

    base_name = os.path.splitext(os.path.basename(input_path))[0]
    converted_path = os.path.join(output_dir, base_name + ".pdf")

    if not os.path.exists(converted_path):
        raise FileNotFoundError(
            "No se encontró el PDF convertido en la carpeta de salida.\n"
            f"Buscado: {converted_path}\n"
            f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        )

    return converted_path


def convert_pdf_to_office(input_path: str, output_dir: str, formato: str) -> str:
    """
    Convierte un PDF a .docx o .odt usando LibreOffice.
    formato: "docx" o "odt"

    Usamos el filtro de importación de PDF (writer_pdf_import) y un convert-to
    simple ('docx' / 'odt'). Si el nombre de salida no coincide exactamente
    con el esperado, buscamos cualquier archivo reciente con esa extensión.
    """
    formato = formato.lower()
    if formato not in ("docx", "odt"):
        raise ValueError("Formato no soportado, usa 'docx' u 'odt'.")

    cmd = [
        SOFFICE_CMD,
        "--headless",
        "--infilter=writer_pdf_import",
        "--convert-to",
        formato,
        "--outdir",
        output_dir,
        input_path,
    ]

    result = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Error al convertir con LibreOffice (PDF a {formato}):\n"
            f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        )

    base_name = os.path.splitext(os.path.basename(input_path))[0]
    expected_path = os.path.join(output_dir, f"{base_name}.{formato}")

    if os.path.exists(expected_path):
        return expected_path

    # Si no está el esperado, buscamos cualquier archivo .docx / .odt
    # recién generado en la carpeta de salida.
    candidates = [
        f for f in os.listdir(output_dir)
        if f.lower().endswith(f".{formato}")
    ]

    if candidates:
        # Elegimos el más reciente por fecha de modificación
        latest = max(
            candidates,
            key=lambda f: os.path.getmtime(os.path.join(output_dir, f)),
        )
        return os.path.join(output_dir, latest)

    raise FileNotFoundError(
        "No se encontró el archivo convertido en la carpeta de salida.\n"
        f"Ruta esperada: {expected_path}\n"
        f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )


@app.route("/")
def index():
    return render_template("index.html")


# -------------------
# 1) Unir PDF
# -------------------
@app.route("/unir", methods=["POST"])
def unir_pdf():
    """
    Une varios archivos PDF enviados desde el formulario
    y devuelve un único PDF descargable.
    """
    files = request.files.getlist("pdfs")

    # Filtramos solo los PDF válidos
    pdf_files = [f for f in files if f and allowed_pdf(f.filename)]

    if not pdf_files:
        return "No se han enviado PDFs válidos", 400

    merger = PdfMerger()
    temp_paths = []

    try:
        # Guardamos y añadimos cada PDF al merger
        for f in pdf_files:
            filename = secure_filename(f.filename)
            temp_path = os.path.join(UPLOAD_FOLDER, f"{uuid4()}_{filename}")
            f.save(temp_path)
            temp_paths.append(temp_path)
            merger.append(temp_path)

        # Guardamos el resultado
        output_filename = f"unido_{uuid4()}.pdf"
        output_path = os.path.join(OUTPUT_FOLDER, output_filename)
        merger.write(output_path)
        merger.close()

        return send_file(
            output_path,
            as_attachment=True,
            download_name="unido.pdf",
            mimetype="application/pdf",
        )

    finally:
        # Limpieza básica de archivos temporales de entrada
        for path in temp_paths:
            if os.path.exists(path):
                os.remove(path)


# -------------------
# 2) Separar PDF
# -------------------
@app.route("/separar", methods=["POST"])
def separar_pdf():
    """
    Separa un PDF en páginas individuales y devuelve un ZIP
    con un PDF por cada página.
    """
    file = request.files.get("pdf")

    if not file or not allowed_pdf(file.filename):
        return "Debes enviar un archivo PDF válido", 400

    # Guardamos el PDF original
    filename = secure_filename(file.filename)
    input_path = os.path.join(UPLOAD_FOLDER, f"{uuid4()}_{filename}")
    file.save(input_path)

    temp_outputs = []
    zip_path = None

    try:
        reader = PdfReader(input_path)

        # Carpeta temporal específica para este trabajo
        job_id = uuid4()
        job_folder = os.path.join(OUTPUT_FOLDER, f"split_{job_id}")
        os.makedirs(job_folder, exist_ok=True)

        # Creamos un PDF por página
        for i, page in enumerate(reader.pages):
            writer = PdfWriter()
            writer.add_page(page)
            page_filename = f"page_{i+1}.pdf"
            page_path = os.path.join(job_folder, page_filename)
            with open(page_path, "wb") as out_f:
                writer.write(out_f)
            temp_outputs.append(page_path)

        # Empaquetamos todo en un ZIP
        zip_filename = f"paginas_{job_id}.zip"
        zip_path = os.path.join(OUTPUT_FOLDER, zip_filename)

        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            for path in temp_outputs:
                arcname = os.path.basename(path)
                zipf.write(path, arcname=arcname)

        return send_file(
            zip_path,
            as_attachment=True,
            download_name="paginas_separadas.zip",
            mimetype="application/zip",
        )

    finally:
        # Limpieza: borramos el PDF original
        if os.path.exists(input_path):
            os.remove(input_path)
        # Podrías borrar también job_folder si no quieres conservarlo


# -------------------
# 3) Word / ODT -> PDF
# -------------------
@app.route("/convertir", methods=["POST"])
def convertir_a_pdf():
    """
    Convierte documentos .doc / .docx / .odt a PDF usando LibreOffice.
    """
    file = request.files.get("documento")

    if not file or not allowed_doc(file.filename):
        return "Debes enviar un archivo .doc, .docx u .odt válido", 400

    filename = secure_filename(file.filename)
    input_path = os.path.join(UPLOAD_FOLDER, f"{uuid4()}_{filename}")
    file.save(input_path)

    try:
        converted_path = convert_office_to_pdf(input_path, OUTPUT_FOLDER)

        # Lo descargamos con un nombre genérico
        return send_file(
            converted_path,
            as_attachment=True,
            download_name="documento_convertido.pdf",
            mimetype="application/pdf",
        )

    except Exception as e:
        # En producción, aquí lo ideal es loguear el error
        return f"Ocurrió un problema al convertir el documento: {e}", 500

    finally:
        if os.path.exists(input_path):
            os.remove(input_path)


# -------------------
# 4) Extraer páginas de un PDF
# -------------------
@app.route("/extraer", methods=["POST"])
def extraer_paginas():
    """
    Extrae páginas concretas de un PDF en función de un rango tipo:
    1-3,5,8-10
    """
    file = request.files.get("pdf")
    rangos = request.form.get("rangos", "")

    if not file or not allowed_pdf(file.filename):
        return "Debes enviar un archivo PDF válido", 400

    filename = secure_filename(file.filename)
    input_path = os.path.join(UPLOAD_FOLDER, f"{uuid4()}_{filename}")
    file.save(input_path)

    try:
        reader = PdfReader(input_path)
        total_pages = len(reader.pages)

        pages_to_keep = parse_page_ranges(rangos, total_pages)
        if not pages_to_keep:
            return "No se ha indicado ningún rango de páginas válido.", 400

        writer = PdfWriter()
        for idx in pages_to_keep:
            writer.add_page(reader.pages[idx])

        output_filename = f"paginas_{uuid4()}.pdf"
        output_path = os.path.join(OUTPUT_FOLDER, output_filename)
        with open(output_path, "wb") as out_f:
            writer.write(out_f)

        return send_file(
            output_path,
            as_attachment=True,
            download_name="paginas_seleccionadas.pdf",
            mimetype="application/pdf",
        )

    finally:
        if os.path.exists(input_path):
            os.remove(input_path)


# -------------------
# 5) Imágenes (JPG/PNG) -> PDF
# -------------------
@app.route("/imagenes_pdf", methods=["POST"])
def imagenes_a_pdf():
    """
    Convierte una o varias imágenes JPG/PNG en un único PDF
    (una imagen por página).
    """
    files = request.files.getlist("imagenes")

    # Filtramos solo imágenes válidas
    image_files = [f for f in files if f and allowed_image(f.filename)]

    if not image_files:
        return "Debes enviar al menos una imagen JPG o PNG válida.", 400

    temp_paths = []

    try:
        try:
            from PIL import Image
        except ImportError:
            return "Falta la librería Pillow. Instálala con: pip install pillow", 500

        pil_images = []

        # Guardamos y abrimos cada imagen
        for f in image_files:
            filename = secure_filename(f.filename)
            temp_path = os.path.join(UPLOAD_FOLDER, f"{uuid4()}_{filename}")
            f.save(temp_path)
            temp_paths.append(temp_path)

            img = Image.open(temp_path)
            # Convertimos a RGB para evitar problemas con PDF
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")
            pil_images.append(img)

        # PDF final: 1ª imagen como base, resto como páginas adicionales
        first_image, *rest_images = pil_images

        output_filename = f"imagenes_{uuid4()}.pdf"
        output_path = os.path.join(OUTPUT_FOLDER, output_filename)

        first_image.save(
            output_path,
            "PDF",
            save_all=True,
            append_images=rest_images
        )

        # Cerramos las imágenes
        for img in pil_images:
            img.close()

        return send_file(
            output_path,
            as_attachment=True,
            download_name="imagenes_a_pdf.pdf",
            mimetype="application/pdf",
        )

    finally:
        # Borramos las imágenes temporales
        for path in temp_paths:
            if os.path.exists(path):
                os.remove(path)


# -------------------
# 6) PDF -> Word / ODT
# -------------------
@app.route("/pdf_a_documento", methods=["POST"])
def pdf_a_documento():
    """
    Convierte un PDF a Word (.docx) u ODT usando LibreOffice.
    """
    file = request.files.get("pdf")
    formato = request.form.get("formato", "docx").lower()

    if not file or not allowed_pdf(file.filename):
        return "Debes enviar un archivo PDF válido", 400

    if formato not in ("docx", "odt"):
        return "Formato de salida no válido.", 400

    filename = secure_filename(file.filename)
    input_path = os.path.join(UPLOAD_FOLDER, f"{uuid4()}_{filename}")
    file.save(input_path)

    try:
        converted_path = convert_pdf_to_office(input_path, OUTPUT_FOLDER, formato)

        if formato == "docx":
            mimetype = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            download_name = "documento_convertido.docx"
        else:
            mimetype = "application/vnd.oasis.opendocument.text"
            download_name = "documento_convertido.odt"

        return send_file(
            converted_path,
            as_attachment=True,
            download_name=download_name,
            mimetype=mimetype,
        )

    except Exception as e:
        return f"Ocurrió un problema al convertir el PDF: {e}", 500

    finally:
        if os.path.exists(input_path):
            os.remove(input_path)


if __name__ == "__main__":
    # Para desarrollo; en producción usar WSGI (gunicorn, etc.)
    app.run(debug=True)


