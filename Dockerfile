FROM python:3.12-slim
WORKDIR /app
COPY sentinel ./sentinel
COPY frontend ./frontend
COPY evaluation/benchmark.json ./evaluation/benchmark.json
RUN mkdir /data && chown 65532:65532 /data
USER 65532:65532
ENV SENTINEL_DATA=/data PYTHONUNBUFFERED=1
EXPOSE 8080
CMD ["python", "-m", "sentinel", "serve", "--host", "0.0.0.0", "--demo"]
