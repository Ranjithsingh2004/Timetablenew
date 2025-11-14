#!/bin/bash

# Timetable Agent Bootstrap Script
# This script sets up the development environment

set -e

echo "=========================================="
echo "Timetable Agent - Environment Setup"
echo "=========================================="
echo ""

# Check if Python is installed
if ! command -v python &> /dev/null && ! command -v python3 &> /dev/null; then
    echo "Error: Python is not installed or not in PATH"
    echo "Please install Python 3.8+ and try again"
    exit 1
fi

# Use python3 if available, otherwise python
PYTHON_CMD="python"
if command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
fi

echo "Using Python: $($PYTHON_CMD --version)"
echo ""

# Create virtual environment
echo "[1/4] Creating virtual environment..."
$PYTHON_CMD -m venv venv
echo "✓ Virtual environment created"
echo ""

# Detect OS and provide activation instructions
echo "[2/4] Virtual environment created successfully!"
echo ""
echo "To activate the virtual environment:"
echo ""
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    echo "  Windows (Command Prompt):"
    echo "    venv\\Scripts\\activate"
    echo ""
    echo "  Windows (PowerShell):"
    echo "    venv\\Scripts\\Activate.ps1"
    echo ""
else
    echo "  Linux/macOS:"
    echo "    source venv/bin/activate"
    echo ""
fi

# Activate virtual environment (platform-specific)
echo "[3/4] Activating virtual environment..."
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    source venv/Scripts/activate
else
    source venv/bin/activate
fi
echo "✓ Virtual environment activated"
echo ""

# Install dependencies
echo "[4/4] Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
echo "✓ Dependencies installed"
echo ""

# Create necessary directories
echo "Creating necessary directories..."
mkdir -p logs
mkdir -p samples
echo "✓ Directories created"
echo ""

# Check for .env file
if [ ! -f .env ]; then
    echo "⚠ Warning: .env file not found"
    echo "  Please copy .env.example to .env and configure your API key:"
    echo "    cp .env.example .env"
    echo "  Then edit .env and add your GEMINI_API_KEY"
    echo ""
fi

echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo ""
echo "1. Configure your environment:"
echo "   cp .env.example .env"
echo "   # Edit .env and add your GEMINI_API_KEY"
echo ""
echo "2. Run the backend (in one terminal):"
echo "   uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"
echo ""
echo "3. Run the frontend (in another terminal):"
echo "   streamlit run app/frontend/app_streamlit.py --server.port 8501"
echo ""
echo "4. Run tests:"
echo "   pytest -v"
echo ""
echo "5. Access the application:"
echo "   Frontend: http://localhost:8501"
echo "   Backend API: http://localhost:8000"
echo "   API Docs: http://localhost:8000/docs"
echo ""
