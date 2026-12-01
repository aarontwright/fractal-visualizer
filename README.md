# Fractal Visualizer

A small Python/OpenGL visualizer that renders animated fractal tunnel effects. It can show a live preview or record an MP4.

## Included versions

- `fractal_tunnel_mandel.py` — animated Mandelbrot tunnel.
- `fractal_variant01.py` — animated Julia-set variation.
- `fractal_variant02.py` — another animated Mandelbrot version.

The macOS build workflow currently packages `fractal_variant01.py`.

## Run it from source on macOS

Use Python 3.11, which matches the version used by this repository's macOS build workflow. The Mac also needs graphics support for OpenGL 3.3.

1. Download the repository using GitHub's **Code → Download ZIP** button, then unzip it.
2. Open Terminal and change to the unzipped folder. For example:

   ```bash
   cd ~/Downloads/fractal-visualizer-main
   ```

3. Create and activate a virtual environment, then install the dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   ```

4. Start a version:

   ```bash
   python fractal_variant01.py
   ```

To run a different version, replace the script name with `fractal_tunnel_mandel.py` or `fractal_variant02.py`.

## Build a standalone Mac app

You can build the app on a Mac with Python and the project dependencies installed. From the project folder, activate the virtual environment described above, then run:

```bash
python -m pip install pyinstaller
pyinstaller --noconfirm --clean --windowed fractal_variant01.py --name FractalVisualizer
```

PyInstaller places the app bundle in `dist/FractalVisualizer.app`. To package another version, substitute its script name and choose a matching app name. Build the Mac app on a Mac; this command does not create a Windows app.

This repository also has a GitHub Actions workflow that builds the app on macOS when code is pushed to `main`. The workflow's build artifact is for development; this repository does not currently publish a downloadable GitHub Release. The app is not configured here for Apple signing or notarization, so macOS may show a security prompt when another person opens a copy.

## Record a video

Run a script with `--record` to record an MP4 instead of opening a live preview:

```bash
python fractal_variant02.py --record
```

The current code records 60 seconds at 30 frames per second and saves `mandel_tunnel_2min.mp4` in the current folder. The filename says “2min,” but the configured recording duration is currently one minute.

## Dependencies

Dependencies and their pinned versions are listed in [requirements.txt](requirements.txt).
