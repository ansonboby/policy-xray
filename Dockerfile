FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POLICY_XRAY_CACHE_DIR=/tmp/policy-xray-cache

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ app/
COPY finance/ finance/
COPY sarvam/ sarvam/
COPY samples/ samples/

# Render injects $PORT; HF Spaces defaults to 7860.
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
