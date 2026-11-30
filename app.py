import os
from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from datetime import datetime

# Importamos nuestros módulos independientes
from converter import converter_bp
from cloud import cloud_bp

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_FILES_PATH = os.path.join(BASE_DIR, 'files')
ENV_PATH = os.path.join(BASE_DIR, '.env')

# Leemos la lista de usuarios permitidos desde la variable de entorno
load_dotenv(ENV_PATH)
allowed_usernames = os.getenv('ALLOWED_USERS', 'admin').split(',')

app.secret_key = os.getenv('SECRET_KEY')

USERS = {}
for username in allowed_usernames:
    username = username.strip()
    # Buscamos dinámicamente la contraseña correspondiente en las variables de entorno
    # (ej. si el usuario es 'admin', busca la variable ADMIN_PASSWORD)
    pass_env_key = f"{username.upper()}_PASSWORD"
    raw_password = os.getenv(pass_env_key)
    
    USERS[username] = generate_password_hash(raw_password)

# Inicializar carpetas físicas de usuarios
os.makedirs(ROOT_FILES_PATH, exist_ok=True)
for user in USERS.keys():
    os.makedirs(os.path.join(ROOT_FILES_PATH, user), exist_ok=True)

# Registrar los Blueprints en la aplicación principal
app.register_blueprint(converter_bp)
app.register_blueprint(cloud_bp)


# --- GESTIÓN DE AUTENTICACIÓN (Login / Logout) ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username in USERS and check_password_hash(USERS[username], password):
            session['user'] = username
            return redirect(url_for('cloud.cloud_explorer'))
        else:
            return render_template('auth/login.html', error="Usuario o contraseña incorrectos.")
            
    return render_template('auth/login.html')


@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))


@app.route('/')
def index():
    return render_template('index.html')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
