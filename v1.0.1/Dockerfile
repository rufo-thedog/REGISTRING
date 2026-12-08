FROM python:3.12-slim
WORKDIR /app
COPY server/app.py .
COPY web ./web
ENV WEB_DIR=/app/web DB_PATH=/data/jornadas.db PYTHONUNBUFFERED=1
RUN useradd -r app && mkdir /data && chown app /data
USER app
EXPOSE 8000
CMD ["python", "app.py"]
