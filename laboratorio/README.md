# Laboratorio Docker del TFG

Este laboratorio levanta un servidor Debian 12 de pruebas y el Central
Manager. Sirve para comprobar que el agente recoge un inventario, lo envía
al central y que el inventario aceptado se conserva al recrear el servicio.

## Requisitos

- Docker con el comando `docker compose` disponible.
- Una copia completa del repositorio. Los directorios `agent/` y `backend/`
  deben estar al mismo nivel que `laboratorio/`.
- Acceso a los registros y repositorios de paquetes durante la construcción
  de las imágenes.

Ejecutar los comandos siguientes desde el directorio `laboratorio/`.

## Arranque

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
```

El código del agente y del backend se monta en solo lectura. El Compose
no publica puertos en el host: el target se comunica con el central por
la red del proyecto.

## Comprobar la comunicación y enviar un inventario

Primero, comprobar desde el target que el Central Manager responde:

```bash
docker compose exec target-01 \
  curl -fsS http://central-manager:8000/health
```

Si la petición responde correctamente, ejecutar el agente:

```bash
docker compose exec -w /opt/repo/agent target-01 \
  python3 main.py --send http://central-manager:8000
```

Consultar el inventario aceptado:

```bash
docker compose exec target-01 \
  curl -fsS http://central-manager:8000/api/v1/targets/target-01/inventory
```

Para revisar los mensajes de arranque y las peticiones del central:

```bash
docker compose logs --tail 50 --timestamps central-manager
```

## Comprobar la persistencia

Compose crea el volumen `central-manager-data` y lo monta en
`/var/lib/tfg-central-manager`. No hay que crear ese directorio en el host
ni copiar una base SQLite existente.

Después de guardar y consultar un inventario, recrear solo el central:

```bash
docker compose up -d --force-recreate central-manager
```

Cuando vuelva a responder `/health`, repetir la consulta del inventario
sin reenviarlo. El identificador de recogida (`collection_id`) y la fecha
de actualización (`updated_at`) deben coincidir con los de la consulta
anterior.

## Parar el laboratorio

```bash
docker compose down
```

Este comando conserva el volumen de datos. No usar `docker compose down -v`
si se quiere conservar SQLite: la opción `-v` elimina el volumen del proyecto.

El laboratorio está pensado para pruebas locales. No publicar los puertos
ni usar inventarios de servidores reales para una demostración compartida.
