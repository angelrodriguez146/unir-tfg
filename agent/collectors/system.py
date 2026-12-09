# agent/collectors/system.py

# Agente inteligente para hardening gradual en servidores Linux
# Trabajo Fin de Grado - Grado en Ingeniería Informática, UNIR
# Autor: Ángel Rodríguez Delgado
# Licencia: MIT

"""
Recoge datos de identificación del sistema y del entorno de Python.
"""

import platform
import socket
from pathlib import Path


def _read_os_release() -> dict:
    """
    Lee los pares clave-valor de /etc/os-release.

    Devuelve:
        dict: datos de la distribución. Si no existe el fichero, devuelve
        un diccionario vacío y el colector puede recoger el resto de datos.
    """
    path = Path("/etc/os-release")
    data = {}

    if not path.exists():
        return data
    # end if

    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        # Ignoro los comentarios y las líneas que no contienen una asignación.
        if "=" not in line or line.startswith("#"):
            continue
        # end if

        # Corto por el primer '=' para conservar cualquier otro que forme
        # parte del valor. Quito las comillas dobles de los extremos para que
        # PRETTY_NAME="Debian GNU/Linux 12 (bookworm)" quede como texto limpio.
        (key, value) = line.split("=", 1)
        data[key] = value.strip().strip('"')
    # end for

    return data
# end def


def collect() -> dict:
    """
    Recoge el nombre del equipo y los datos del sistema y de Python.

    Devuelve:
        dict: hostname, FQDN, distribución, kernel, arquitectura y versión
        de Python. El nombre del equipo se recoge como dato del inventario.
    """
    return {
        # Guardo tanto el nombre local como el nombre completo que devuelve socket.
        "hostname": socket.gethostname(),
        "fqdn": socket.getfqdn(),
        # La distribución y la versión del kernel son datos distintos.
        "os_release": _read_os_release(),
        "kernel": platform.release(),
        "architecture": platform.machine(),
        "python_version": platform.python_version()
    }
# end def
