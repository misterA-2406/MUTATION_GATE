FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install pinned dependencies
COPY requirements.txt /app/requirements.txt
RUN python -m pip install --upgrade pip \
    && pip install -r /app/requirements.txt

# Clone and verify exact pinned pallets/click commit (cf19179e8e2fd54c601378cec9e0d21bb12b6fb1)
COPY scripts/setup_click_repo.py /app/scripts/setup_click_repo.py
RUN python /app/scripts/setup_click_repo.py

# Copy application source and verify Click checkout
COPY . /app
RUN python /app/scripts/setup_click_repo.py --verify-only \
    && python -m compileall -q mutationgate scripts

CMD ["python", "-m", "pytest", "mutationgate", "-q"]
