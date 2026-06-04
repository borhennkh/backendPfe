# ================================================================
#  Smart Screens — API Gateway image
#  nginx + a self-signed TLS certificate generated at build time.
#  A real CA-signed cert is not possible on a bare LAN IP, so the
#  gateway ships a self-signed one for the dev / demo deployment.
# ================================================================
FROM nginx:1.27-alpine

# openssl is only needed to mint the self-signed certificate.
RUN apk add --no-cache openssl && \
    mkdir -p /etc/nginx/certs && \
    openssl req -x509 -nodes -days 825 -newkey rsa:2048 \
        -keyout /etc/nginx/certs/gateway.key \
        -out    /etc/nginx/certs/gateway.crt \
        -subj   "/C=TN/O=Smart Screens/CN=smartscreens.local" \
        -addext "subjectAltName=DNS:localhost,DNS:smartscreens.local,IP:127.0.0.1,IP:10.0.2.2,IP:192.168.1.14"

# Configs are also bind-mounted in docker-compose (for live edits); copying
# them here keeps the image self-contained if run without the mounts.
COPY default.conf       /etc/nginx/conf.d/default.conf
COPY proxy_common.conf  /etc/nginx/snippets/proxy_common.conf

EXPOSE 80 443
