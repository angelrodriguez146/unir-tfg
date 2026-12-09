# agent/collectors/ports.py

# Agente inteligente para hardening gradual en servidores Linux
# Trabajo Fin de Grado - Grado en Ingeniería Informática, UNIR
# Autor: Ángel Rodríguez Delgado
# Licencia: MIT

"""
Recoge con ss los sockets TCP y UDP en escucha.
No filtro las direcciones: el motor de reglas decide si cuentan como exposición.
"""

import re
import shutil
import subprocess

# De un fragmento como users:(("sshd",pid=123,fd=3)) saco "sshd" y 123.
# El primer grupo captura el nombre entre comillas y el segundo, los dígitos
# del PID. No compruebo el resto del fragmento porque no guardo el descriptor fd.
_PROCESS_RE = re.compile(r'\("([^"]+)",pid=(\d+)')


def _split_address(value: str) -> tuple:
    """
    Separa la dirección local y el puerto, y quita los corchetes de IPv6.
    """
    # Separo por el último ':' para no cortar una dirección IPv6.
    # Por ejemplo, [::1]:22 queda como dirección ::1 y puerto 22.
    (address, _, port) = value.rpartition(":")
    return (address.strip("[]"), port)
# end def


def _parse_line(line: str) -> dict | None:
    """
    Convierte una línea de ss en una entrada de listening.

    Devuelve:
        dict | None: devuelve None si faltan columnas obligatorias.
        Si ss no muestra el proceso, process y pid quedan a None.
    """
    # Separo las seis columnas fijas y dejo el resto junto: la información
    # de procesos es opcional y puede contener espacios.
    fields = line.split(None, 6)

    if len(fields) < 6:
        return None
    # end if

    # Las colas y el extremo remoto no se guardan en el inventario.
    (netid, state, _recv_q, _send_q, local, _peer) = fields[:6]
    if len(fields) > 6:
        process = fields[6]
    else:
        process = ""
    # end if
    (address, port) = _split_address(local)

    # Guardo la primera pareja de nombre y PID que encuentre. Si no aparece,
    # mantengo el socket en el inventario con process y pid a None.
    match = _PROCESS_RE.search(process)

    if port.isdigit():
        port_number = int(port)
    else:
        port_number = None
    # end if

    if match:
        process_name = match.group(1)
        pid = int(match.group(2))
    else:
        process_name = None
        pid = None
    # end if

    return {"protocol": netid, "state": state, "address": address, "port": port_number, "process": process_name, "pid": pid}
# end def


def collect() -> dict:
    """
    Ejecuta ss y convierte su salida en una lista de sockets.

    Devuelve:
        dict: available indica si ss ha terminado correctamente y listening
        contiene las entradas leídas. Si ss no existe o agota el tiempo,
        available es False, listening queda vacía y no se incluye returncode.
    """
    if not shutil.which("ss"):
        return {"available": False, "error": "Command not found: ss", "listening": []}
    # end if

    try:
        # Pido TCP y UDP en escucha, sin cabecera y con direcciones y puertos
        # numéricos. Con -p incluyo el proceso cuando ss puede mostrarlo.
        cmd = ["ss","-H","-tulnp"]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=5, check=False)
    except subprocess.TimeoutExpired:
        return {"available": False, "error": "Timeout running ss", "listening": []}
    # end try/except

    listening = []

    for line in result.stdout.splitlines():
        entry = _parse_line(line)

        if entry:
            listening.append(entry)
        # end if
    # end for

    return {"available": result.returncode == 0, "returncode": result.returncode, "error": result.stderr.strip(), "listening": listening}
# end def
