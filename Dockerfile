FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg build-essential libglib2.0-0 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml README.md ./
COPY faceframe ./faceframe
RUN pip install --no-cache-dir .
ENV FACEFRAME_HOME=/data
VOLUME /data
EXPOSE 8000
CMD ["faceframe", "--host", "0.0.0.0", "--no-open"]
