FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends openssh-client \
    && rm -rf /var/lib/apt/lists/*


RUN pip install --no-cache-dir "ansible==14.7.0"

ENTRYPOINT ["/bin/sh", "-c", "mkdir -p /root/.ssh && chmod 700 /root/.ssh && if [ -f /keys/Practice.pem ]; then cp /keys/Practice.pem /root/.ssh/Practice.pem && chmod 600 /root/.ssh/Practice.pem; fi && exec \"$@\"", "--"]