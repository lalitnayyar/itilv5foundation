# Prepared for Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
# Personal study resource, not an official certification publication.
FROM python:3.13-alpine AS builder
WORKDIR /build
ARG APP_VERSION=2.0.3
COPY . .
RUN --network=none python3 -c "from pathlib import Path; import os; assert Path('VERSION').read_text().strip() == os.environ['APP_VERSION'], 'VERSION/build argument mismatch'" \
    && python3 scripts/build.py \
    && test -s dist/index.html \
    && test -s dist/version.json \
    && test -s dist/healthz.txt \
    && test -d dist/downloads

# Current upstream registry (not the retired nginxinc Docker Hub namespace).
FROM nginx/nginx-unprivileged:stable-alpine AS runtime
ARG APP_VERSION=2.0.3
ARG VCS_REF=unknown
LABEL org.opencontainers.image.title="ITIL 5 Foundation Study Atlas" \
      org.opencontainers.image.description="Independent personal study resource prepared for Lalit Nayyar" \
      org.opencontainers.image.version="${APP_VERSION}" \
      org.opencontainers.image.revision="${VCS_REF}" \
      org.opencontainers.image.source="https://github.com/lalitnayyar/itilv5foundation" \
      io.itilv5foundation.application="itilv5foundation"
COPY docker/nginx.conf /etc/nginx/nginx.conf
COPY --from=builder --chown=101:101 /build/dist/ /usr/share/nginx/html/
USER 101:101
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=5 \
    CMD wget -q -O /dev/null http://127.0.0.1:8080/healthz || exit 1
# Skip upstream entrypoint hooks: no configuration writes at startup.
ENTRYPOINT ["nginx"]
CMD ["-g", "daemon off;"]
