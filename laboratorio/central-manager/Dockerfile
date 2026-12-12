# Uso Debian 12 como sistema de referencia para el servidor central.
FROM debian:12

# Configuro Python para que sus mensajes salgan sin esperar a que se vacíe el búfer.
ENV LANG=C.UTF-8 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:${PATH}"

# Instalo Python para el backend y herramientas para consultar SQLite y los procesos.
RUN apt-get update
RUN apt-get install -y --no-install-recommends ca-certificates python3 python3-venv sqlite3 procps 
RUN rm -rf /var/lib/apt/lists/*

# Instalo FastAPI y Uvicorn en un entorno virtual separado del Python del sistema.
RUN python3 -m venv /opt/venv 
RUN /opt/venv/bin/python -m pip install --no-cache-dir fastapi uvicorn

# Trabajo desde el directorio donde se monta el código del backend.
WORKDIR /opt/backend

# Uvicorn carga la aplicación a través del objeto app desde el backend montado en /opt/backend.
CMD ["/opt/venv/bin/python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
