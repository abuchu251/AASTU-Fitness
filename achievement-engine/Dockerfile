FROM event_driven_fitness_platform_new-workout-ingest-service:latest

WORKDIR /app

COPY achievement-engine/requirements.txt ./requirements.txt

ENV PIP_DISABLE_PIP_VERSION_CHECK=1
ENV PIP_DEFAULT_TIMEOUT=120
RUN pip install --no-cache-dir --retries 10 --timeout 120 -r requirements.txt

COPY achievement-engine/ .
COPY shared-resilience/ /shared-resilience/

ENV PYTHONUNBUFFERED=1

EXPOSE 8011

CMD ["uvicorn","main:app","--host","0.0.0.0","--port","8011"]
