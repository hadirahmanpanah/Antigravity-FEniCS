# Antigravity FEniCS Environment

This repository hosts a High-Performance Computing (HPC) environment for **FEniCSx**, designed to run on **GitHub Codespaces** or **Google Colab**.

## 🚀 How to Launch

### Option 1: GitHub Codespaces (Recommended)
1.  Click the version **Code** button above.
2.  Select **Codespaces**.
3.  Click **Create codespace on main**.
4.  Once loaded, run: `python verify_fenics.py`

### Option 2: Google Colab
1.  Open `setup_fenics.ipynb` in Google Colab.
2.  Run the cells to install the solver.

## 📂 Contents
*   `.devcontainer/`: Configuration for the Linux Supercomputer image (`dolfinx/lab`).
*   `verify_fenics.py`: Test script with Poisson solver.
*   `setup_fenics.ipynb`: Bridge for Google Drive users.
