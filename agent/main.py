#!/usr/bin/env python3

# Agente inteligente para hardening gradual en servidores Linux
# Trabajo Fin de Grado - Grado en Ingeniería Informática, UNIR
# Autor: Ángel Rodríguez Delgado
# Licencia: MIT

import json
from collectors import ports, ssh, system

def main() -> None:
    inventory = {
        "agent": {
            "name": "linux-hardening-agent",
            "version": "0.1.0",
            "mode": "read-only"
        },
        "data": {
            "system": system.collect(),
            "ssh": ssh.collect(),
            "ports": ports.collect()
        }
    }

    print(json.dumps(inventory, indent=2, ensure_ascii=False))
# end def

if __name__ == "__main__":
    main()
# end if
