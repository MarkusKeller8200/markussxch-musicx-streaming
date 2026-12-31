FROM debian:trixie-slim AS base
RUN apt-get update && apt-get install -y --no-install-recommends python3 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/musicx
ENV HOME=/tmp
COPY start.py .

FROM base AS server
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends icecast2 \
    && rm -rf /var/lib/apt/lists/*
USER 10001:10001
CMD ["python3", "start.py", "icecast"]

FROM base AS source
RUN apt-get update && apt-get install -y --no-install-recommends liquidsoap ffmpeg \
    && rm -rf /var/lib/apt/lists/*
COPY radio.liq standalone.liq ./
USER 10001:10001
CMD ["python3", "start.py", "liquidsoap"]
