import os
import io
from flask import Blueprint, render_template, request, send_file
from PIL import Image
from pypdf import PdfReader
import fitz  # PyMuPDF para PDF a imagen
from werkzeug.utils import secure_filename
from pydub import AudioSegment
import tempfile
import yt_dlp
import markdown
from weasyprint import HTML

converter_bp = Blueprint('converter', __name__)

# ==========================================
# 0. ÍNDICE / PANEL DE HERRAMIENTAS (PÚBLICO)
# ==========================================
@converter_bp.route('/converter', methods=['GET'])
def converter_index():
    """Panel principal con el índice de herramientas disponibles."""
    return render_template('converter/converter.html')


# ==========================================
# 1. CONVERSOR DE IMÁGENES Y GENERACIÓN DE PDF
# ==========================================
@converter_bp.route('/tools/convert-image', methods=['GET', 'POST'])
def tool_image_converter():
    """Convierte imágenes entre PNG, JPG, WebP o las empaqueta en un PDF."""
    if request.method == 'POST':
        if 'file' not in request.files:
            return render_template('converter/converter.html', error="No se ha seleccionado ningún archivo.")
            
        file = request.files['file']
        target_format = request.form.get('target_format', 'jpeg').lower()
        
        if file.filename == '':
            return render_template('converter/converter.html', error="Nombre de archivo inválido.")
            
        try:
            # Caso especial: Imagen a PDF
            if target_format == 'pdf':
                img = Image.open(file.stream)
                if img.mode in ('RGBA', 'P'):
                    img = img.convert('RGB')
                    
                output = io.BytesIO()
                img.save(output, format='PDF')
                output.seek(0)
                
                base_name = os.path.splitext(secure_filename(file.filename))[0]
                return send_file(
                    output,
                    as_attachment=True,
                    download_name=f"{base_name}.pdf",
                    mimetype='application/pdf'
                )

            # Conversión estándar de imagen (PNG, JPG, WebP)
            img = Image.open(file.stream)
            if target_format in ['jpg', 'jpeg'] and img.mode in ('RGBA', 'P'):
                img = img.convert('RGB')
                
            output = io.BytesIO()
            save_format = 'JPEG' if target_format == 'jpg' else target_format.upper()
            img.save(output, format=save_format)
            output.seek(0)
            
            base_name = os.path.splitext(secure_filename(file.filename))[0]
            out_filename = f"{base_name}.{target_format}"
            
            mime_types = {
                'jpg': 'image/jpeg', 'jpeg': 'image/jpeg',
                'png': 'image/png', 'webp': 'image/webp'
            }
            
            return send_file(
                output,
                as_attachment=True,
                download_name=out_filename,
                mimetype=mime_types.get(target_format, 'application/octet-stream')
            )
        except Exception as e:
            return render_template('converter/converter.html', error=f"Error al procesar el archivo: {str(e)}")
            
    return render_template('converter/converter.html')


# ==========================================
# 2. EXTRACCIÓN DE TEXTO DESDE PDF
# ==========================================
@converter_bp.route('/tools/pdf-to-text', methods=['GET', 'POST'])
def tool_pdf_to_text():
    """Extrae todo el contenido de texto plano de un archivo PDF."""
    if request.method == 'POST':
        if 'file' not in request.files:
            return render_template('converter/pdf_to_text.html', error="No se ha seleccionado ningún archivo.")
            
        file = request.files['file']
        if file.filename == '':
            return render_template('converter/pdf_to_text.html', error="Nombre de archivo inválido.")
            
        try:
            reader = PdfReader(file.stream)
            extracted_text = ""
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    extracted_text += text + "\n--- [Fin de página] ---\n\n"
                    
            output = io.BytesIO(extracted_text.encode('utf-8'))
            output.seek(0)
            
            base_name = os.path.splitext(secure_filename(file.filename))[0]
            return send_file(
                output,
                as_attachment=True,
                download_name=f"{base_name}_texto.txt",
                mimetype='text/plain'
            )
        except Exception as e:
            return render_template('converter/pdf_to_text.html', error=f"Error al leer el PDF: {str(e)}")
            
    return render_template('converter/pdf_to_text.html')


# ==========================================
# 3. CONVERSIÓN DE PDF A IMAGEN
# ==========================================
@converter_bp.route('/tools/pdf-to-image', methods=['GET', 'POST'])
def tool_pdf_to_image():
    """Convierte la primera página de un PDF a imagen (PNG/JPG)."""
    if request.method == 'POST':
        if 'file' not in request.files:
            return render_template('converter/pdf_to_image.html', error="No se ha seleccionado ningún archivo.")
            
        file = request.files['file']
        target_format = request.form.get('target_format', 'png').lower()
        
        if file.filename == '':
            return render_template('converter/pdf_to_image.html', error="Nombre de archivo inválido.")
            
        try:
            doc = fitz.open(stream=file.read(), filetype="pdf")
            if len(doc) == 0:
                return render_template('converter/pdf_to_image.html', error="El PDF no contiene páginas.")
                
            page = doc[0]
            pix = page.get_pixmap(dpi=150)
            
            output = io.BytesIO()
            if target_format in ['jpg', 'jpeg']:
                img_data = pix.tobytes("jpeg")
            else:
                img_data = pix.tobytes("png")
                
            output.write(img_data)
            output.seek(0)
            
            base_name = os.path.splitext(secure_filename(file.filename))[0]
            out_ext = 'jpg' if target_format in ['jpg', 'jpeg'] else 'png'
            mimetype = 'image/jpeg' if out_ext == 'jpg' else 'image/png'
            
            return send_file(
                output,
                as_attachment=True,
                download_name=f"{base_name}_pagina1.{out_ext}",
                mimetype=mimetype
            )
        except Exception as e:
            return render_template('converter/pdf_to_image.html', error=f"Error al procesar el PDF: {str(e)}")
            
    return render_template('converter/pdf_to_image.html')

# ==========================================
# 4. CONVERSOR DE AUDIO A MP3
# ==========================================
@converter_bp.route('/tools/audio-to-mp3', methods=['GET', 'POST'])
def tool_audio_to_mp3():
    """Convierte diferentes formatos de audio (WAV, OGG, FLAC, etc.) a MP3."""
    if request.method == 'POST':
        if 'file' not in request.files:
            return render_template('converter/converter.html', error="No se ha seleccionado ningún archivo de audio.")
            
        file = request.files['file']
        if file.filename == '':
            return render_template('converter/converter.html', error="Nombre de archivo inválido.")
            
        try:
            # Detectar formato según la extensión o dejar que pydub lo infiera
            filename_lower = file.filename.lower()
            ext = filename_lower.split('.')[-1]
            
            # Cargar el audio desde el stream en memoria
            audio = AudioSegment.from_file(file.stream, format=ext)
            
            # Exportar a MP3 en memoria usando BytesIO
            output = io.BytesIO()
            audio.export(output, format="mp3")
            output.seek(0)
            
            base_name = os.path.splitext(secure_filename(file.filename))[0]
            
            return send_file(
                output,
                as_attachment=True,
                download_name=f"{base_name}.mp3",
                mimetype='audio/mpeg'
            )
        except Exception as e:
            return render_template('converter/converter.html', error=f"Error al procesar el audio: {str(e)}")
            
    return render_template('converter/converter.html')


# ==========================================
# 5. DESCARGADOR DE ENLACES (VÍDEO / M4A)
# ==========================================
@converter_bp.route('/tools/download-link', methods=['GET', 'POST'])
def tool_download_link():
    """Descarga contenido multimedia de enlaces (YouTube, etc.) en formato Vídeo o M4A."""
    if request.method == 'POST':
        url = request.form.get('url', '').strip()
        media_type = request.form.get('media_type', 'm4a').lower() # 'video' o 'm4a'
        
        if not url:
            return render_template('converter/converter.html', error="Por favor, introduce un enlace válido.")
            
        try:
            # Creamos un directorio temporal seguro para procesar la descarga
            with tempfile.TemporaryDirectory() as tmpdir:
                ydl_opts = {
                    'outtmpl': os.path.join(tmpdir, '%(title)s.%(ext)s'),
                    'restrictfilenames': True,
                    # Simular un navegador real para evitar bloqueos (como en TikTok)
                    'http_headers': {
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
                        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
                        'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
                    },
                }
                
                if media_type == 'm4a':
                    ydl_opts.update({
                        'format': 'bestaudio[ext=m4a]/bestaudio/best',
                        'postprocessors': [{
                            'key': 'FFmpegExtractAudio',
                            'preferredcodec': 'm4a',
                        }],
                    })
                else:
                    # Formato de vídeo óptimo compatible con navegador (mp4)
                    ydl_opts.update({
                        'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
                    })

                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=True)
                    filename = ydl.prepare_filename(info)
                    
                    if media_type == 'm4a':
                        filename = os.path.splitext(filename)[0] + '.m4a'

                    # Leemos el archivo generado a memoria para enviarlo como respuesta y limpiar el temporal
                    with open(filename, 'rb') as f:
                        file_data = io.BytesIO(f.read())
                        file_data.seek(0)
                        
                    out_basename = os.path.basename(filename)
                    mimetype = 'audio/mp4' if media_type == 'm4a' else 'video/mp4'

                    return send_file(
                        file_data,
                        as_attachment=True,
                        download_name=out_basename,
                        mimetype=mimetype
                    )
                    
        except Exception as e:
            return render_template('converter/converter.html', error=f"Error al procesar el enlace (comprueba que sea correcto): {str(e)}")
            
    return render_template('converter/converter.html')

# ==========================================
# 6. CONVERSOR MARKDOWN (.MD) A PDF
# ==========================================
@converter_bp.route('/tools/md-to-pdf', methods=['POST'])
def tool_md_to_pdf():
    """Convierte un archivo .md a un documento PDF con estilos limpios."""
    file = request.files.get('file')
    
    if not file or not file.filename.lower().endswith(('.md', '.markdown')):
        return render_template('converter/converter.html', error="Por favor, sube un archivo Markdown (.md) válido.")

    try:
        md_text = file.read().decode('utf-8')
        
        # Convertimos Markdown a HTML con soporte para tablas y bloques de código
        html_body = markdown.markdown(
            md_text, 
            extensions=['tables', 'fenced_code', 'nl2br']
        )

        # Envolvemos el HTML con un CSS minimalista para que el PDF luzca profesional
        styled_html = f"""
        <!DOCTYPE html>
        <html lang="es">
        <head>
            <meta charset="UTF-8">
            <style>
                @page {{ margin: 2cm; }}
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
                    line-height: 1.6;
                    color: #1e293b;
                    font-size: 11pt;
                }}
                h1, h2, h3 {{ color: #0f172a; margin-top: 1.4em; margin-bottom: 0.5em; }}
                h1 {{ border-bottom: 2px solid #e2e8f0; padding-bottom: 0.3em; }}
                code {{
                    background-color: #f1f5f9;
                    padding: 0.15em 0.4em;
                    border-radius: 4px;
                    font-family: monospace;
                    font-size: 0.9em;
                }}
                pre {{
                    background-color: #0f172a;
                    color: #f8fafc;
                    padding: 1em;
                    border-radius: 8px;
                    overflow-x: auto;
                }}
                pre code {{ background: none; color: inherit; padding: 0; }}
                table {{
                    width: 100%;
                    border-collapse: collapse;
                    margin: 1.2em 0;
                }}
                th, td {{
                    border: 1px solid #cbd5e1;
                    padding: 0.6em;
                    text-align: left;
                }}
                th {{ background-color: #f8fafc; font-weight: bold; }}
                blockquote {{
                    border-left: 4px solid #94a3b8;
                    margin: 1em 0;
                    padding-left: 1em;
                    color: #475569;
                }}
            </style>
        </head>
        <body>
            {html_body}
        </body>
        </html>
        """

        pdf_buffer = io.BytesIO()
        HTML(string=styled_html).write_pdf(pdf_buffer)
        pdf_buffer.seek(0)

        base_name = os.path.splitext(file.filename)[0]
        return send_file(
            pdf_buffer,
            as_attachment=True,
            download_name=f"{base_name}.pdf",
            mimetype='application/pdf'
        )

    except Exception as e:
        return render_template('converter/converter.html', error=f"Error al convertir Markdown a PDF: {str(e)}")
