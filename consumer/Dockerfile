FROM python:3.11-slim

WORKDIR /app

COPY consumer/requirements.txt ./consumer/requirements.txt
RUN pip install --no-cache-dir -r consumer/requirements.txt

COPY common ./common
COPY consumer ./consumer

ENV PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

EXPOSE 5000

CMD ["python", "-m", "consumer.main"]
