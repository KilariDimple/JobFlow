FROM python:3.12-slim

WORKDIR /app

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Application code
COPY . .

# Create directories
RUN mkdir -p vectorstore app/resource

# Make startup script executable
RUN chmod +x start.sh

# Expose Streamlit port (Render uses PORT env var)
EXPOSE 10000

# Run both services via startup script
CMD ["bash", "start.sh"]
