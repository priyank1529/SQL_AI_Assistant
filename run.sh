#!/bin/bash

# SQL Agent Assistant - Run Script

echo "🤖 Starting SQL Agent Assistant..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install/update dependencies
echo "Installing dependencies..."
pip install -q -r requirements.txt

# Check for .env file
if [ ! -f ".env" ]; then
    echo "⚠️  Warning: .env file not found"
    echo "Please create .env file with your OPENAI_API_KEY"
    echo "You can copy .env.example to .env and update it"
fi

# Run the application
echo "Starting Streamlit application..."
streamlit run app.py
