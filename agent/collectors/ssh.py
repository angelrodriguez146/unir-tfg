# agent/collectors/ssh.py

# Agente inteligente para hardening gradual en servidores Linux
# Trabajo Fin de Grado - Grado en Ingeniería Informática, UNIR
# Autor: Ángel Rodríguez Delgado
# Licencia: MIT

"""
Recoge directivas de la configuración de SSH con sshd -T, sin modificarla.
"""

import shutil
import subprocess
from pathlib import Path

# Pruebo esta ruta si el ejecutable no aparece en el PATH.
_SSHD_FALLBACK = "/usr/sbin/sshd"

# Solo guardo las directivas de esta lista provisional. La revisaré cuando
# cierre el catálogo y sepa qué datos necesita cada comprobación.
_KEYS = {
    "port", "listenaddress", "permitrootlogin", "passwordauthentication",
    "permitemptypasswords", "maxauthtries", "logingracetime", "x11forwarding",
    "hostbasedauthentication", "ignorerhosts", "usepam", "loglevel",
    "clientaliveinterval", "clientalivecountmax", "maxstartups", "maxsessions",
    "banner", "allowtcpforwarding", "ciphers", "macs", "kexalgorithms"
}

# Estas directivas pueden aparecer en varias líneas. Las guardo como listas
# para que un valor posterior no sustituya al anterior.
_MULTI_VALUED = {"port", "listenaddress"}


def _find_sshd() -> str | None:
    """
    Devuelve la ruta de sshd o None si no encuentro el ejecutable.
    """
    path = shutil.which("sshd")

    if path:
        return path
    # end if

    # Si /usr/sbin no está en el PATH, sshd aún puede estar en su ruta habitual.
    if Path(_SSHD_FALLBACK).exists():
        return _SSHD_FALLBACK
    # end if

    return None
# end def


def _parse(output: str) -> dict:
    """
    Filtra la salida de sshd -T según la lista _KEYS.

    Parámetros:
        output (str): salida estándar de sshd -T.

    Devuelve:
        dict: directivas seleccionadas. port y listenaddress se guardan
        como listas; las demás conservan su valor como texto.
    """
    effective = {}

    for line in output.splitlines():
        # Separo solo el nombre de la directiva. Así conservo entero el valor
        # si contiene espacios; por ejemplo, "maxstartups 10:30:100" produce
        # la clave "maxstartups" y el valor "10:30:100".
        parts = line.strip().split(None, 1)

        if len(parts) != 2:
            continue
        # end if

        (key, value) = parts

        if key not in _KEYS:
            continue
        # end if

        if key in _MULTI_VALUED:
            effective.setdefault(key, []).append(value)
        else:
            effective[key] = value
        # end if
    # end for

    return effective
# end def


def collect() -> dict:
    """
    Ejecuta sshd -T y recoge las directivas seleccionadas.

    Devuelve:
        dict: effective_available indica si la recogida se ha completado.
        Si falla, effective queda vacío y error contiene el mensaje.
        returncode solo se incluye si el comando llega a terminar.
    """
    sshd = _find_sshd()

    if not sshd:
        return {"effective_available": False, "error": "Command not found: sshd", "effective": {}}
    # end if

    try:
        # Uso -T para consultar la configuración que calcula sshd.
        # Leo el código de salida para distinguir una consulta válida de un fallo.
        cmd = [sshd, "-T"]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=5, check=False)
    except subprocess.TimeoutExpired:
        return {"effective_available": False, "error": "Timeout running sshd -T", "effective": {}}
    # end try/except

    # Si sshd termina con error, guardo el diagnóstico y no uso su salida
    # como evidencia de la configuración efectiva.
    if result.returncode == 0:
        effective = _parse(result.stdout)
    else:
        effective = {}
    # end if

    return {"effective_available": result.returncode == 0, "returncode": result.returncode, "error": result.stderr.strip(), "effective": effective}
# end def
