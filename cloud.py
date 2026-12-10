import os
import shutil
import re
from flask import flash, Blueprint, render_template, request, redirect, url_for, session, abort, send_from_directory
from werkzeug.utils import secure_filename

# Creamos el Blueprint para el CloudVault
cloud_bp = Blueprint('cloud', __name__)

# Definimos la ruta raíz de los archivos (se configurará desde app.py o se toma por defecto)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_FILES_PATH = os.path.join(BASE_DIR, 'files')

PUBLIC_DIR_NAME = "public"

def get_safe_user_path(username, subpath):
    """
    Garantiza estrictamente que el usuario solo pueda navegar dentro 
    de su propia carpeta privada (files/username/).
    """
    user_root = os.path.join(ROOT_FILES_PATH, username)
    safe_subpath = subpath.lstrip('/')
    target_path = os.path.abspath(os.path.join(user_root, safe_subpath))
    
    if not target_path.startswith(os.path.abspath(user_root)):
        return None
        
    return target_path

def get_public_root():
    public_root = os.path.join(ROOT_FILES_PATH, PUBLIC_DIR_NAME)
    os.makedirs(public_root, exist_ok=True)
    return os.path.realpath(public_root)

# Funcion para que ordenar las carpetas y los archivos por orden alfabetico
def sort_key(item):
        name = item['name']
        match = re.match(r'^(\d+)', name)
        has_num = 0 if match else 1
        num_val = int(match.group(1)) if match else 0
        dir_order = 0 if item['is_dir'] else 1
        return (dir_order, has_num, num_val, name.lower())


@cloud_bp.route('/cloud/', defaults={'subpath': ''})
@cloud_bp.route('/cloud/<path:subpath>')
def cloud_explorer(subpath):
    """Explorador de archivos privado y aislado por usuario."""
    if 'user' not in session:
        return redirect(url_for('login')) # Apunta a la ruta de login
        
    current_user = session['user']
    target = get_safe_user_path(current_user, subpath)
    
    if not target or not os.path.exists(target):
        abort(404)
        
    if os.path.isfile(target):
        directory = os.path.dirname(target)
        file = os.path.basename(target)
        return send_from_directory(directory, file, as_attachment=True)
        
    items = []
    user_root = os.path.join(ROOT_FILES_PATH, current_user)
    
    for entry in os.listdir(target):
        if entry.startswith('.'):
            continue
            
        entry_path = os.path.join(target, entry)
        rel_path = os.path.relpath(entry_path, user_root)
        
        items.append({
            'name': entry,
            'is_dir': os.path.isdir(entry_path),
            'path': rel_path.replace('\\', '/')
        })

    items.sort(key=sort_key)

    return render_template('cloud/cloud.html', items=items, current_subpath=subpath, user=current_user)
        


@cloud_bp.route('/cloud/upload', defaults={'subpath': ''}, methods=['POST'])
@cloud_bp.route('/cloud/upload/<path:subpath>', methods=['POST'])
def cloud_upload(subpath):
    """Permite subir archivos de forma segura a la carpeta actual."""
    if 'user' not in session:
        return redirect(url_for('login'))
        
    current_user = session['user']
    target_dir = get_safe_user_path(current_user, subpath)
    
    if not target_dir or not os.path.exists(target_dir) or not os.path.isdir(target_dir):
        abort(400)
        
    if 'file' not in request.files:
        return redirect(url_for('cloud.cloud_explorer', subpath=subpath))
        
    file = request.files['file']
    if file.filename == '':
        return redirect(url_for('cloud.cloud_explorer', subpath=subpath))
        
    if file:
        filename = secure_filename(file.filename)
        file.save(os.path.join(target_dir, filename))
        
    return redirect(url_for('cloud.cloud_explorer', subpath=subpath))


@cloud_bp.route('/cloud/create_folder', defaults={'subpath': ''}, methods=['POST'])
@cloud_bp.route('/cloud/create_folder/<path:subpath>', methods=['POST'])
def create_folder(subpath):
    """Crea una nueva subcarpeta de forma segura."""
    if 'user' not in session:
        return redirect(url_for('auth.login'))
        
    current_user = session['user']
    target_dir = get_safe_user_path(current_user, subpath)
    
    if not target_dir or not os.path.exists(target_dir):
        abort(400)
        
    folder_name = request.form.get('folder_name')
    if folder_name:
        safe_name = secure_filename(folder_name)
        if safe_name:
            new_folder_path = os.path.join(target_dir, safe_name)
            os.makedirs(new_folder_path, exist_ok=True)
            
    return redirect(url_for('cloud.cloud_explorer', subpath=subpath))


@cloud_bp.route('/cloud/search')
def cloud_search():
    """Busca archivos o carpetas dentro del espacio del usuario."""
    if 'user' not in session:
        return redirect(url_for('auth.login'))
        
    current_user = session['user']
    query = request.args.get('q', '').strip().lower()
    user_root = os.path.join(ROOT_FILES_PATH, current_user)
    
    results = []
    if query:
        for root, dirs, files in os.walk(user_root):
            for name in dirs + files:
                if query in name.lower():
                    full_path = os.path.join(root, name)
                    rel_path = os.path.relpath(full_path, user_root)
                    results.append({
                        'name': name,
                        'is_dir': os.path.isdir(full_path),
                        'path': rel_path.replace('\\', '/')
                    })
                    
    return render_template('cloud/cloud.html', items=results, current_subpath="", search_query=query, user=current_user)


@cloud_bp.route('/delete', methods=['POST'])
def cloud_delete():
    """Elimina un archivo o carpeta dentro del espacio del usuario."""
    if 'user' not in session:
        return redirect(url_for('auth.login'))

    current_user = session['user']
    user_root = os.path.join(ROOT_FILES_PATH, current_user)

    rel_path = request.form.get('path', '').strip().lstrip('/')
    return_subpath = request.form.get('return_subpath', '').strip().lstrip('/')

    if not rel_path:
        flash("No se ha indicado ningún elemento para borrar.", "error")
        return redirect(url_for('cloud.cloud_explorer', subpath=return_subpath))

    base_real = os.path.realpath(user_root)
    target_real = os.path.realpath(os.path.join(base_real, rel_path))

    # Bloquea path traversal y evita borrar la carpeta raíz del usuario
    if target_real == base_real or not target_real.startswith(base_real + os.sep):
        flash("Ruta no válida.", "error")
        return redirect(url_for('cloud.cloud_explorer', subpath=return_subpath))

    if not os.path.exists(target_real):
        flash("El elemento ya no existe.", "error")
        return redirect(url_for('cloud.cloud_explorer', subpath=return_subpath))

    try:
        if os.path.isdir(target_real):
            shutil.rmtree(target_real)
            flash(f"Carpeta '{os.path.basename(target_real)}' eliminada.", "success")
        else:
            os.remove(target_real)
            flash(f"Archivo '{os.path.basename(target_real)}' eliminado.", "success")
    except Exception as e:
        flash(f"Error al borrar el elemento: {e}", "error")

    return redirect(url_for('cloud.cloud_explorer', subpath=return_subpath))


@cloud_bp.route('/public/', defaults={'subpath': ''})
@cloud_bp.route('/public/<path:subpath>')
def public_explorer(subpath):
    """Explora y descarga archivos públicos en modo solo lectura."""
    base_real = get_public_root()
    clean_subpath = subpath.strip().lstrip('/')
    target_real = os.path.realpath(os.path.join(base_real, clean_subpath))

    # Protección contra path traversal
    if target_real != base_real and not target_real.startswith(base_real + os.sep):
        abort(403)

    if not os.path.exists(target_real):
        abort(404)

    # Si apunta a un archivo, lo descarga directamente
    if os.path.isfile(target_real):
        directory = os.path.dirname(target_real)
        filename = os.path.basename(target_real)
        return send_from_directory(directory, filename, as_attachment=True)

    # Si es una carpeta, lista su contenido
    items = []
    for name in sorted(os.listdir(target_real)):
        # Opcional: ignorar archivos ocultos del sistema como .DS_Store
        if name.startswith('.'):
            continue
        full_path = os.path.join(target_real, name)
        rel_path = os.path.relpath(full_path, base_real).replace('\\', '/')
        items.append({
            'name': name,
            'is_dir': os.path.isdir(full_path),
            'path': rel_path
        })

    # Ordenar carpetas primero y luego archivos alfabéticamente
    items.sort(key=lambda x: (not x['is_dir'], x['name'].lower()))

    return render_template(
        'cloud/public_cloud.html',
        items=items,
        current_subpath=clean_subpath
    )
