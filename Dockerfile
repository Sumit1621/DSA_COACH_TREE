FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME=/models HOST=0.0.0.0
WORKDIR /app

# CPU build of PyTorch: several GB smaller than the default one
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    --extra-index-url https://download.pytorch.org/whl/cpu

RUN useradd --create-home coach && mkdir /models && chown coach /models

COPY backend backend
COPY frontend frontend
COPY knowledge_base knowledge_base

USER coach
CMD ["python", "-m", "backend.server"]
