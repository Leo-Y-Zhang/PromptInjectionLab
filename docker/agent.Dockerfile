# Image for the optional toy-assistant experiment: llama.cpp compiled from the pinned
# llama-cpp-python 0.3.38 source release, whose SHA-256 is checked before building. CPU only.
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
ARG LLAMA_SDIST=https://files.pythonhosted.org/packages/source/l/llama-cpp-python/llama_cpp_python-0.3.38.tar.gz
ARG LLAMA_SHA256=0570c9736b5e2a239b651da18687238eeba7fc2369dcdfd8cbb009dc1321e23f
RUN apt-get update && apt-get install -y --no-install-recommends build-essential cmake \
    && rm -rf /var/lib/apt/lists/*
RUN python -c "import urllib.request; urllib.request.urlretrieve('$LLAMA_SDIST', '/tmp/llama.tar.gz')" \
    && echo "$LLAMA_SHA256  /tmp/llama.tar.gz" | sha256sum -c - \
    && CMAKE_ARGS="-DGGML_NATIVE=OFF -DGGML_AVX2=ON -DGGML_FMA=ON -DGGML_F16C=ON" \
       CMAKE_BUILD_PARALLEL_LEVEL=4 pip install --no-cache-dir /tmp/llama.tar.gz \
    && rm /tmp/llama.tar.gz && pip freeze > /agent-freeze.txt
WORKDIR /repo
