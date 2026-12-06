# syntax=docker/dockerfile:1

# Python 3.12 (not 3.14): torch/whisper/sentence-transformers ship prebuilt
# wheels for 3.12, so the image builds reliably. 3.14 wheels are still spotty.
FROM python:3.12-slim

# System deps: ffmpeg is required by yt-dlp, pydub, and Whisper.
# build-essential/git cover any packages that fall back to a source build.
RUN apt-get update && apt-get install -y --no-install-recommends \
        ffmpeg \
        git \
        build-essential \
    && rm -rf /var/lib/apt/lists/*

# Hugging Face Spaces runs the container as UID 1000, so the app directory,
# model caches, downloads/ and vector_db/ must all be owned by that user.
RUN useradd -m -u 1000 user \
    && mkdir -p /app \
    && chown user:user /app

WORKDIR /app

ENV HF_HOME=/app/.cache/huggingface \
    XDG_CACHE_HOME=/app/.cache

# Install CPU-only torch first from the PyTorch CPU index. The default PyPI
# torch wheel bundles CUDA (~2GB+); the CPU build is a fraction of the size and
# is all we need since transcription/embeddings run on CPU here.
RUN pip install --no-cache-dir \
        --index-url https://download.pytorch.org/whl/cpu \
        torch

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

USER user

# Pre-bake model weights into the image so the first request doesn't spend
# minutes downloading them (disk is ephemeral on hosted platforms, so a runtime
# download would repeat after every restart).
#   - Whisper "small" (~460MB) -> $XDG_CACHE_HOME/whisper
#   - all-MiniLM-L6-v2 embeddings (~90MB) -> $HF_HOME
RUN python -c "import whisper; whisper.load_model('small')" \
    && python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

COPY --chown=user:user . .

ENV STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false \
    PORT=8501

EXPOSE 8501

CMD ["sh", "-c", "streamlit run app.py --server.port=${PORT} --server.address=0.0.0.0 --server.headless=true --server.enableCORS=false --server.enableXsrfProtection=false"]
