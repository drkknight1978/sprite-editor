# Sprite Sheet Editor

A retro-style sprite sheet editor with ZX Spectrum color palette, built with Python and tkinter.

## Features

- **Paint Area**: Large editing canvas with grid system for precise pixel art
- **ZX Spectrum Palette**: 8 classic colors (Black, Blue, Red, Magenta, Green, Cyan, Yellow, White)
- **Multiple Sprite Sizes**: 16x16, 32x32, or 64x64 pixels
- **Sprite Sheet Management**: Organize sprites in rows with automatic wrapping at 10 sprites per row
- **File Operations**: New, Open, Save, Save As with lossless PNG format
- **Sprite Preview**: Live preview of your entire sprite sheet
- **Sprite Selection**: Click any sprite in the preview to load it into the editor

## Installation

### Prerequisites

- Python 3.8+ with tkinter support
- Package manager: uv or pip

**Note for macOS users:** Due to tkinter/Tcl requirements for GUI applications, using system Python with standard venv is recommended over uv's standalone Python.

### Setup

**Option 1: Using system Python (Recommended for macOS)**

```bash
# Create virtual environment with system Python
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

**Option 2: Using uv (may require additional tkinter setup)**

```bash
# If you have tkinter installed system-wide
uv venv
source .venv/bin/activate
uv pip install -e .
```

**Option 3: Install Python with tkinter via Homebrew**

```bash
brew install python-tk@3.12
# Then use Option 1 or 2 above
```

## Usage

Run the editor:

```bash
# Make sure virtual environment is activated
python sprite_editor.py
```

Or use uv to run directly:

```bash
uv run python sprite_editor.py
```

### Controls

- **Paint**: Click and drag on the paint area to draw pixels
- **Select Color**: Click a color at the bottom to select it
- **New Sprite**: Click "New Sprite" to start a new sprite (with options to save or discard current)
- **New Row**: Click "New Row" to start a new row of sprites
- **Clear**: Clear the current sprite
- **Sprite Size**: Select 16x16, 32x32, or 64x64 pixel sprites

### File Format

Saves as:
- `.png` - Lossless sprite sheet image
- `.json` - Metadata file with sprite data and structure

### Sprite Sheet Rules

- Maximum 10 sprites per row
- Automatically wraps to new row after 10 sprites
- Empty sprites fill incomplete rows to maintain grid alignment
- Load any sprite from the sheet by clicking it in the preview

## Color Palette

The ZX Spectrum palette includes:
- Black (#000000)
- Blue (#0000FF)
- Red (#FF0000)
- Magenta (#FF00FF)
- Green (#00FF00)
- Cyan (#00FFFF)
- Yellow (#FFFF00)
- White (#FFFFFF)

## Tips

- The paint area grid helps align pixels perfectly
- Each "pixel" in the editor is scaled up for easy editing
- The preview shows your sprites at actual size
- Save frequently to preserve your work
