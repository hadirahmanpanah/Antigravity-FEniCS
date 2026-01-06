#!/bin/bash
set -e

echo "Starting MechAgents Environment Setup..."

# Update and install basic tools
echo "Updating apt..."
sudo apt-get update
sudo apt-get install -y wget

# Install FEniCS via fem-on-colab scripts
echo "Installing FEniCS..."
wget "https://fem-on-colab.github.io/releases/fenics-install-real.sh" -O "/tmp/fenics-install.sh"
bash "/tmp/fenics-install.sh"

# Install Python Dependencies from the notebook
echo "Installing Python dependencies..."
pip3 install chromadb autogen openai

echo "Setup Complete! To verify, run: python3 -c 'import dolfin; print(dolfin.__version__)'"
