# CUDA 12.8 + cuDNN 9 + Python 3.11 + Poetry
FROM nvidia/cuda:12.8.0-cudnn9-devel-ubuntu22.04

ARG DEBIAN_FRONTEND=noninteractive

ENV TZ=UTC
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

RUN apt-get update && apt-get install -y --no-install-recommends \
    software-properties-common \
    ca-certificates \
    python3-pip \
    ffmpeg \
    tesseract-ocr \
    libgl1-mesa-glx \
    libglib2.0-0 \
    ssh \
    build-essential \
    git \
    curl \
    wget \
    gnupg \
    sudo \
    && rm -rf /var/lib/apt/lists/*

RUN add-apt-repository ppa:deadsnakes/ppa -y && \
    apt-get update && \
    apt-get install -y --no-install-recommends \
    python3.11 \
    python3.11-venv \
    python3.11-distutils \
    python3.11-dev \
    && rm -rf /var/lib/apt/lists/*

RUN ln -sf /usr/bin/python3.11 /usr/bin/python && \
    python3.11 -m pip install --upgrade pip wheel

RUN curl -fsSL https://deb.nodesource.com/setup_22.x | bash - && \
    apt-get install -y --no-install-recommends nodejs && \
    rm -rf /var/lib/apt/lists/*

RUN npm install -g @anthropic-ai/claude-code && \
    npm install -g @google/gemini-cli

RUN groupadd --gid 1000 vscode \
    && useradd --uid 1000 --gid vscode --shell /bin/bash --create-home vscode \
    && echo 'vscode ALL=(ALL) NOPASSWD:ALL' >> /etc/sudoers

USER vscode

RUN curl -sSL https://install.python-poetry.org | python3.11 - \
 && echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc

USER root

RUN ln -s /home/vscode/.local/bin/poetry /usr/local/bin/poetry

ENV POETRY_VIRTUALENVS_IN_PROJECT=true \
    PYTHONUNBUFFERED=1 \
    PATH="/home/vscode/.local/bin:$PATH" \
    TORCH_CUDA_ARCH_LIST="12.0" \
    FORCE_CUDA=1 \
    CUDA_HOME=/usr/local/cuda \
    CUDACXX=/usr/local/cuda/bin/nvcc

WORKDIR /workspace
USER vscode

CMD ["bash"]
