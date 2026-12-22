# Run ARIADNE after downloading or cloning from GitHub

The professor needs Python with a working Tkinter installation. Python 3.11 is locally verified. A first installation also needs the packages in requirements.txt; pulling the code alone does not install them.

## Windows: first setup

Open PowerShell inside the futurdata-thesis folder (the folder containing run_app.py and requirements.txt):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m tkinter
.\.venv\Scripts\python.exe run_app.py
```

Close the Tkinter test window before launching the application. Using the virtual-environment interpreter directly avoids activation-policy issues. If `python` is unavailable but the Windows Python launcher is installed, try `py -3.11 -m venv .venv` for the first command.

## Later updates

```powershell
git pull
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_app.py
```

The install command is safe to repeat and is particularly important when requirements.txt changes. With the environment activated, `python run_app.py` is equivalent. The correct filename uses an underscore.

## What must be installed?

- Pillow: image loading, thumbnails and export assets.
- jsonschema: project schema validation.
- python-pptx: PowerPoint generation.
- python-docx: Word generation.
- Current requirements.txt also includes pytest and Ruff for development checks.
- tkinter, json, pathlib, dataclasses and zipfile belong to Python's standard library. Tkinter also needs the platform's Tcl/Tk installation; it is not installed with pip.
- requirements-visual-tests.txt is optional. Microsoft Office, Edge and browser-rendering utilities are not required to run ARIADNE or generate Office files. They are used for optional visual verification.
- No Node.js or database server is required for normal application use.

On Linux/macOS, create the environment similarly and use `.venv/bin/python` instead of the Windows path. Some Linux installations require an OS Tkinter package such as python3-tk. These platforms were not verified in this task.

## Open a demonstration

```powershell
.\.venv\Scripts\python.exe run_app.py 

```



