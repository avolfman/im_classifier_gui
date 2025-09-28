GUI App (tkinter) with Image Processing, DataFrame View, YAML Config, and Packaging

Overview
This application lets users load an image, run a processing algorithm, display results in a DataFrame-like table, stream logs into the GUI, and manage run configurations via YAML. It targets standalone distribution using PyInstaller.

Features
- Load and display images
- Run processing asynchronously to keep the UI responsive
- Show results in a table and export to CSV
- YAML config: load to set GUI state, save current state
- Logging to file and live in-GUI
- Tabs (Main, Info) and File menu for config management

Dev Setup
1) Install Python 3.10+.
2) Create venv and install requirements:
   - Windows (PowerShell):
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     python -m pip install --upgrade pip
     pip install -r requirements.txt

Run
python -m app

Build (PyInstaller)
pip install pyinstaller
pyinstaller build.spec

Output exe will be in dist/.

Packaging Notes
- tkinter is bundled by default; pandas/numpy/Pillow are included from requirements.
- If you see missing DLLs for numpy on Windows, install matching VC++ redistributable and rebuild.
- To include default assets or example configs, place them under app/assets and reference in build.spec datas.



