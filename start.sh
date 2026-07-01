#!/bin/bash
# Start FastAPI backend in background
uvicorn backend.main:app --host 0.0.0.0 --port 8000 &

# Wait for backend to be ready
sleep 3

# Start Streamlit frontend (foreground, uses Render's PORT or defaults to 10000)
streamlit run frontend/streamlit_app.py \
    --server.port ${PORT:-10000} \
    --server.address 0.0.0.0 \
    --server.headless true \
    --server.enableCORS false \
    --server.enableXsrfProtection false
