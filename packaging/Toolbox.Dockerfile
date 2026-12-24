FROM python:3.14.11-slim-trixie@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0
ARG VERSION
ARG REVISION
ARG CREATED
ARG PACKAGE
ARG DESCRIPTION
LABEL org.opencontainers.image.source="https://github.com/AnouarMohamed/Cloud-SOC-Lab" \
      org.opencontainers.image.url="https://github.com/AnouarMohamed/Cloud-SOC-Lab/blob/main/docs/packages.md" \
      org.opencontainers.image.licenses="AGPL-3.0" \
      org.opencontainers.image.title="SecuCorp ${PACKAGE}" \
      org.opencontainers.image.description="${DESCRIPTION}" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.revision="${REVISION}" \
      org.opencontainers.image.created="${CREATED}"
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/home/soc
COPY bundle/ /opt/lab/
RUN python -m pip install --no-cache-dir --require-hashes -r /opt/lab/packaging/requirements.lock \
    && mkdir -p /workspace /home/soc && chmod 755 /workspace /home/soc
USER 65532:65532
WORKDIR /workspace
ENTRYPOINT ["python", "/opt/lab/packaging/toolbox.py"]
CMD ["--help"]
