# Ayomide's MT5 Mobile Connect backend
FROM python:3.12-slim
WORKDIR /app
COPY backend/ backend/
COPY frontend/ frontend/
ENV PORT=8080
EXPOSE 8080
CMD ["python3", "backend/app.py"]
