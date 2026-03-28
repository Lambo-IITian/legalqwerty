#!/bin/bash
echo "Starting LegalAI Resolver..."
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 2