# Uso Debian 12 como sistema de referencia para el servidor de pruebas.
FROM debian:12

# Evito preguntas de apt durante la instalación y fijo la zona horaria del contenedor.
ENV DEBIAN_FRONTEND=noninteractive \
    TZ=Europe/Madrid \
    PYTHONDONTWRITEBYTECODE=1

# Preparo el servidor de pruebas con SSH y herramientas para el inventario.
RUN apt-get update
RUN apt-get install -y --no-install-recommends python3 iproute2 procps openssh-server nftables iptables ufw auditd rsyslog cron apparmor curl
  
# Limpio la caché y los índices de APT después de instalar los paquetes.
RUN apt-get clean
RUN rm -rf /var/lib/apt/lists/*

# Creo el directorio de trabajo de SSH y arranco el servicio en primer plano.
CMD ["sh", "-c", "mkdir -p /run/sshd && exec /usr/sbin/sshd -D -e"]
