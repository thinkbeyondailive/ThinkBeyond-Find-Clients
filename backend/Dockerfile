FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends chromium ca-certificates && rm -rf /var/lib/apt/lists/* && useradd --create-home --uid 10001 tb
WORKDIR /app
COPY --chown=tb:tb kit/ kit/
COPY --chown=tb:tb staging/ staging/
COPY --chown=tb:tb gateway.py start.py corresponding-source.zip ./
RUN mkdir -p /data/jobs && chown -R tb:tb /data /app
USER tb
ENV CHROME=/usr/bin/chromium PYTHONUNBUFFERED=1 PORT=8787
EXPOSE 8787
CMD ["python","start.py"]
