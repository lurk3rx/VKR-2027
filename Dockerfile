FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
ARG PYYAML_VERSION=6.0.3
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
RUN if [ "$PYYAML_VERSION" = "5.3.1" ]; then \
      apt-get update && apt-get install -y --no-install-recommends build-essential && \
      pip install --no-cache-dir 'Cython<3' setuptools wheel && \
      pip install --no-cache-dir --no-build-isolation --no-binary=PyYAML 'PyYAML==5.3.1' && \
      apt-get purge -y --auto-remove build-essential && rm -rf /var/lib/apt/lists/*; \
    else \
      pip install --no-cache-dir "PyYAML==$PYYAML_VERSION"; \
    fi
COPY launcher/ /app/launcher/
COPY modules/ /app/modules/
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--timeout", "60", "launcher.main:application"]
