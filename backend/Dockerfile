FROM python:3.12-slim

WORKDIR /app

# Create user and directories before COPY to leverage layer caching
RUN mkdir -p /app/data /app/logs \
    && adduser --disabled-password --no-create-home appuser

COPY requirements.lock.txt .
RUN pip install --no-cache-dir --require-hashes -r requirements.lock.txt

COPY . .
RUN chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
