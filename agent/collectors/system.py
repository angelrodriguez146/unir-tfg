# agent/collectors/system.py

# Agente inteligente para hardening gradual en servidores Linux
# Trabajo Fin de Grado - Grado en Ingeniería Informática, UNIR
# Autor: Ángel Rodríguez Delgado
# Licencia: MIT

import platform
import socket
from pathlib import Path

def _read_os_release() -> dict:
    path = Path("/etc/os-release")
    data = {}

    if not path.exists():
        return data
    # end if
    
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" not in line or line.startswith("#"):
            continue

        key, value = line.split("=", 1)
        data[key] = value.strip().strip('"')
    # end for
        
    return data
# end def

def collect() -> dict:
    return {
        "hostname": socket.gethostname(),
        "fqdn": socket.getfqdn(),
        "os_release": _read_os_release(),
        "kernel": platform.release(),
        "architecture": platform.machine(),
        "python_version": platform.python_version(),
    }
# end def
