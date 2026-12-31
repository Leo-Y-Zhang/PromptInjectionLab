# Analysis image for PromptInjectionLab. CPU only; nothing is downloaded at run time.
# Exact package versions are in requirements.txt (pip freeze of the first build).
# The registered run (13-14 Dec 2026) used filelock 4.2.4 and setuptools 78.1.0; both were
# bumped afterwards for security alerts and play no part in scoring.
# Seven alerts are dismissed on GitHub and not repaired, on purpose. Six are about transformers
# 4.57.6, the version that made the published scores: no 4.x release repairs them, and every 5.x
# also needs huggingface_hub 1.3 or newer (here 0.36.2), which could move a score. Three need a
# part that this study never calls (the Trainer, save_pretrained and "transformers serve"), three
# need a model made to do harm (its config.json, its LightGlue settings or its own generation
# code). The study loads its models from a local folder, each fetched at a pinned revision and
# listed with its SHA-256 in results/model_files.tsv, and never sets trust_remote_code. The seventh
# is about ImageMath in Pillow 13.0.0, the newest release, which nothing here calls: Pillow only
# writes the figures.
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 TOKENIZERS_PARALLELISM=false
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0+cpu
COPY requirements.txt /tmp/requirements.txt
RUN --mount=type=cache,target=/root/.cache/pip pip install --no-deps -r /tmp/requirements.txt
WORKDIR /repo
