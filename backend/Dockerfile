FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt requirements-ai.txt ./
ARG WITH_AI=0
RUN pip install -r requirements.txt && if [ "$WITH_AI" = "1" ]; then pip install -r requirements-ai.txt; fi
COPY . .
RUN useradd -m app && chown -R app /app
USER app
CMD ["gunicorn", "config.wsgi", "--bind", "0.0.0.0:8000", "--workers", "2", "--threads", "8", "--timeout", "120"]
