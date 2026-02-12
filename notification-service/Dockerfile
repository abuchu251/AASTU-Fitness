FROM python:3.11-slim

WORKDIR /app

COPY notification-service/requirements.txt ./requirements.txt

RUN pip install --no-cache-dir -r requirements.txt

COPY notification-service/ .
COPY shared-resilience/ /shared-resilience/

ENV PYTHONUNBUFFERED=1

EXPOSE 8030

CMD ["uvicorn","main:app","--host","0.0.0.0","--port","8030"]
