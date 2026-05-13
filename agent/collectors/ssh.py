# agent/collectors/ssh.py

# Agente inteligente para hardening gradual en servidores Linux
# Trabajo Fin de Grado - Grado en Ingeniería Informática, UNIR
# Autor: Ángel Rodríguez Delgado
# Licencia: MIT

def collect() -> dict:
    return {
        "effective_available": True,
        "permitrootlogin": "no",
        "passwordauthentication": "yes",
        "maxauthtries": "6"
    }
# end def
