# ComfyUI Workflow Bootstrapper

A workflow-first Gradio application for analyzing ComfyUI JSON, safely testing Hugging Face resolution/download infrastructure, and constructing an ephemeral MiniMax H3 runtime on Colab.

The GUI always asks for **TEST** or **PRODUCTION** first. TEST uses the same downloader as production but physically blocks files larger than the configured threshold. Production requires a reviewed plan and, by default, a successful safety test.

## How to test before Colab

Linux/macOS:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -v
python scripts/test_local.py --workflow workflows/video_minimax_h3_t2v.json --all-safe-tests
python scripts/run_app.py
```

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest -v
python scripts/test_local.py --workflow workflows/video_minimax_h3_t2v.json --all-safe-tests
python scripts/run_app.py
```

Other safe CLI modes:

```bash
python scripts/test_local.py --workflow workflows/video_minimax_h3_t2v.json --dry-run
python scripts/test_local.py --workflow workflows/video_minimax_h3_t2v.json --tiny-download-test
python scripts/inspect_workflow.py workflows/video_minimax_h3_t2v.json
```

If `--all-safe-tests` ends with `READY FOR COLAB INTEGRATION TEST`, open `Comfy_Workflow_Bootstrapper_Colab.ipynb`. Safe tests query real H3 metadata and download only the official small README; they transfer zero H3 model-weight bytes.

## Storage and credentials

On Colab, ComfyUI, model weights, cache and temporary data live under `/content`. Drive is used only for workflows, lockfiles, resolver overrides, selected inputs/outputs and the user-owned `secret`. Tokens are read into memory and never written into plans or lockfiles.

Supported secret formats: raw `hf_...`, `HF_TOKEN=hf_...`, or `HUGGINGFACE_TOKEN=hf_...`.

## Staged validation

1. Run `pytest` locally.
2. Run the workflow dry-run with real Hub metadata.
3. Run the tiny real download.
4. Run `--all-safe-tests`.
5. Run the inexpensive Colab bootstrap/smoke path.
6. Only then explicitly choose PRODUCTION for the full ephemeral H3 download.
