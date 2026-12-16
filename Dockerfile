FROM node:22-bookworm-slim AS web
WORKDIR /build
COPY web/package*.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.13-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 MERIDIAN_DATA=/var/lib/meridian
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr poppler-utils && rm -rf /var/lib/apt/lists/*
COPY server/requirements.txt server/requirements.txt
RUN pip install --no-cache-dir -r server/requirements.txt
COPY server/ server/
COPY skills/ skills/
COPY --from=web /build/dist web/dist
RUN useradd --system --uid 11001 --create-home meridian && mkdir -p /var/lib/meridian && chown meridian /var/lib/meridian
USER meridian
EXPOSE 8000
CMD ["python","-m","uvicorn","server.api:app","--host","0.0.0.0","--port","8000","--no-access-log"]
