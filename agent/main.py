#!/usr/bin/env python3
# agent/main.py
# Agente inteligente para hardening gradual en servidores Linux
# Trabajo Fin de Grado - Grado en Ingeniería Informática, UNIR
# Autor: Ángel Rodríguez Delgado
# Licencia: MIT

"""
Ejecuta los colectores y muestra o envía el inventario en JSON.
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

from collectors import ports, ssh, system


# Uso los mismos nombres en --collect, en el menú y en el JSON.
# Cada entrada asocia el nombre con su etiqueta y su función de recogida.
_COLLECTORS = {
    "system": ("Sistema", system.collect),
    "ssh": ("Configuración SSH", ssh.collect),
    "ports": ("Puertos en escucha", ports.collect)
}


def _parse_args() -> argparse.Namespace:
    """
    Lee las opciones de la consola. Sin opciones se ejecutan todos los colectores.
    """
    parser = argparse.ArgumentParser(description="Recoge información del sistema en modo de solo lectura.")
    # Los modos de selección son locales. El envío siempre recoge todos
    # los bloques, así que no lo combino con --collect ni --interactive.
    modes = parser.add_mutually_exclusive_group()

    modes.add_argument("--collect", nargs="+", choices=tuple(_COLLECTORS), help="Ejecuta solo los colectores indicados.")
    modes.add_argument("--interactive", action="store_true", help="Muestra un menú para seleccionar un colector o ejecutarlos todos.")
    modes.add_argument("--send", metavar="URL", help="Recoge todos los bloques y envía el inventario al servicio central.")

    return parser.parse_args()
# end def


def _select_interactive() -> list[str]:
    """
    Muestra el menú de colectores.

    Devuelve:
        list[str]: un colector o todos si se elige 0 o se pulsa Enter.
    """
    names = list(_COLLECTORS)

    print("\n--- COLECTORES DISPONIBLES ---", file=sys.stderr)
    print("0. Todos (por defecto)", file=sys.stderr)

    for (number, name) in enumerate(names, start=1):
        (label, _collect) = _COLLECTORS[name]
        print(f"{number}. {label}", file=sys.stderr)
    # end for

    # input() devuelve texto: por ejemplo, busco "2" y obtengo "ssh".
    # Uso el mismo orden que al mostrar el menú para que coincidan los números.
    options = {str(number): name for (number, name) in enumerate(names, start=1)}

    while True:
        # El menú no forma parte del JSON.
        print("Selecciona una opción [0]: ", end="", file=sys.stderr, flush=True)
        option = input().strip()

        if option in ("", "0"):
            return names
        # end if

        if option in options:
            return [options[option]]
        # end if

        print("Opción no válida.", file=sys.stderr)
    # end while
# end def


def _collect_data(names: list[str]) -> dict:
    """
    Ejecuta los colectores seleccionados.

    Parámetros:
        names (list[str]): nombres de los colectores que se van a ejecutar.

    Devuelve:
        dict: resultados identificados por el nombre del colector.
    """
    data = {}

    # Si se pide ssh ports ssh, ejecuto ssh y luego ports, una sola vez.
    # Uso las claves del diccionario para quitar repetidos sin perder el orden.
    for name in dict.fromkeys(names):
        (_label, collect) = _COLLECTORS[name]
        data[name] = collect()
    # end for

    return data
# end def


def _send_inventory(base_url: str, inventory: dict) -> None:
    """
    Envía una recogida completa al servicio central.

    Parámetros:
        base_url (str): URL base del servicio central, sin la ruta de la API.
        inventory (dict): inventario con los bloques agent y data.

    Flujo de ejecución:
        Genero un identificador de recogida y una fecha en UTC.
        Envío el inventario y muestro la respuesta del servicio central.
    """
    payload = {
        "collection_id": str(uuid4()),
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "inventory": inventory
    }

    try:
        url = f"{base_url.rstrip('/')}/api/v1/inventories"
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        request = Request(url, data=body, headers=headers, method="POST")

        with urlopen(request, timeout=10) as response:
            print(response.read().decode("utf-8"))
        # end with
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        print(f"El servicio central ha respondido HTTP {error.code}: {detail}", file=sys.stderr)
        raise SystemExit(1) from None
    except (URLError, TimeoutError, ValueError) as error:
        print(f"No se ha podido completar el envío: {error}", file=sys.stderr)
        raise SystemExit(1) from None
    # end try/except
# end def


def main() -> None:
    """
    Recoge el inventario y lo muestra o lo envía al servicio central.
    """
    args = _parse_args()

    if args.interactive:
        try:
            names = _select_interactive()
        except (EOFError, KeyboardInterrupt):
            print("\nSelección cancelada.", file=sys.stderr)
            raise SystemExit(1) from None
        # end try/except
    elif args.collect is not None:
        names = args.collect
    else:
        names = list(_COLLECTORS)
    # end if

    result = {
        "agent": {
            "name": "linux-hardening-agent",
            "version": "0.1.0",
            "mode": "read-only"
        },
        "data": _collect_data(names)
    }

    if args.send is not None:
        _send_inventory(args.send, result)
        return
    # end if

    # Dejo solo el JSON en la salida estándar para poder leerlo desde otro
    # programa. El menú y los mensajes de selección van por stderr.
    print(json.dumps(result, indent=2, ensure_ascii=False))
# end def


if __name__ == "__main__":
    main()
# end if
