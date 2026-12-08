# CloudSuite

**CloudSuite** es una plataforma web autoalojada (*self-hosted*) desarrollada en Python y Flask para uso personal o de un grupo reducido de usuarios, orientada al almacenamiento privado, intercambio de recursos, conversión de formatos y gestión de documentos PDF.

El proyecto nació originalmente como **El Baúl de la UCO**, un repositorio web sencillo pensado para compartir apuntes, libros y material académico de Ingeniería Informática en la Universidad de Córdoba (UCO). Con el tiempo, evolucionó desde una aplicación básica de descarga de archivos hacia una suite completa desplegada en infraestructura propia, integrando administración de sistemas Linux, servidor web en producción, procesamiento multimedia, DNS dinámico, HTTPS y automatización de red.

---

## Historia y evolución del proyecto

1. **Fase 1 — El Baúl de la UCO (Origen):**
   El proyecto comenzó como un portal minimalista desarrollado en Flask para listar y descargar archivos organizados en carpetas (`files/`). El foco inicial estuvo en ofrecer un acceso directo y ligero a recursos académicos sin depender de plataformas externas.
2. **Fase 2 — Transición a CloudSuite y rediseño de interfaz:**
   La aplicación amplió su alcance para convertirse en una nube personal y herramienta de productividad multiusuario.
3. **Fase 3 — Despliegue en producción e ingeniería de sistemas:**
   Para llevar la aplicación fuera del entorno de desarrollo local, se configuró un servidor dedicado sobre **Debian** con **Apache 2.4** y **`mod_wsgi`**, publicando el servicio mediante **Duck DNS** (`cloudsuite.duckdns.org`) y **HTTPS con Let's Encrypt**. Esta etapa implicó resolver problemas reales de producción:
   - Aislamiento de entornos virtuales y evitar bloqueos con librerías nativas en C.
   - Estandarización de rutas absolutas y gestión estricta de permisos entre el usuario del sistema y el usuario del servidor web.
   - Integración de herramientas de sistema (`ffmpeg` y `ffprobe`) y compatibilidad en Python 3.13+ (`audioop-lts`) para habilitar capacidades de procesamiento multimedia desde el backend.
4. **Fase 4 — Automatización y monitorización de red:**
   Al operar sobre una conexión con IP dinámica y resolución mediante Duck DNS, se desarrolló un sistema de notificación automatizado mediante un **bot de Telegram** conectado a un grupo privado de administración. De este modo, incluso si por algun motivo fallase el DNS siempre se podría volver al servidor.

---

## Arquitectura y Stack Tecnológico

- **Backend:** Python (3.11+ / 3.13+, incluyendo `audioop-lts`) + Flask
- **Servidor Web, DNS y TLS:** Apache 2.4 con `mod_wsgi` sobre Debian Linux, Duck DNS (`cloudsuite.duckdns.org`) y Let's Encrypt
- **Procesamiento y Utilidades:** `ffmpeg` / `ffprobe`, manipulación de PDF y compresión dinámica en ZIP
- **Frontend:** HTML5, CSS3 y plantillas Jinja2 con diseño basado en cuadrícula de servicios
- **Automatización y Seguridad:** Scripts Bash integrados con la API de Telegram y configuración mediante variables de entorno (`.env` excluido de Git con `.env.example` como plantilla)

---

## Estructura del repositorio

```text
├── app.py              # Punto de entrada principal y configuración de la aplicación Flask
├── cloud.py            # Lógica del explorador de archivos, subcarpetas y gestión de almacenamiento
├── converter.py        # Motor de conversión de archivos y utilidades de procesamiento
├── endpoint.wsgi       # Archivo de entrada WSGI para la integración con Apache
├── requirements.txt    # Dependencias de Python del proyecto
├── .env.example        # Plantilla de variables de entorno necesarias para arrancar la app
├── templates/          # Plantillas HTML (portada, explorador, conversor y vistas base)
├── files/              # Directorio raíz de almacenamiento (vacío en el repositorio)
└── TODO.md             # Hoja de ruta y funcionalidades en desarrollo
```