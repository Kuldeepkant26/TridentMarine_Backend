#!/bin/bash

# Build script for Vercel
echo "Building the project..."

# Install Python dependencies
pip install -r requirements.txt

# Collect static files
python manage.py collectstatic --noinput --clear

echo "Build completed!"
