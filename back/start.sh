#!/bin/bash
set -e

cd "$(dirname "$0")/.."

# Create venv if needed
if [ ! -d "venv" ]; then
  echo "Criando ambiente virtual..."
  python3 -m venv venv
fi

source venv/bin/activate

# Install dependencies
pip install -q -r requirements.txt

# Get local IP for mobile access
LOCAL_IP=$(ipconfig getifaddr en0 2>/dev/null || hostname -I 2>/dev/null | awk '{print $1}' || echo "localhost")

echo ""
echo "=============================="
echo "  Audio → Drive rodando!"
echo "=============================="
echo "  Local:   http://localhost:8000"
echo "  Celular: http://$LOCAL_IP:8000"
echo "=============================="
echo ""

ENV_ARGS=()
if [ -f .env ]; then ENV_ARGS=(--env-file .env); fi
uvicorn back.main:app "${ENV_ARGS[@]}" --host 0.0.0.0 --port 8000 --timeout-keep-alive 300
