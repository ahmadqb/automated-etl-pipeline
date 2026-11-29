FROM jenkins/jenkins:lts
USER root
RUN apt-get update && \
    apt-get install -y --no-install-recommends python3 python3-venv git && \
    rm -rf /var/lib/apt/lists/*
RUN python3 -m venv /opt/venv && \
    /opt/venv/bin/pip install --no-cache-dir pandas sqlalchemy psycopg2-binary pytest
ENV PATH="/opt/venv/bin:$PATH"
RUN git config --system --add safe.directory '*'
USER jenkins