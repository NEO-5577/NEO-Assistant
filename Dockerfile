FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends unzip postgresql-client && rm -rf /var/lib/apt/lists/*
WORKDIR /build
COPY NEO_V1_RC5_AUDITED(1).zip /build/NEO_V1_RC5_AUDITED(1).zip
COPY .github/patches/repair_rc5.py /build/repair_rc5.py
RUN mkdir -p /build/source && unzip -q '/build/NEO_V1_RC5_AUDITED(1).zip' -d /build/source && python /build/repair_rc5.py
WORKDIR /app
RUN cp -a /build/source/NEO_V1_Consolidated_Repair_RC4/backend/. /app/ && pip install --no-cache-dir .
COPY render-start.sh /usr/local/bin/render-start
RUN chmod +x /usr/local/bin/render-start
EXPOSE 10000
CMD ["/usr/local/bin/render-start"]
