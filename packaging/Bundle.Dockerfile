FROM scratch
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
COPY bundle/ /bundle/
USER 65532:65532
WORKDIR /bundle
