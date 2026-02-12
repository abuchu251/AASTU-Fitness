FROM python:3.11-slim

WORKDIR /app

COPY analytics-leaderboard-service/requirements.txt ./requirements.txt

RUN pip install --no-cache-dir -r requirements.txt

COPY analytics-leaderboard-service/ .
COPY shared-resilience/ /shared-resilience/

ENV PYTHONUNBUFFERED=1

EXPOSE 8020

CMD ["uvicorn","main:app","--host","0.0.0.0","--port","8020"]
