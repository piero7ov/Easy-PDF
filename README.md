# Easy PDF | Pierodev

Aplicación web sencilla hecha con **Flask** que permite trabajar con documentos PDF desde el navegador.

Está pensada para ejecutarse **en local**: tú levantas el servidor en tu ordenador y accedes a `http://127.0.0.1:5000` para usar todas las herramientas.

> ⚠️ Esta app **no funciona en GitHub Pages** (necesita Python y LibreOffice).  
> El código está aquí para que puedas descargarlo y ejecutarlo en tu propio equipo.

---

## ✨ Funcionalidades

Easy PDF incluye varias herramientas útiles:

1. **Unir PDF**
   - Sube varios archivos PDF y los combina en un único documento.

2. **Separar PDF**
   - Sube un PDF y genera un archivo ZIP con **un PDF por cada página**.

3. **Word / ODT → PDF**
   - Convierte documentos `.doc`, `.docx` o `.odt` a PDF usando LibreOffice.

4. **Extraer páginas de un PDF**
   - Indica un rango de páginas (por ejemplo `1-3,5,8-10`).
   - Genera un nuevo PDF solo con esas páginas.

5. **Imágenes → PDF**
   - Convierte una o varias imágenes `.jpg`, `.jpeg` o `.png` en un solo PDF.
   - Cada imagen va en una página diferente.

6. **PDF → Word / ODT**
   - Convierte un PDF a un documento editable:
     - `.docx` (Word)
     - `.odt` (OpenDocument Text)

---

## 🧰 Requisitos

### 1. Software

- **Python 3.10+** (recomendado)
- **LibreOffice** instalado en tu equipo  
  - En Windows, normalmente en:  
    `C:\Program Files\LibreOffice\program\soffice.exe`

### 2. Librerías de Python

Se instalan fácilmente con `pip`:

```bash
pip install flask
pip install PyPDF2
pip install pillow
````

También puedes usar el archivo `requirements.txt` (ver más abajo).

---

## 📁 Estructura del proyecto

Ejemplo de estructura (simplificada):

```txt
easy-pdf/
├─ app.py
├─ requirements.txt
├─ uploads/        # Archivos subidos (temporales)
├─ outputs/        # Resultados generados (PDF/ZIP/DOCX/ODT)
├─ templates/
│  └─ index.html   # Interfaz principal
└─ static/
   ├─ estilo.css         # Estilos
   ├─ comportamiento.js  # Comportamiento front
   └─ img/
      └─ logo.png        # Logo de Easy PDF | Pierodev
```

### 📂 ¿Para qué sirven `uploads/` y `outputs/`?

* `uploads/`

  * Es la carpeta donde el servidor **guarda temporalmente** los archivos que subes desde el navegador.
  * Ejemplos:

    * El PDF que quieres separar.
    * El DOCX/ODT que quieres convertir a PDF.
    * El PDF que quieres pasar a Word/ODT.
    * Las imágenes que quieres unir en un PDF.
  * El flujo es:

    1. El archivo se guarda en `uploads/` con un nombre interno (incluye un `uuid`).
    2. El servidor lo procesa (lee, convierte, etc.).
    3. Al final, en un bloque `finally`, se borra el archivo temporal.
  * Por eso es normal que `uploads/` se quede **vacía casi siempre**, pero **tiene que existir** para que `file.save(...)` no falle.

* `outputs/`

  * Aquí se guardan los **resultados finales**:

    * PDFs unidos.
    * ZIP con las páginas separadas.
    * PDFs generados desde DOC/DOCX/ODT.
    * PDFs generados desde imágenes.
    * DOCX/ODT generados desde PDF.
  * Estos archivos **no se borran automáticamente**, para que tú puedas revisarlos si quieres directamente en la carpeta.
  * El nombre interno suele incluir un `uuid` (ej: `unido_XXXXX.pdf`), aunque el nombre que se descarga en el navegador sea más amigable (`unido.pdf`, `documento_convertido.docx`, etc.).

### 🧾 Sugerencia para `.gitignore`

Si no quieres subir archivos generados a GitHub, puedes añadir un `.gitignore` como:

```gitignore
uploads/
outputs/
venv/
*.pyc
__pycache__/
```

Y si quieres que las carpetas existan en el repo pero vacías, puedes añadir un archivo vacío `.gitkeep` dentro de `uploads/` y `outputs/`.

---

## 📦 Instalación (Windows)

1. **Clonar el repositorio**

```bash
git clone https://github.com/TU-USUARIO/TU-REPO.git
cd TU-REPO
```

*(Sustituye `TU-USUARIO` y `TU-REPO` por los reales de tu GitHub.)*

2. **Crear y activar un entorno virtual (recomendado)**

```bash
python -m venv venv
venv\Scripts\activate
```

3. **Crear `requirements.txt` (si no existe) e instalar dependencias**

Contenido sugerido de `requirements.txt`:

```txt
Flask>=3.0,<4
PyPDF2>=3.0,<4
Pillow>=10.0,<11
```

Instalar:

```bash
pip install -r requirements.txt
```

O, si prefieres, instalar directamente:

```bash
pip install flask PyPDF2 pillow
```

4. **Comprobar / ajustar la ruta de LibreOffice**

En `app.py` hay esta línea:

```python
SOFFICE_CMD = r"C:\Program Files\LibreOffice\program\soffice.exe"
```

Asegúrate de que esa ruta es válida en tu equipo:

* Si LibreOffice está en otra carpeta, cambia la ruta.
* Ejemplo si estuviera en 32 bits:

  ```python
  SOFFICE_CMD = r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"
  ```

---

## ▶️ Cómo ejecutar la aplicación

Con el entorno activado y las dependencias instaladas:

```bash
python app.py
```

Verás algo como:

```txt
 * Running on http://127.0.0.1:5000 (Press CTRL+C to quit)
```

Abre tu navegador y entra a:

👉 `http://127.0.0.1:5000`

Desde ahí podrás usar todas las herramientas de Easy PDF.

---

## 🖱️ Uso de cada herramienta

En la página principal encontrarás varias tarjetas:

* **Unir PDF**

  * Botón: `Unir PDF`
  * Sube varios PDFs → descarga un único `unido.pdf`.

* **Separar PDF**

  * Botón: `Separar PDF`
  * Sube un PDF → descarga un `paginas_separadas.zip` con un PDF por página.

* **Word / ODT a PDF**

  * Botón: `Convertir a PDF`
  * Sube un `.doc`, `.docx` o `.odt` → descarga `documento_convertido.pdf`.

* **Extraer páginas**

  * Botón: `Extraer páginas`
  * Sube un PDF.
  * Indica el rango en el campo de texto (por ejemplo `1-3,5,8-10`).
  * Descarga un PDF con solo esas páginas.

* **Imágenes a PDF**

  * Botón: `Imágenes a PDF`
  * Sube una o varias imágenes (`.jpg`, `.jpeg`, `.png`).
  * Descarga `imagenes_a_pdf.pdf`.

* **PDF a Word / ODT**

  * Botón: `Convertir PDF`
  * Sube un PDF.
  * Elige el formato de salida:

    * `Word (.docx)`
    * `ODT (.odt)`
  * Descarga `documento_convertido.docx` o `documento_convertido.odt`.

---

## 🧪 Notas y problemas comunes

### 1. Error: `Falta la librería Pillow...`

Mensaje:

> `Falta la librería Pillow. Instálala con: pip install pillow`

Solución:

```bash
pip install pillow
```

### 2. Error con LibreOffice / `soffice`

Si ves errores del tipo:

> `Error al convertir con LibreOffice ...`

Comprueba:

* Que **LibreOffice esté instalado**.
* Que la ruta de `SOFFICE_CMD` en `app.py` sea correcta.
* Que tu usuario tenga permisos para escribir en la carpeta `outputs/`.

### 3. No veo nada en `uploads/`

Es normal.
Los archivos subidos se guardan ahí **solo mientras se procesan** y luego se borran.
La carpeta puede estar vacía y la app seguirá funcionando correctamente.

---

## 📜 Licencia

Puedes elegir la licencia que prefieras.
Por ejemplo, si quieres que cualquiera lo use y modifique sin problemas, puedes usar [MIT](https://opensource.org/licenses/MIT) y poner algo así:

```txt
MIT License

Copyright (c) 2025 TU NOMBRE

Permission is hereby granted, free of charge, to any person obtaining a copy
...
```

*(no olvides cambiar TU NOMBRE).*

---

## ✍️ Autor

Proyecto creado por **Pierodev** como ejercicio práctico de:

> “Conversión y adaptación de documentos para el intercambio de información”
