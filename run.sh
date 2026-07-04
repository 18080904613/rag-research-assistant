#!/bin/bash
echo "Installing dependencies..."
pip install -r requirements.txt
echo "Starting RAG Multi-Agent Research Assistant..."
streamlit run app.py