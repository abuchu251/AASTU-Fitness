FROM python:3.11-slim

WORKDIR /app

COPY auth-service/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY auth-service/ .
COPY shared-resilience/ /shared-resilience/

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8012"]

