FROM python:3.12.16-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp
COPY linux/packages.lock /opt/resolve/packages.lock
RUN apt-get update -qq \
    && xargs -r apt-get install -y --no-install-recommends < /opt/resolve/packages.lock \
    && dpkg-query -W > /opt/resolve/installed-packages.tsv \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 10002 --no-create-home --shell /bin/bash investigator
WORKDIR /opt/resolve
COPY linux/diagnose.sh linux/permissions.sh linux/test_linux.py ./
COPY linux/test-stubs/client ./test-stubs/client
RUN chmod 0555 diagnose.sh permissions.sh test-stubs/client \
    && ln -s client test-stubs/getent && ln -s client test-stubs/nc && ln -s client test-stubs/curl \
    && shellcheck diagnose.sh permissions.sh test-stubs/client
USER 10002:10002
CMD ["bash", "/opt/resolve/diagnose.sh", "--dry-run"]
