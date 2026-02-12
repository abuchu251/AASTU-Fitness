FROM python:3.11-slim

WORKDIR /app

COPY workout-ingest-service/requirements.txt ./requirements.txt

ENV PIP_DISABLE_PIP_VERSION_CHECK=1
ENV PIP_DEFAULT_TIMEOUT=120
RUN pip install --no-cache-dir --retries 10 --timeout 120 -r requirements.txt

COPY workout-ingest-service/ .
COPY shared-resilience/ /shared-resilience/

ENV PYTHONUNBUFFERED=1

EXPOSE 8010

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8010"]
