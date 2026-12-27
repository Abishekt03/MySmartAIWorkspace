# Use a lightweight Python image
FROM python:3.12-slim

# Set the working directory inside Docker
WORKDIR /app

# Copy and install Python dependencies
COPY server/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend application code
COPY server/ ./server/

# Configure application settings
ENV PYTHONUNBUFFERED=1
ENV CHROMA_PATH=/app/chroma_data

# Document the application port
EXPOSE 8080

# Start FastAPI
CMD ["sh", "-c", "python -m server.restore_chroma && exec uvicorn server.main:app --host 0.0.0.0 --port ${PORT:-8080}"]