# agent/collectors/ports.py

# Agente inteligente para hardening gradual en servidores Linux
# Trabajo Fin de Grado - Grado en Ingeniería Informática, UNIR
# Autor: Ángel Rodríguez Delgado
# Licencia: MIT

import shutil
import subprocess

def collect() -> dict:
    if not shutil.which("ss"):
        return {
            "available": False,
            "error": "Command not found: ss",
            "listening_ports_raw": "",
        }
    # end if
    
    result = subprocess.run(
        ["ss", "-tuln"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )

    return {
        "available": True,
        "returncode": result.returncode,
        "listening_ports_raw": result.stdout.strip(),
        "error": result.stderr.strip(),
        "note": "La columna de proceso puede requerir ejecución como root.",
    }
# end def
