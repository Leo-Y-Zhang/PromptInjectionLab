# Analysis image for PromptInjectionLab. CPU only; nothing is downloaded at run time.
# Exact package versions are in requirements.txt (pip freeze of the first build).
# The registered run (13-14 Dec 2026) used filelock 4.2.4 and setuptools 78.1.0; both were
# bumped afterwards for security alerts and play no part in scoring.
# Two alerts are not repaired on purpose. transformers stays at 4.57.6, the version that made the
# published scores: the repaired 5.25.0 also needs a newer tokenizers and huggingface_hub, which
# could move a score, and the fault is in "transformers serve", which nothing here starts. Pillow
# 13.0.0 is the newest release and has no repaired successor yet; it only writes the figures, so
# it can be raised as soon as there is one.
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 TOKENIZERS_PARALLELISM=false
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0+cpu
COPY requirements.txt /tmp/requirements.txt
RUN --mount=type=cache,target=/root/.cache/pip pip install --no-deps -r /tmp/requirements.txt
WORKDIR /repo
