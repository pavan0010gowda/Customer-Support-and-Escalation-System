# Reusable Python 3.11 container image for a2a-specialist, langgraph-app, and streamlit-ui
FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/app/.cache/huggingface \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install minimal system dependencies (curl for Docker healthchecks)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install CPU-only PyTorch first so sentence-transformers does not download CUDA libraries
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch

# Install Python stack dependencies (high timeout/retries for large ML wheels)
COPY requirements.txt .
RUN pip install --no-cache-dir --default-timeout=180 --retries=15 -r requirements.txt

# Pre-cache the local embedding model during build for instant container startup
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

# Copy project files
COPY . .

# Ensure persistent host-mounted directories exist
RUN mkdir -p /app/chroma_db /app/data/docs /app/logs /app/evidence

EXPOSE 8000 8001 8501

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
