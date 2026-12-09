# backend/main.py

# Agente inteligente para hardening gradual en servidores Linux
# Trabajo Fin de Grado - Grado en Ingeniería Informática, UNIR
# Autor: Ángel Rodríguez Delgado
# Licencia: MIT

"""
API del servicio central del agente de hardening.
"""

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException

app = FastAPI(title="TFG Central Manager")


@app.get("/health")
def health() -> dict:
    """
    Indica que la API está disponible.
    """
    return {"status": "ok"}
# end def

DB_PATH = "/var/lib/tfg-central-manager/inventories.sqlite3"
# En esta prueba asigno todos los envíos al mismo objetivo. Es un valor
# fijo del laboratorio, no una identidad verificada del remitente.
TARGET_ID = "target-01"
COLLECTORS_V1 = {"system", "ssh", "ports"}


def open_inventory_db():
    """
    Abre la base de datos y prepara la tabla de inventarios vigentes.
    """
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    query = """
        CREATE TABLE IF NOT EXISTS current_inventories (
            target_id TEXT PRIMARY KEY,
            collection_id TEXT NOT NULL,
            collected_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            inventory_json TEXT NOT NULL)
            """
    db.execute(query)
    return db
# end def


@app.post("/api/v1/inventories")
def receive_inventory(payload: dict):
    """
    Guarda la última recogida completa del objetivo de laboratorio.

    Reglas:
        Si falta un colector, no se modifica el inventario vigente.
        Un reintento conserva el contenido y la fecha de actualización.
        Una recogida anterior no sustituye a la vigente.
    """
    inventory = payload.get("inventory")
    if not isinstance(inventory, dict) or not isinstance(inventory.get("agent"), dict):
        code = 422
        message = "Falta el bloque agent del inventario"
        raise HTTPException(code, message)
    # end if

    data = inventory.get("data")
    if not isinstance(data, dict):
        code = 422
        message = "Falta el bloque data del inventario"
        raise HTTPException(code, message)
    # end if

    # Si llegan system y ssh, la diferencia devuelve ports. Compruebo
    # que estén los bloques, no que cada colector haya obtenido datos.
    missing = sorted(COLLECTORS_V1 - data.keys())
    if missing:
        code = 422
        message = {"colectores_ausentes": missing}
        raise HTTPException(code, message)
    # end if

    collection_id = payload.get("collection_id")
    if not isinstance(collection_id, str) or not collection_id.strip():
        code = 422
        message = "Falta el identificador de recogida"
        raise HTTPException(code, message)
    # end if

    try:
        collected_at = datetime.fromisoformat(payload.get("collected_at"))
        if collected_at.utcoffset() is None:
            raise ValueError
        # end if
        # Paso todas las fechas a UTC y uso siempre la misma precisión.
        # Así puedo comparar como texto fechas que llegaron con zonas distintas.
        collected_at = collected_at.astimezone(timezone.utc).isoformat(timespec="microseconds")
    except (TypeError, ValueError):
        code = 422
        message = "Fecha de recogida no válida o sin zona horaria"
        raise HTTPException(code, message)
    # end try/except

    # Ordeno las claves para que cambiar su orden en el JSON no haga
    # que un reintento parezca un inventario distinto.
    inventory_json = json.dumps(inventory, ensure_ascii=False, sort_keys=True)

    with closing(open_inventory_db()) as db, db:
        # Inicio la transacción de escritura antes de leer la fila. Así,
        # dos envíos simultáneos no deciden sobre el mismo estado anterior.
        query = "BEGIN IMMEDIATE"
        db.execute(query)

        query = "SELECT * FROM current_inventories WHERE target_id = ?"
        params = (TARGET_ID,)
        current = db.execute(query, params).fetchone()

        # Un reintento de la recogida vigente debe conservar su fecha y
        # su contenido. Si coinciden, no vuelvo a escribir la fila.
        if current and current["collection_id"] == collection_id:
            if (current["collected_at"] != collected_at or current["inventory_json"] != inventory_json):
                code = 409
                message = "El identificador ya tiene otros datos"
                raise HTTPException(code, message)
            # end if
            status = "sin_cambios"
            current_updated_at = current["updated_at"]
        # Con un ID distinto, la fecha debe ser posterior. No uso la hora
        # de llegada para decidir qué inventario representa el estado más nuevo.
        elif current and collected_at <= current["collected_at"]:
            code = 409
            message = "La recogida de datos no es posterior a la actual"
            raise HTTPException(code, message)
        else:
            current_updated_at = datetime.now(timezone.utc).isoformat(timespec="microseconds")
            # Si el objetivo aún no tiene fila, la creo. Si ya existe,
            # sustituyo el inventario entero sin mezclar dos recogidas.
            query = """
                INSERT INTO current_inventories
                    (target_id, collection_id, collected_at, updated_at, inventory_json)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(target_id) DO UPDATE SET
                    collection_id = excluded.collection_id,
                    collected_at = excluded.collected_at,
                    updated_at = excluded.updated_at,
                    inventory_json = excluded.inventory_json
                """ 
            params = (TARGET_ID, collection_id, collected_at, current_updated_at, inventory_json) 
            db.execute(query, params)
            status = "guardado"
        # end if
    # end with

    return {"status": status, "target_id": TARGET_ID, "collection_id": collection_id, "updated_at": current_updated_at}
# end def


@app.get("/api/v1/targets/{target_id}/inventory")
def get_inventory(target_id: str):
    """
    Devuelve el inventario vigente y sus fechas de recogida y guardado.
    """
    with closing(open_inventory_db()) as db:
        query = "SELECT * FROM current_inventories WHERE target_id = ?"
        params = (target_id,)
        row = db.execute(query, params).fetchone()
    # end with

    if row is None:
        code = 404
        message = "El objetivo no tiene inventario guardado"
        raise HTTPException(code, message)
    # end if

    result = dict(row)
    # En SQLite el inventario es texto. Lo convierto en un objeto JSON
    # para que el cliente no tenga que decodificar una cadena dentro de la respuesta.
    result["inventory"] = json.loads(result.pop("inventory_json"))
    return result
# end def
