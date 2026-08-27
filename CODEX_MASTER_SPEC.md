# CODEX MASTER SPEC — ComfyUI Workflow Bootstrapper + MiniMax H3 on Colab

**Status:** definitive source of truth  
**Date:** 2026-08-27  
**Primary UI:** Gradio  
**Primary deployment:** Google Colab  
**Primary golden-path model:** MiniMax H3  
**Primary input:** ComfyUI workflow JSON

---

# How to use this document

This is the single document to give Codex. It combines the complete product/GUI specification, the complete workflow-driven resolver/downloader design, MiniMax H3-specific model requirements, local-first testing, secret handling, Colab production behavior, and acceptance criteria.

If any older prompt/spec conflicts with this file, **this file wins**.

The intended product is:

```text
Git repository = real application/code/tests/GUI
Colab notebook  = thin bootstrapper that clones the repo and launches the GUI

GUI starts
  ↓
choose TEST or PRODUCTION
  ↓
scan workflows/
  ↓
choose workflow JSON
  ↓
analyze nodes + model references
  ↓
resolve sources
  ↓
TEST: real metadata + tiny real download, large weights blocked
OR
PRODUCTION: install nodes + download weights to /content + start ComfyUI + load workflow
```

The persistent asset is the **recipe**, not the giant runtime:

```text
workflow.json
resolved_environment.json
model_registry_overrides.json (only when needed)
secret (user-owned Hugging Face token file)
```

Large ComfyUI model weights, Hugging Face caches, temporary files, custom-node runtimes, and ComfyUI itself are disposable and should live on the ephemeral machine in production.

## Precedence rules inside this master

This master intentionally retains detailed technical requirements from the earlier comprehensive build brief as well as the newer GUI/product specification. Where similar requirements overlap:

1. **The newer GUI flow is authoritative for UX:** TEST/PRODUCTION choice first, workflow-folder scan second, workflow selection third.
2. **The Git project is authoritative for implementation:** business logic lives in normal Python modules; the Colab notebook stays thin.
3. **TEST mode safety is authoritative:** large model downloads are physically blocked in the central production downloader.
4. **Storage policy is authoritative:** models/cache/runtime go to ephemeral local storage, never automatically to Google Drive.
5. **The detailed MiniMax H3 registry, hashes, compatibility, disk, testing, and failure-handling rules in the technical part below remain mandatory.**

---

# PART I — Product, GUI, Git project, and user flow

## 0. What Codex must build now

For this phase, build TWO distinct deliverables:

```text
A. Git project / application code
B. Thin Google Colab notebook
```

The Git project contains the real implementation.

The notebook only:

```text
clones/updates the Git project
mounts Drive when needed
launches the graphical interface
lets the application do the real work
```

Do NOT put the main implementation into giant notebook cells.

---

## 1. Product concept

The application is a graphical ComfyUI workflow bootstrapper.

At startup the user must choose:

```text
TEST
or
PRODUCTION
```

Then the application scans a configured:

```text
workflows/
```

directory.

It displays all valid ComfyUI `.json` workflows.

The user selects one workflow.

Then the system analyzes that workflow and determines what is needed:

```text
custom nodes / tools
models
checkpoints
diffusion models
VAEs
text encoders
LoRAs
ControlNets
upscalers
other referenced assets
```

After that:

## TEST mode

The system validates the complete resolution/download apparatus WITHOUT downloading large models.

It may:

```text
parse the real workflow
resolve dependencies
query real Hugging Face metadata
verify authentication
perform tiny real downloads
simulate custom-node installation
test destination mapping
test disk planning
test lockfile generation
```

It must NOT download large model weights.

## PRODUCTION mode

The system performs the real work:

```text
resolve requirements
install missing custom nodes/tools
download required models
verify files
start ComfyUI
make the selected workflow available/open in ComfyUI
```

All large data must remain on the ephemeral runtime disk when running on Colab.

---

## 2. Required architecture

The two deliverables must look approximately like this.

## Project A — Git repository

```text
comfy-workflow-bootstrapper/
├── app/
│   ├── __init__.py
│   ├── gui.py
│   └── state.py
│
├── bootstrap_core/
│   ├── __init__.py
│   ├── config.py
│   ├── environment.py
│   ├── workflow.py
│   ├── workflow_scanner.py
│   ├── requirements.py
│   ├── resolver.py
│   ├── node_resolver.py
│   ├── model_resolver.py
│   ├── model_registry.py
│   ├── downloader.py
│   ├── secret_loader.py
│   ├── download_plan.py
│   ├── disk.py
│   ├── lockfile.py
│   ├── comfy_installer.py
│   ├── comfy_launcher.py
│   ├── workflow_loader.py
│   ├── logging_utils.py
│   └── errors.py
│
├── workflows/
│   ├── README.md
│   └── example_or_test_workflow.json
│
├── tests/
│   ├── fixtures/
│   ├── test_workflow_scan.py
│   ├── test_requirements.py
│   ├── test_model_resolver.py
│   ├── test_node_resolver.py
│   ├── test_downloader.py
│   ├── test_secret.py
│   ├── test_download_plan.py
│   ├── test_lockfile.py
│   ├── test_storage_policy.py
│   ├── test_hf_metadata.py
│   └── test_gui_state.py
│
├── scripts/
│   ├── run_app.py
│   ├── test_local.py
│   └── inspect_workflow.py
│
├── requirements.txt
├── requirements-dev.txt
├── pyproject.toml
├── README.md
├── .gitignore
└── LICENSE / optional
```

## Project B — Colab notebook

```text
Comfy_Workflow_Bootstrapper_Colab.ipynb
```

The notebook must stay intentionally small.

Its responsibilities:

```text
1. configure repository URL/ref
2. clone/update the project into /content
3. install project requirements
4. optionally mount Google Drive
5. locate persistent workflows/secret if configured
6. launch the Gradio application
```

It must NOT contain a separate copy of the workflow scanner/downloader logic.

---

## 3. GUI technology

Use:

```text
Gradio
```

unless Codex finds a concrete technical blocker.

Reason:

```text
same UI can run locally and inside Colab
easy buttons/radio/dropdowns/progress/log output
no separate frontend build required
```

The GUI code must live in:

```text
app/gui.py
```

and be launchable locally with:

```bash
python scripts/run_app.py
```

The notebook must launch the same application.

---

## 4. GUI startup screen

The first UI state must force the user to choose a mode.

Display two large choices:

```text
🧪 TEST
🚀 PRODUCTION
```

No workflow processing starts before this choice.

Also display a concise explanation.

## TEST

```text
Analyzes workflows and tests download infrastructure.
Large model downloads are blocked.
```

## PRODUCTION

```text
Installs missing tools/nodes and downloads the actual required models.
Large downloads may occur.
```

Production must visually appear as the dangerous/expensive mode.

---

## 5. Test / production state

Represent mode explicitly in application state.

For example:

```python
class RunMode(Enum):
    TEST = "test"
    PRODUCTION = "production"
```

Do NOT infer production from environment.

Do NOT automatically switch from test to production.

Mode must be chosen by the user every new application session.

---

## 6. Hard safety policy in TEST mode

TEST mode must enforce:

```python
TEST_MODE = True
ALLOW_LARGE_DOWNLOADS = False
```

Suggested:

```python
MAX_TEST_DOWNLOAD_MB = 20
```

The central production downloader must check the remote file size before transferring a file.

If the real file exceeds the threshold:

```text
BLOCK IT
```

This protection must exist in:

```text
bootstrap_core/downloader.py
```

not merely in the GUI.

A UI bug must therefore still be unable to initiate a 21 GB download.

---

## 7. Workflow directory

The project must support a configurable workflow directory.

Local default:

```text
./workflows
```

Colab/Drive may use:

```text
/content/drive/MyDrive/ComfyUI-Colab/workflows
```

or a configured location.

The GUI must show the active workflow directory.

Example:

```text
Workflow folder:
 /content/drive/MyDrive/ComfyUI-Colab/workflows
```

Provide a:

```text
Refresh workflows
```

button.

---

## 8. Workflow discovery

When the workflow-selection screen opens:

1. scan the configured folder;
2. inspect `.json` files;
3. attempt lightweight ComfyUI workflow validation;
4. exclude invalid JSON from the selectable list or clearly label it invalid;
5. sort valid workflows predictably.

Display a dropdown/table such as:

```text
Workflow                          Nodes      Status
----------------------------------------------------
h3_t2v.json                      47         valid
h3_image_to_video.json           51         valid
experimental.json                88         valid
broken.json                      --         invalid JSON
```

The user selects one workflow.

Then presses:

```text
Analyze workflow
```

---

## 9. Do not require workflow upload in normal use

The normal UX is directory-based.

User places JSON files in:

```text
workflows/
```

and the GUI discovers them.

An optional:

```text
Upload workflow JSON
```

button may exist, but it is secondary.

If uploaded:

- place it in a staging/workflow folder;
- validate it;
- add it to the workflow list.

---

## 10. Workflow analysis

After selection, parse the real JSON.

Extract:

```text
workflow name/path
SHA-256
node count
node types
native/core nodes
likely custom nodes
model/checkpoint names
LoRA names
VAE names
text encoder names
ControlNet names
upscaler names
other model-like references
```

Do not assume exactly one ComfyUI JSON schema.

Support normal frontend workflow JSON first.

API-format JSON support is desirable, but the visual frontend workflow format is the primary requirement for Phase 1.

---

## 11. Analysis results screen

After scanning, the GUI should transition to a results view.

Example:

```text
WORKFLOW ANALYSIS

Workflow:
  h3_t2v.json

Nodes:
  47

Core nodes:
  39

Custom/unknown node types:
  8

Referenced models:
  5

Resolved:
  12

Unresolved:
  1
```

Then show detailed tables.

## Custom nodes/tools

```text
Status      Node/package              Source
---------------------------------------------------------
READY       Core ComfyUI              native
RESOLVED    VideoHelperSuite          github/manager
UNRESOLVED  SomeMysteryNode           unknown
```

## Models

```text
Status      Filename                     Source         Size
----------------------------------------------------------------
RESOLVED    minimax_h3_....safetensors    HuggingFace    21 GB
RESOLVED    qwen3vl_....safetensors       HuggingFace    15.7 GB
UNRESOLVED  weird_lora.safetensors        --             --
```

---

## 12. Resolving dependencies from only the workflow JSON

The central goal of Phase 1 is:

```text
START WITH THE JSON
```

Do not require a manually prepared model list.

The scanner must extract as much as reasonably possible from the workflow.

However:

```text
filename != provenance
```

If the JSON contains:

```text
foo.safetensors
```

but no trustworthy source can be identified:

```text
mark UNRESOLVED
```

Never invent a download URL.

---

## 13. Resolver hierarchy

Use approximately:

```text
1. built-in trusted registry
2. existing environment lockfile if matching workflow
3. user resolver overrides
4. ComfyUI Manager/package metadata for custom nodes
5. official/trusted known model metadata
6. unresolved
```

The H3 official registry should be included as the first supported golden path.

---

## 14. Hugging Face secret

The user has a file named:

```text
secret
```

containing their Hugging Face token.

Support:

```text
hf_xxxxx
```

or:

```text
HF_TOKEN=hf_xxxxx
```

Search in configured safe locations such as:

```text
workflow directory / secret
project persistent directory / secret
Drive project directory / secret
```

Do not recursively search the whole computer or Drive.

NEVER:

```text
print token
log token
include token in lockfile
include token in traceback produced by our code
include token in subprocess command text
commit token
```

Add to `.gitignore`:

```gitignore
secret
**/secret
.env
.env.*
```

---

## 15. TEST mode behavior

When the user selected TEST and clicks:

```text
Run test
```

perform the following.

## A. Offline validation

Test:

```text
workflow parsing
requirement extraction
resolver behavior
destination mappings
lockfile creation
storage policy
secret parsing
token redaction
disk planner
large-download blocker
```

## B. Real Hugging Face metadata

For every resolved Hugging Face model:

```text
query real metadata
verify repository/file exists
retrieve real file size
retrieve revision/commit metadata where available
verify authentication path
```

Use current official `huggingface_hub` dry-run/metadata APIs.

Do NOT download large payloads.

## C. Real tiny download

Perform at least one real tiny Hugging Face download through THE SAME production downloader.

For MiniMax H3, a good test target is a small official file such as:

```text
README.md
```

from:

```text
Comfy-Org/MiniMax-H3
```

The production downloader must receive the request.

Do not create a fake "test downloader".

## D. Node/tool install plan test

Resolve custom-node repositories/packages.

Do not need to install all packages during normal TEST mode.

Validate:

```text
repository/source mapping
planned destination
planned requirements
commit/version information when known
```

Optional small test fixtures may exercise actual git clone/install behavior in temporary directories.

## E. Report

Generate and display a structured result.

---

## 16. TEST mode must never download H3 weights

Mandatory assertion:

```text
large MiniMax H3 payload downloaded = 0 bytes
```

Test mode should deliberately test the blocker by asking the real downloader to process a known large model after metadata lookup.

Expected:

```text
LargeDownloadBlocked
```

and:

```text
bytes transferred = 0
```

---

## 17. Test result GUI

Show progress live.

Suggested components:

```text
progress bar
current test
log/status panel
results table
summary card
```

Example final state:

```text
SAFE TEST RESULT

Workflow scan                 PASS
Custom-node resolver          PASS
Model resolver                PASS
HF secret                     PASS
HF authentication             PASS
HF real metadata              PASS
Tiny real download            PASS
Large-download blocker        PASS
Token leakage                 PASS
Lockfile generation           PASS

Large model data downloaded:
  0 bytes

READY FOR PRODUCTION:
  YES
```

If anything fails:

```text
READY FOR PRODUCTION:
  NO
```

and list exact blockers.

---

## 18. Production mode UX

When PRODUCTION is selected and a workflow analyzed, display a real installation plan BEFORE doing anything expensive.

Example:

```text
PRODUCTION PLAN

Workflow:
 h3_t2v.json

Custom nodes to install:
 2

Models to download:
 5

New download payload:
 ~44.5 GB

Local destination:
 /content/ComfyUI/models

Google Drive model usage:
 0 GB

Free local disk:
 92 GB

Estimated required local disk:
 60 GB+

Unresolved required items:
 0
```

Then require the user to press:

```text
Start production setup
```

Do not start downloads merely because the workflow was selected.

---

## 19. Production pipeline

Once explicitly started:

```text
Selected workflow
       ↓
validate
       ↓
resolve
       ↓
runtime diagnostics
       ↓
disk preflight
       ↓
install/update ComfyUI
       ↓
install missing custom nodes/tools
       ↓
download actual models
       ↓
verify files
       ↓
write environment lockfile
       ↓
start ComfyUI
       ↓
register/load selected workflow
       ↓
show Open ComfyUI button
```

---

## 20. Production storage policy

On Colab:

```text
code checkout:
  /content/comfy-workflow-bootstrapper

ComfyUI:
  /content/ComfyUI

models:
  /content/ComfyUI/models

HF cache:
  /content/hf_cache

temp:
  /content

persistent workflow:
  Drive / workflows

persistent lockfile:
  Drive / environments

secret:
  Drive / secret

selected final outputs:
  optionally Drive
```

Never use Drive as automatic model overflow.

---

## 21. Runtime mode differences

The same GUI/application should run in:

```text
local PC
Colab
```

Environment detection affects filesystem/runtime behavior, but NOT the user's TEST/PRODUCTION choice.

Important:

```text
"local" != "test"
"Colab" != "production"
```

A user may run TEST on Colab.

A user may theoretically run PRODUCTION locally, though safety rules may require an explicit download directory and enough disk.

---

## 22. Production on local PC

If PRODUCTION is selected outside Colab:

do not blindly use:

```text
/content
```

Require/configure a production work directory.

Before downloads show exactly where files will be written.

Large-download safety confirmation still applies.

The main intended production environment remains Colab.

---

## 23. Local testing before Colab

The Git project must work on the developer PC.

Codex must support:

```bash
python -m venv .venv
```

then:

```bash
pip install -r requirements-dev.txt
```

then:

```bash
pytest -v
```

and:

```bash
python scripts/run_app.py
```

This opens the SAME Gradio UI intended for Colab.

The developer can then:

```text
choose TEST
select workflow
click Analyze
click Run test
```

and test the application before ever opening Colab.

---

## 24. Required non-GUI test command

Even though the product UX is graphical, automated testing still needs a CLI.

Support:

```bash
python scripts/test_local.py \
  --workflow workflows/foo.json \
  --all-safe-tests
```

This must exercise the same core functions.

Do not test only through browser automation.

---

## 25. GUI and core separation

The GUI must never implement business logic itself.

Bad:

```python
def gradio_button_click():
    # 300 lines that parse/download/install
```

Good:

```python
def gradio_button_click(...):
    plan = bootstrap_service.analyze(...)
    return render(plan)
```

Core logic lives in:

```text
bootstrap_core/
```

The GUI converts:

```text
user actions
↕
core calls
↕
visual state
```

---

## 26. Application state machine

Implement a clear state machine.

Suggested states:

```text
START
MODE_SELECTED
WORKFLOW_SELECTED
ANALYZED
TESTING
TEST_PASSED
TEST_FAILED
PRODUCTION_READY
INSTALLING
COMFY_STARTING
READY
ERROR
```

Prevent invalid actions.

Examples:

```text
cannot Start production before analysis
cannot production-install unresolved mandatory dependencies
cannot Open ComfyUI before server health check
```

---

## 27. Production should optionally require successful test

Provide a config:

```python
REQUIRE_TEST_PASS_BEFORE_PRODUCTION = True
```

Default:

```text
True
```

If enabled and the user chooses production immediately, the application should either:

```text
run the safe preflight/test automatically before the production confirmation
```

or require:

```text
Run safety test first
```

The intent is to avoid spending 44 GB before proving the resolver/download stack works.

---

## 28. Workflow lockfile

After successful analysis/resolution, create:

```text
resolved_environment.json
```

Persistent on Drive in production when configured.

The lockfile should contain:

```text
workflow hash
ComfyUI version/commit
custom node repos/commits
model filenames
model sources
Hugging Face repo/path
destination model directory
remote size
hash if known
trust level
```

NEVER include the Hugging Face token.

---

## 29. Workflow folder + lockfile relationship

Suggested persistent layout:

```text
ComfyUI-Colab/
├── workflows/
│   ├── h3_t2v.json
│   └── my_custom_workflow.json
│
├── environments/
│   ├── h3_t2v.resolved_environment.json
│   └── my_custom_workflow.resolved_environment.json
│
├── resolver_overrides/
│   └── model_registry_overrides.json
│
├── secret
└── outputs/
```

The GUI may show:

```text
lockfile status:
  matching
  outdated
  missing
```

based on workflow SHA-256.

---

## 30. Auto-loading the selected workflow in ComfyUI

Production should finish with the selected workflow immediately usable in ComfyUI.

Codex must verify the CURRENT ComfyUI frontend/server method at implementation time.

Preferred outcome:

```text
start ComfyUI
persist/register selected workflow through supported current API/filesystem mechanism
open ComfyUI with that workflow active
```

Do not rely on an undocumented URL hack without verification.

Current ComfyUI frontend has explicit workflow-management/opening logic and current ComfyUI exposes workflow-related API schema; use the supported current mechanism when implementation occurs.

If exact browser auto-open cannot be implemented reliably across current ComfyUI frontend versions:

minimum acceptable fallback:

```text
workflow is already registered/saved in ComfyUI's workflow list
GUI displays "Open ComfyUI"
selected workflow is clearly identified
one click inside ComfyUI opens it
```

But Codex must attempt the supported auto-open behavior first.

---

## 31. ComfyUI GUI transition

When production succeeds, the Gradio app should show:

```text
COMFYUI READY

Workflow:
  h3_t2v.json

Server:
  healthy

Models:
  ready

Custom nodes:
  ready

[ OPEN COMFYUI ]
```

On Colab the button should use the tunnel/public URL.

Do not destroy the Gradio bootstrap interface automatically; it is useful for logs/restart.

---

## 32. Notebook responsibilities

The notebook should be tiny enough to audit visually.

Suggested cells:

## Cell 1 — Configuration

```python
PROJECT_GIT_URL = "..."
PROJECT_GIT_REF = "main"

DRIVE_PROJECT_DIR = "/content/drive/MyDrive/ComfyUI-Colab"
```

## Cell 2 — Mount Drive

If configured.

## Cell 3 — Clone/update project

```text
/content/comfy-workflow-bootstrapper
```

## Cell 4 — Install dependencies

Install the Git project's requirements.

## Cell 5 — Launch GUI

Conceptually:

```python
from app.gui import launch_app

launch_app(
    workflow_dir=...,
    persistent_dir=...,
)
```

That is essentially the notebook.

---

## 33. Repository bootstrap behavior

Notebook clone logic must be idempotent.

If repository missing:

```text
git clone
```

If present:

```text
fetch/update configured ref
```

Log:

```text
repository
ref
commit hash
```

Do not silently move between incompatible versions during an active production setup.

---

## 34. GitHub / Git readiness

The code project must be ready to upload to Git.

Provide:

```text
.gitignore
README
requirements
tests
clean package layout
```

Never include:

```text
secret
model weights
HF cache
ComfyUI runtime
test caches
generated outputs
```

Suggested `.gitignore` includes:

```gitignore
secret
**/secret
.env
.env.*
.venv/
__pycache__/
.pytest_cache/
*.pyc
hf_cache/
models/
ComfyUI/
outputs/
test_artifacts/
```

---

## 35. Test fixtures

Tests must not depend exclusively on H3.

Include small fixture workflows demonstrating:

```text
simple core-only workflow
workflow containing known H3 model references
workflow containing a known custom node
workflow with an unresolved model
invalid JSON
API-format workflow if supported
```

Fixtures must remain tiny.

---

## 36. Downloader test requirements

The real production downloader must be tested for:

```text
metadata lookup
authentication
destination mapping
existing file
missing file
zero-byte file
partial/incomplete state
network failure
HTTP 404
HTTP 401/403
size validation
optional checksum validation
large-download block
tiny real download
disk preflight
```

Mock/offline tests + real tiny network tests.

---

## 37. Node/tool test requirements

From the JSON, Codex must test that the node resolver can distinguish:

```text
native ComfyUI node
known custom node
unknown custom node
```

For known custom nodes, resolve to trusted package/repository metadata.

In TEST mode do not need to actually install giant dependency trees.

Use temporary clone/install smoke tests only when useful.

Production uses the same resolved data to perform actual installation.

---

## 38. Test output/report

Every TEST run should generate:

```text
test_report.json
```

Containing no secrets.

Suggested fields:

```json
{
  "workflow_sha256": "...",
  "passed": true,
  "ready_for_production": true,
  "resolved_models": 5,
  "unresolved_models": 0,
  "resolved_custom_nodes": 2,
  "unresolved_custom_nodes": 0,
  "hf_metadata_checks": 5,
  "tiny_real_download_passed": true,
  "large_model_bytes_downloaded": 0,
  "token_leak_detected": false
}
```

The GUI must provide a way to download/view the report.

---

## 39. Logging

The GUI needs live readable logs.

Use structured stages, e.g.:

```text
[WORKFLOW] scanning h3_t2v.json
[RESOLVER] found 5 model references
[HF] checking minimax_h3_...
[HF] remote size 21.0 GB
[SAFETY] large download blocked in TEST mode
[TEST] tiny README download OK
[RESULT] ready for production
```

Never display secret values.

---

## 40. Error UX

Do not show only Python tracebacks to normal users.

Translate known errors into readable GUI messages.

Examples:

```text
Workflow invalid
Hugging Face authentication failed
Model source unresolved
Insufficient local disk
Custom node source unresolved
ComfyUI failed to start
Tunnel failed
```

Provide optional expandable technical details/log tail.

---

## 41. Phase 1 production boundary

For this phase Codex should implement the production pipeline architecture and make it functional enough to:

```text
resolve
download
install
launch ComfyUI
```

However the MAIN testing objective is the safe TEST path.

Codex must NOT need to actually download the full H3 payload on the local developer machine to consider Phase 1 tests successful.

Full H3 production validation happens later on Colab.

---

## 42. Acceptance flow — local PC

The user should be able to do:

```bash
git clone <project>
cd comfy-workflow-bootstrapper

python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

python scripts/run_app.py
```

Browser opens.

Then:

```text
TEST
↓
workflow list appears
↓
select h3_t2v.json
↓
Analyze workflow
↓
requirements appear
↓
Run test
↓
real HF metadata checks
↓
tiny download
↓
large downloads blocked
↓
READY FOR PRODUCTION
```

No H3 weight download.

---

## 43. Acceptance flow — Colab

The user opens:

```text
Comfy_Workflow_Bootstrapper_Colab.ipynb
```

Runs cells.

Notebook:

```text
mounts Drive
clones Git project
installs requirements
starts Gradio
```

GUI appears.

User chooses:

```text
PRODUCTION
```

then selects:

```text
h3_t2v.json
```

System:

```text
runs safety/preflight
shows plan
user confirms
installs ComfyUI
installs custom nodes
downloads models to /content
starts ComfyUI
registers/loads selected workflow
shows Open ComfyUI
```

---

## 44. Critical test/production invariant

The exact same:

```text
WorkflowScanner
Resolver
SecretLoader
DownloadPlanner
ModelDownloader
Lockfile
```

must be used in TEST and PRODUCTION.

The difference is policy:

```text
TEST:
  metadata + tiny payload only
  large downloads blocked

PRODUCTION:
  actual required downloads allowed after confirmation
```

Do not write duplicate test-only versions of the production logic.

---

## 45. Codex implementation order

Implement in this order:

```text
1. data models + errors
2. workflow directory scanner
3. workflow parser/scanner
4. resolver
5. secret loader
6. Hugging Face metadata + downloader abstraction
7. safety interlock
8. download planner
9. lockfile
10. pytest suite
11. real tiny HF contract tests
12. Gradio state/UI
13. local app launcher
14. production installers/launchers
15. thin Colab notebook
16. ComfyUI workflow registration/auto-open integration
```

Tests should be written as each component is implemented.

---

## 46. What Codex should NOT do

Do not:

```text
put all logic into Colab
require manual model lists
download full H3 during local tests
store weights on Drive
print the HF token
guess unknown model URLs
install arbitrary Git repositories from fuzzy matches
start production download before showing a plan
make the UI test path use different business logic from production
```

---

## 47. Definition of Phase 1 done

Phase 1 is complete when:

```text
Git project exists
local Gradio GUI works
mode selection works
workflow folder scanning works
workflow selection works
JSON analysis works
known H3 dependencies resolve
known/unknown custom nodes are classified
HF secret handling works safely
real HF metadata tests work
real tiny download works
large model download blocker works
pytest suite passes
test_report.json is generated
TEST mode downloads 0 bytes of large H3 weights
PRODUCTION pipeline is wired to the same core services
thin Colab notebook clones project and launches the GUI
```

The full 44+ GB H3 production download is NOT required on the local development machine for Phase 1 completion.

---

---

# PART II — Complete technical requirements, model registry, storage, testing, and Colab behavior

The following sections supplement Part I with the full implementation-level requirements. They are mandatory unless Part I explicitly supersedes a UX detail.

## 1. Non-negotiable storage rule

The user's Google Drive capacity is limited.

Therefore:

> **Never store large model weights or Hugging Face caches on Google Drive by default.**

A fresh Colab runtime deleting model weights is expected.

The notebook should reconstruct them from the workflow + lockfile on the next session.

Persist only small or explicitly selected assets.

Good Drive content:

```text
workflow JSON
resolved_environment.json
model_registry_overrides.json
small config
selected input media
selected final outputs
```

Bad Drive content:

```text
21 GB diffusion model
16 GB text encoder
Hugging Face cache
ComfyUI runtime
temporary generation files
entire model directory
```

---

## 2. Core architecture

Implement approximately this pipeline:

```text
                 WORKFLOW.JSON
                      │
                      ▼
             WorkflowLoader/Validator
                      │
                      ▼
              WorkflowScanner
                      │
       ┌──────────────┴──────────────┐
       ▼                             ▼
CustomNodeRequirements        ModelRequirements
       │                             │
       ▼                             ▼
CustomNodeResolver             ModelResolver
       │                             │
       └──────────────┬──────────────┘
                      ▼
                 DownloadPlan
                      │
                      ▼
               RuntimePreflight
           GPU / RAM / VRAM / DISK
                      │
                      ▼
                 EnvironmentBuilder
         ┌────────────┴────────────┐
         ▼                         ▼
 install node code          download weights
         │                         │
         └────────────┬────────────┘
                      ▼
          resolved_environment.json
                      │
                      ▼
                 Start ComfyUI
                      │
                      ▼
                 Load workflow
```

The workflow represents the desired ComfyUI environment.

---

## 3. Deliverables

Create:

```text
MiniMax_H3_ComfyUI_Workflow_Bootstrapper_Colab.ipynb
```

The notebook must support these persistent metadata files:

```text
resolved_environment.json
model_registry_overrides.json
```

It must also support an optional Hugging Face token file named:

```text
secret
```

described in detail later.

---

## 4. Filesystem layout

Use:

```text
/content/
├── ComfyUI/
│   ├── custom_nodes/
│   ├── models/
│   │   ├── checkpoints/
│   │   ├── diffusion_models/
│   │   ├── text_encoders/
│   │   ├── vae/
│   │   ├── loras/
│   │   ├── controlnet/
│   │   ├── upscale_models/
│   │   └── ...
│   ├── input/
│   ├── output/
│   └── temp/
│
├── hf_cache/
│
├── workflow_bootstrap/
│   ├── workflows/
│   ├── manifests/
│   ├── logs/
│   └── downloads/
│
└── ...

/content/drive/MyDrive/
└── ComfyUI-Colab/
    ├── workflows/
    ├── environments/
    ├── resolver_overrides/
    ├── inputs/
    ├── outputs/
    ├── config/
    └── secret
```

`secret` may instead live next to the selected workflow/lockfile. The notebook must resolve it safely.

## Hard rules

Do not:

- clone ComfyUI into Drive;
- symlink the runtime model directories to Drive;
- put `HF_HOME` on Drive;
- use Drive as ComfyUI temp storage;
- use Drive as automatic overflow;
- continuously mirror `/content/ComfyUI/output` to Drive;
- copy Hugging Face blobs to Drive;
- write authentication tokens into notebook cells or lockfiles.

Default:

```text
ComfyUI             -> /content
custom nodes        -> /content
models              -> /content
Hugging Face cache  -> /content
temporary files     -> /content
outputs             -> /content
workflow metadata   -> Drive optionally
selected outputs    -> Drive optionally
```

---

## 5. Configuration cell

Create a single obvious configuration cell near the top.

Suggested config:

```python
USE_GOOGLE_DRIVE = True

DRIVE_PROJECT_DIR = "/content/drive/MyDrive/ComfyUI-Colab"

COMFY_DIR = "/content/ComfyUI"
HF_HOME = "/content/hf_cache"
BOOTSTRAP_DIR = "/content/workflow_bootstrap"

COMFY_REF = "master"
COMFY_PORT = 8188

WORKFLOW_SOURCE = "upload"
# "upload" | "drive" | "url"

WORKFLOW_PATH = None

PERSIST_WORKFLOWS_TO_DRIVE = True
PERSIST_ENVIRONMENT_LOCKFILE = True
PERSIST_OUTPUTS_TO_DRIVE = False

AUTO_INSTALL_CUSTOM_NODES = True
AUTO_DOWNLOAD_RESOLVED_MODELS = True

STRICT_UNRESOLVED_REQUIREMENTS = True

ENABLE_FAST_DISK = True
ALLOW_TORCH_REINSTALL = False

MODEL_MODE = "auto"

ENABLE_H3_R2V = False
ENABLE_OPTIONAL_COMMUNITY_MODELS = False

TUNNEL_PROVIDER = "cloudflare"

# Hugging Face authentication
HF_SECRET_FILENAME = "secret"
HF_TOKEN_REQUIRED = False
```

Do not hardcode the actual Hugging Face token anywhere.

---

## 6. Hugging Face secret/token handling — IMPORTANT

The user has a file named:

```text
secret
```

in the same persistent project/workflow folder.

It contains the Hugging Face token.

The notebook must support this safely.

## Supported file content

Accept either:

```text
hf_xxxxxxxxxxxxxxxxx
```

or:

```text
HF_TOKEN=hf_xxxxxxxxxxxxxxxxx
```

Optionally also tolerate:

```text
HUGGINGFACE_TOKEN=hf_xxxxxxxxxxxxxxxxx
```

Strip surrounding whitespace.

Reject empty content.

Do not display the full token.

## Secret discovery order

When a workflow or lockfile path is known, search:

```text
<workflow directory>/secret
<lockfile directory>/secret
<DRIVE_PROJECT_DIR>/secret
```

Then optionally support a manually configured local path.

Do not recursively search the entire Drive.

Do not copy the secret into `/content` unless technically necessary.

Prefer reading it directly into process memory.

## Security rules

NEVER:

- print the token;
- include the token in a traceback intentionally;
- include it in shell command text;
- save it in `resolved_environment.json`;
- save it in `model_registry_overrides.json`;
- save it in logs;
- save it in workflow metadata;
- commit it into Git;
- send it to unrelated endpoints;
- echo environment variables containing it.

Do not run:

```bash
echo $HF_TOKEN
```

Do not put:

```text
?token=...
```

into a logged URL.

## Preferred use

Prefer Python APIs:

```python
from huggingface_hub import hf_hub_download

hf_hub_download(
    repo_id=...,
    filename=...,
    token=hf_token,
    ...
)
```

The token should stay inside Python process memory.

If a subprocess absolutely needs authentication, pass the token through its environment dictionary and do not interpolate it into command-line arguments.

## Logging

Status output may say:

```text
Hugging Face authentication:
  secret file: found
  token: loaded
```

or:

```text
Hugging Face authentication:
  secret file: not found
  anonymous downloads: enabled
```

Never print token prefix beyond perhaps a generic masked representation such as:

```text
hf_********
```

Prefer not to print even that.

## Missing token behavior

If the model is public:

```text
continue anonymously
```

If the model is private/gated and authentication is required:

```text
stop that requirement with a readable authentication error
```

For example:

```text
Authentication required for:
  repo: owner/model

Expected secret file:
  /content/drive/MyDrive/ComfyUI-Colab/secret

The token was not printed or stored.
```

## Invalid token behavior

If Hugging Face returns 401/403:

- do not retry endlessly;
- identify the affected repository/file;
- tell the user the secret appears missing, invalid, or lacks permission;
- never display the secret.

---

## 7. Workflow input UX

Support at least three modes.

## A. Browser upload

Use Colab upload utilities.

Store uploaded workflow temporarily under:

```text
/content/workflow_bootstrap/workflows/
```

If persistence is enabled, optionally copy the JSON to:

```text
/content/drive/MyDrive/ComfyUI-Colab/workflows/
```

## B. Google Drive workflow

Allow:

```python
WORKFLOW_SOURCE = "drive"
WORKFLOW_PATH = "/content/drive/MyDrive/ComfyUI-Colab/workflows/example.json"
```

## C. Workflow URL

Optionally allow a raw JSON URL.

Validate content before trusting it.

The workflow's own embedded URLs must not automatically be trusted as executable code sources.

---

## 8. Workflow validation

Before requirement analysis:

- parse JSON;
- detect a plausible ComfyUI workflow shape;
- count nodes;
- identify workflow format/version when possible;
- preserve the original;
- compute SHA-256.

Print:

```text
Workflow
--------
File: my_workflow.json
Nodes: 47
SHA-256: ...
Format: ComfyUI workflow
```

Reject unrelated/invalid JSON with an actionable error.

---

## 9. Workflow scanner

Implement a scanner that extracts likely requirements.

Scan for:

- node class/type;
- package metadata;
- custom-node identifiers;
- checkpoint selections;
- diffusion model selections;
- LoRAs;
- VAEs;
- text encoders / CLIP;
- ControlNets;
- upscale models;
- audio/video models;
- filename-like widget values;
- obvious model paths.

Do not assume one fixed workflow JSON shape.

Use layered heuristics.

Return normalized data.

Example:

```python
@dataclass
class ModelRequirement:
    filename: str
    category: str | None
    source_node_id: str | None
    source_node_type: str | None
    raw_value: object
```

And:

```python
@dataclass
class NodeRequirement:
    node_type: str
    package_name: str | None
    repository: str | None
```

---

## 10. Critical rule: filename is not provenance

A workflow may contain:

```text
foo.safetensors
```

without telling us where `foo.safetensors` comes from.

Therefore:

```text
workflow filename != download source
```

Never fabricate a URL.

Never fuzzy-match to an arbitrary similarly named model and download it automatically.

A model is downloadable only when its source has been resolved with adequate confidence.

---

## 11. Model resolver layers

Resolve model requirements in this order:

```text
1. Matching environment lockfile
2. Built-in trusted registry
3. User resolver overrides
4. Trusted package/Manager metadata where available
5. Optional explicit online resolution
6. UNRESOLVED
```

The implementation may reorder built-in vs lockfile if technically cleaner, but deterministic lockfile reconstruction must be preferred once established.

Each resolved model should include:

```python
{
    "filename": "...",
    "category": "...",
    "source_type": "huggingface",
    "repo": "...",
    "repo_path": "...",
    "destination": "...",
    "size_bytes": ...,
    "sha256": "...",
    "trust": "official"
}
```

---

## 12. Built-in trusted MiniMax H3 registry

Ship a small curated built-in registry for the official H3 golden path.

Do not download the full Hugging Face repository.

Official repository:

```text
Comfy-Org/MiniMax-H3
```

## T2V/I2V diffusion — preferred

```text
diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors
```

Approximate size:

```text
21 GB
```

Use only when compatible with the current PyTorch/CUDA environment.

## T2V/I2V diffusion — official fallback

```text
diffusion_models/minimax_h3_fl2va_pruned_fp8_scaled.safetensors
```

Approximate size:

```text
21 GB
```

## Text encoder

```text
text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors
```

Approximate size:

```text
15.7 GB
```

## Video VAE

```text
vae/minimax_h3_video_vae_fp16.safetensors
```

Approximate size:

```text
5.21 GB
```

## Audio VAE

```text
vae/minimax_h3_audio_vae_fp32.safetensors
```

Approximate size:

```text
605 MB
```

## T2V/I2V Turbo LoRA

```text
loras/minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors
```

Approximate size:

```text
1.96 GB
```

Approximate working set:

```text
diffusion       ~21.00 GB
text encoder    ~15.70 GB
video VAE        ~5.21 GB
audio VAE        ~0.61 GB
turbo LoRA       ~1.96 GB
--------------------------------
models total    ~44.5 GB
```

This does not include ComfyUI, caches, temp, custom-node dependencies, inputs or outputs.

---

## 13. Known H3 SHA-256 values

Allow optional integrity verification.

Known values from the previous verified specification:

```text
minimax_h3_fl2va_pruned_int8_convrot.safetensors
e889202c41dafb67b10d67b97f0d8541508036a6090af23425a5c2615d03c47a

qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors
35a88d51044231fe332301d7a62aa81e3f2cba62febeb446e2c1e3e0ef76f2c6

minimax_h3_video_vae_fp16.safetensors
7c1f131492e7eddacaac9069a61b81bdd39de5cc96561e677c5eab1cdce5e522

minimax_h3_audio_vae_fp32.safetensors
8e505d95dd1561d47abd43d4238fd40d9bb1ae9e147ed0a4cba778d76ae4db48

minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors
2339acdf19bfe123f46b971ea35d367a84adb85de43627e1eceafa5a5b2b111e
```

Full-file hashing of 20 GB files should not run on every notebook execution by default.

---

## 14. R2V is separate

T2V/I2V use:

```text
fl2va
```

R2V uses:

```text
ref2va
```

Do not automatically download the extra R2V diffusion model.

Default:

```python
ENABLE_H3_R2V = False
```

If the uploaded workflow references R2V resources, detect them and show the extra storage cost.

Never silently add another ~21 GB download.

---

## 15. User model resolver overrides

Support:

```text
model_registry_overrides.json
```

Example:

```json
{
  "4x_CustomUpscaler.pth": {
    "source_type": "huggingface",
    "repo": "owner/repo",
    "repo_path": "models/4x_CustomUpscaler.pth",
    "destination": "models/upscale_models"
  }
}
```

or:

```json
{
  "custom_model.safetensors": {
    "source_type": "url",
    "url": "https://example.com/custom_model.safetensors",
    "destination": "models/custom"
  }
}
```

User overrides must be labeled:

```text
trust = user_override
```

If an override replaces a built-in official mapping, show that fact clearly.

Do not expose the Hugging Face token in override files.

---

## 16. Unresolved resources

If source cannot be determined:

```text
UNRESOLVED
```

Example:

```text
[UNRESOLVED]
filename: mystery_model.safetensors
node: SomeModelLoader
node id: 37
reason: source repository not known
```

Do not guess.

If:

```python
STRICT_UNRESOLVED_REQUIREMENTS = True
```

block the final installation/run step until required unresolved resources are handled.

The notebook may still install already safely resolved prerequisites only if the user explicitly chooses such behavior; default should favor one clear plan before giant downloads.

---

## 17. Custom node resolution

Detect nodes not provided by native ComfyUI.

Use current ComfyUI/ComfyUI-Manager metadata/mechanisms where appropriate.

Preferred mapping:

```text
node type
↓
known Manager package
↓
repository
↓
specific commit when lockfile exists
```

Do not install arbitrary GitHub repositories from fuzzy search alone.

Only install:

- nodes referenced by the workflow;
- or nodes explicitly requested by the user.

---

## 18. Custom node runtime storage

Install custom-node code to:

```text
/content/ComfyUI/custom_nodes/
```

Do not make Drive the active `custom_nodes` folder.

Node repositories are relatively small and can be reconstructed.

For each required node package:

- clone if missing;
- checkout lockfile commit when available;
- install its dependencies;
- capture current commit;
- record it in lockfile;
- show readable errors.

---

## 19. resolved_environment.json

This is a central feature.

After successful resolution, generate:

```text
resolved_environment.json
```

It should let a fresh Colab runtime reconstruct the environment without rediscovering every dependency.

Suggested schema:

```json
{
  "schema_version": 1,

  "workflow": {
    "filename": "my_workflow.json",
    "sha256": "...",
    "node_count": 47
  },

  "comfyui": {
    "git_ref": "master",
    "commit": "..."
  },

  "custom_nodes": [
    {
      "name": "ComfyUI-KJNodes",
      "repo": "https://github.com/...",
      "commit": "..."
    }
  ],

  "models": [
    {
      "filename": "minimax_h3_fl2va_pruned_int8_convrot.safetensors",
      "category": "diffusion_models",
      "source_type": "huggingface",
      "repo": "Comfy-Org/MiniMax-H3",
      "repo_path": "diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors",
      "destination": "models/diffusion_models",
      "size_bytes": 0,
      "sha256": "...",
      "trust": "official",
      "requires_auth": false
    }
  ],

  "runtime_policy": {
    "weights_persisted_to_drive": false,
    "hf_cache_persisted_to_drive": false,
    "outputs_persisted_by_default": false
  }
}
```

## Secret exclusion

The lockfile must NEVER contain:

```text
HF token
secret contents
Authorization header
temporary signed URL containing credentials
```

It may contain only:

```json
{
  "authentication": {
    "huggingface_secret_expected": true
  }
}
```

if useful.

---

## 20. Lockfile reconstruction

Support:

```python
restore_environment(lockfile_path)
```

A fresh runtime should do:

```text
mount Drive
↓
read lockfile
↓
read secret into memory
↓
clone exact/current compatible ComfyUI
↓
install locked custom nodes
↓
download missing model files
↓
verify environment
↓
start ComfyUI
```

The big weights disappear with Colab.

The tiny lockfile survives.

This is the intended replacement for persisting tens of GB to Drive.

---

## 21. Workflow/lockfile matching

Fingerprint the workflow using SHA-256.

If lockfile workflow hash matches:

```text
use lockfile deterministically
```

If not:

```text
scan new workflow
resolve new requirements
show environment diff
write new/update lockfile
```

Example:

```text
Environment diff

Added:
+ ComfyUI-KJNodes
+ new_lora.safetensors

Removed from workflow:
- old_upscaler.pth

Unchanged:
= MiniMax H3 diffusion
= H3 video VAE
```

Do not automatically delete removed local resources.

Cleanup must be explicit.

---

## 22. Runtime diagnostics

Before any giant downloads show:

- GPU name;
- VRAM;
- NVIDIA driver;
- PyTorch version;
- `torch.version.cuda`;
- total RAM;
- available RAM;
- `/content` total/free disk;
- Drive free space when mounted;
- selected H3 profile;
- required new download size;
- disk safety margin;
- Hugging Face authentication status without revealing token.

Example:

```text
Runtime
-------
GPU: NVIDIA L4
VRAM: 22.5 GB
RAM: 50.9 GB
Free /content: 91.2 GB

Authentication
--------------
Hugging Face secret: found
Token loaded: yes

Drive policy
------------
Models on Drive: NO
HF cache on Drive: NO
Outputs persisted automatically: NO
```

---

## 23. Disk preflight

Calculate:

```text
missing model payload
+ likely download/temp overhead
+ safety margin
```

Use at least:

```text
15 GB safety margin
```

For an official ~44.5 GB H3 set:

```text
hard floor: ~60 GB local free disk
prefer: 65+ GB
```

Compute using actual missing files when possible.

If insufficient:

```text
STOP BEFORE DOWNLOAD
```

Do not redirect models to Drive.

Display:

```text
free local disk
required local disk
largest files
recommended action
```

---

## 24. ComfyUI installation

Clone:

```text
https://github.com/Comfy-Org/ComfyUI
```

to:

```text
/content/ComfyUI
```

Requirements:

- safe first clone;
- safe rerun/update;
- configurable Git ref;
- log final commit;
- verify version >= 0.30.0 for native H3;
- install minimal required dependencies;
- no unrelated giant custom-node pack.

Use native H3 nodes.

---

## 25. PyTorch/CUDA compatibility policy

Default:

```python
ALLOW_TORCH_REINSTALL = False
```

Do not blindly replace the Colab PyTorch/CUDA environment.

For H3 `MODEL_MODE = "auto"`:

1. inspect current PyTorch/CUDA;
2. select official `int8_convrot` only when compatible;
3. otherwise use the official compatible fallback;
4. explain why;
5. fail clearly if runtime is unrealistic.

Stability beats theoretical optimization.

---

## 26. Hugging Face download implementation

Set:

```python
HF_HOME = "/content/hf_cache"
```

and equivalent environment config.

Prefer:

```python
hf_hub_download(...)
```

with explicit:

```text
repo_id
filename
local_dir / destination
token
```

Do not download entire repositories.

Do not call unrestricted:

```python
snapshot_download("Comfy-Org/MiniMax-H3")
```

If `snapshot_download` is ever used, strict allow-patterns are mandatory.

Requirements:

- explicit file manifest;
- resumable behavior when supported;
- skip already-valid files;
- preserve desired ComfyUI folder structure;
- avoid a second full cached copy when practical;
- report progress;
- never write token into log output.

---

## 27. Download plan UX

Before executing downloads, print a plan like:

```text
COMFYUI WORKFLOW BOOTSTRAP PLAN

Workflow:
  cinematic_h3.json

Custom nodes:
  [PRESENT] native ComfyUI
  [MISSING] ComfyUI-KJNodes
  [MISSING] VideoHelperSuite

Models:
  [MISSING] H3 diffusion       21.0 GB
  [MISSING] Qwen encoder       15.7 GB
  [MISSING] H3 video VAE        5.2 GB
  [MISSING] H3 audio VAE        0.6 GB
  [MISSING] H3 Turbo LoRA       2.0 GB

Unresolved:
  none

New payload:
  ~44.5 GB

Local free disk:
  89.3 GB

Required with safety margin:
  ~59.5 GB

Hugging Face authentication:
  secret found

Model weights on Google Drive:
  NO

Preflight:
  PASS
```

This preview is mandatory before giant downloads.

---

## 28. Requirement states

Use clear states:

```text
PRESENT
RESOLVED_MISSING
UNRESOLVED
OPTIONAL
INCOMPATIBLE
FAILED
```

Example:

```text
[PRESENT]          minimax_h3_video_vae_fp16.safetensors
[RESOLVED_MISSING] ComfyUI-KJNodes
[UNRESOLVED]       weird_model.safetensors
[OPTIONAL]         R2V model
[INCOMPATIBLE]     H3 int8_convrot on current runtime
```

---

## 29. Memory strategy

ComfyUI supports:

```text
--fast-disk
```

When:

```python
ENABLE_FAST_DISK = True
```

launch with:

```bash
python main.py --listen 0.0.0.0 --port 8188 --fast-disk
```

Generate launch flags programmatically.

Do not blindly add obsolete low-VRAM flags.

If OOM:

- reduce resolution;
- reduce duration;
- use H3 Turbo mode;
- restart server/runtime;
- use validated current low-VRAM options only;
- request a stronger Colab runtime.

---

## 30. H3 generation defaults

Start conservatively.

Useful H3 behavior to document:

```text
resolution grid: multiples of 32
native 16:9 example: 1344x768
fps: 24
standard workflow: around 20 steps
Turbo workflow: around 8 steps
```

Do not make the first validation generation an enormous long 2K video.

The first test should confirm that the environment works.

---

## 31. Official workflow templates

Allow downloading current official templates:

```text
video_minimax_h3_t2v.json
video_minimax_h3_i2v.json
video_minimax_h3_r2v.json
```

Use these mainly for:

- known-good resolver testing;
- user fallback;
- sanity checks.

User-uploaded workflow remains primary.

---

## 32. Input policy

Working input:

```text
/content/ComfyUI/input
```

Persistent selected source media may live in:

```text
/content/drive/MyDrive/ComfyUI-Colab/inputs/
```

Copy selected files locally before generation when practical.

Do not force huge direct Drive I/O during generation.

---

## 33. Output policy

Default:

```python
PERSIST_OUTPUTS_TO_DRIVE = False
```

ComfyUI output:

```text
/content/ComfyUI/output
```

Provide helpers:

```python
list_recent_outputs()
copy_output_to_drive(filename)
copy_latest_output_to_drive()
copy_selected_outputs_to_drive([...])
```

Do not persist:

- temp frames;
- cache;
- every intermediate output.

Only explicitly selected final results should consume Drive space by default.

---

## 34. ComfyUI server launch

Start at:

```text
0.0.0.0:8188
```

Requirements:

- background process;
- logs under `/content/workflow_bootstrap/logs/`;
- wait for port health;
- prevent duplicate servers;
- restart helper;
- log tail on failure.

---

## 35. Tunnel

Preferred:

```text
Cloudflare Quick Tunnel
```

Requirements:

- start only after ComfyUI health check;
- clearly print URL;
- avoid duplicate tunnel processes;
- provide restart helper.

Warn:

```text
A public quick-tunnel URL may expose the ComfyUI instance to anyone who has the URL.
```

Optional ngrok may exist but must not be required.

---

## 36. Notebook cell structure

Suggested cells:

## Cell 0 — Overview

Explain:

```text
workflow -> analyze -> resolve -> download/install -> launch
```

and:

```text
Drive stores metadata, not giant weights.
```

## Cell 1 — Configuration

All settings.

## Cell 2 — Mount Drive

Optional.

## Cell 3 — Locate/load Hugging Face secret

Load token into memory only.

## Cell 4 — Runtime diagnostics

GPU / VRAM / RAM / CUDA / PyTorch / disk.

## Cell 5 — Install bootstrap dependencies

Minimal tooling.

## Cell 6 — Select/upload workflow

Upload / Drive / URL.

## Cell 7 — Validate/fingerprint workflow

SHA-256.

## Cell 8 — Scan workflow requirements

Nodes + models.

## Cell 9 — Resolve custom nodes

Manager/trusted registry.

## Cell 10 — Resolve models

Lockfile / built-in registry / overrides.

## Cell 11 — Show unresolved requirements

Strict-mode checkpoint.

## Cell 12 — Build download/install plan

Display sizes/destinations.

## Cell 13 — Runtime compatibility + disk preflight

Fail early.

## Cell 14 — Install/update ComfyUI

Native H3.

## Cell 15 — Install required custom nodes

Only required packages.

## Cell 16 — Download missing models

Authenticated where necessary.

## Cell 17 — Verify environment

Files + nodes + ComfyUI.

## Cell 18 — Generate/update resolved_environment.json

Persist small file if enabled.

## Cell 19 — Start ComfyUI

Memory-conscious launch.

## Cell 20 — Start tunnel

Print URL.

## Cell 21 — Output helpers

Copy only selected files.

## Cell 22 — Diagnostics/cleanup

Explicit local cleanup.

---

## 37. Secret lifecycle in notebook

Implement something similar to:

```python
def load_hf_token(secret_path: Path | None) -> str | None:
    ...
```

Requirements:

- token only returned in memory;
- trim whitespace;
- parse raw token or `KEY=value`;
- validate obvious format without being overly restrictive;
- never print returned string.

After loading, status:

```text
HF token: loaded from secret file
```

not:

```text
HF token: hf_abcd...
```

If possible, avoid leaving a global variable visible in normal notebook output.

A variable existing in Python memory is acceptable.

Do not write it to disk.

---

## 38. Idempotency

Rerunning cells should not:

- clone ComfyUI twice;
- clone a custom-node repo twice;
- download a valid model twice;
- create nested model directories;
- spawn duplicate ComfyUI servers;
- spawn duplicate tunnels;
- generate endless lockfile copies;
- overwrite outputs unexpectedly;
- alter the secret file.

---

## 39. Cleanup helpers

Show disk diagnostics:

```bash
du -sh /content/ComfyUI
du -sh /content/ComfyUI/models
du -sh /content/ComfyUI/custom_nodes
du -sh /content/hf_cache
du -sh /content/ComfyUI/output
df -h /content
```

Provide:

```python
delete_local_outputs()
delete_hf_cache()
delete_local_models()
delete_custom_nodes()
reset_ephemeral_environment()
```

Destructive helpers must require explicit execution.

NEVER delete:

```text
Drive workflow
Drive lockfile
Drive secret
Drive resolver overrides
Drive selected outputs
```

unless explicitly coded/requested separately.

---

## 40. Failure handling

## Invalid workflow

Readable parse/validation failure.

## Unknown custom node

Show:

```text
node class
node id
resolution status
```

## Unknown model source

Show:

```text
filename
loader node
UNRESOLVED
```

No guessing.

## No GPU

Abort H3 setup.

## Insufficient local disk

Abort before giant downloads.

Do not offer Drive as automatic overflow.

## Hugging Face token missing

Public model:

```text
try anonymous
```

Gated/private model:

```text
authentication required
```

Show expected secret location without revealing token.

## Hugging Face token invalid

Report 401/403 generically.

Never show secret.

## Node installation failure

Show repository and relevant log tail.

## Interrupted model download

Allow rerun/resume.

## ComfyUI startup failure

Show server log tail.

## Tunnel failure

Leave local ComfyUI alive and allow tunnel restart.

---

## 41. Trust model

Classify resources as:

```text
official
known
user_override
community
unknown
```

Only automatic-install/download high-confidence sources.

For custom code especially:

- do not install from fuzzy name similarity alone;
- prefer ComfyUI Manager metadata;
- prefer lockfile;
- require explicit mapping otherwise.

Workflow-embedded arbitrary URLs are not automatically trusted.

---

## 42. Generic future extensibility

MiniMax H3 is the first built-in model family.

Scanner/resolver architecture should permit future mappings for:

```text
Flux
WAN
SDXL
ControlNet
IPAdapter
SAM
Florence
RIFE
upscalers
LoRAs
audio/video helper models
```

Do not hardcode the whole notebook around exactly five H3 filenames.

---

## 43. Suggested internal components

A sensible implementation could define:

```text
WorkflowLoader
WorkflowScanner

Requirement
ModelRequirement
NodeRequirement

BuiltinModelRegistry
OverrideRegistry
ModelResolver
CustomNodeResolver

EnvironmentLockfile
DownloadPlanner
RuntimeDiagnostics
DiskPreflight

ComfyInstaller
CustomNodeInstaller
ModelDownloader

ComfyLauncher
TunnelLauncher
OutputManager

SecretLoader
```

Do not over-engineer into a large external package.

A utility module generated by notebook cells is acceptable.

---

## 44. Acceptance criteria

The notebook is complete only when all are true.

## Workflow-driven behavior

- [ ] User can upload/select a workflow JSON.
- [ ] JSON is validated and fingerprinted.
- [ ] Model filenames are extracted where identifiable.
- [ ] Missing custom nodes are detected.
- [ ] Trusted custom-node packages can be resolved.
- [ ] Official H3 dependencies resolve correctly.
- [ ] Unknown models remain explicitly unresolved.
- [ ] A plan is displayed before large downloads.
- [ ] A small lockfile is generated.
- [ ] A fresh runtime can reconstruct from lockfile.

## Secret/authentication

- [ ] `secret` is discovered from the workflow/project folder.
- [ ] Raw `hf_...` format works.
- [ ] `HF_TOKEN=hf_...` format works.
- [ ] Token is not printed.
- [ ] Token is not written to logs.
- [ ] Token is not included in lockfiles.
- [ ] Token is not copied into Drive by the notebook.
- [ ] Public models can download anonymously if no token exists.
- [ ] Gated/private auth failures are readable and safe.

## Storage

- [ ] H3 weights do not default to Drive.
- [ ] HF cache does not default to Drive.
- [ ] ComfyUI runtime is `/content`.
- [ ] custom node runtime is `/content`.
- [ ] temp is `/content`.
- [ ] outputs are local by default.
- [ ] workflows/lockfiles can persist to Drive.

## H3

- [ ] Native ComfyUI H3 support is used.
- [ ] ComfyUI >= 0.30.0 is verified.
- [ ] T2V/I2V use `fl2va`.
- [ ] R2V uses separate `ref2va`.
- [ ] R2V extra downloads are not automatic.
- [ ] INT8 convrot is selected only when compatible.
- [ ] official fallback is supported.
- [ ] text encoder, VAEs and Turbo LoRA paths are correct.

## Reliability

- [ ] Disk preflight happens before giant downloads.
- [ ] No source URL is invented.
- [ ] custom repos are not installed from fuzzy matching alone.
- [ ] setup cells are idempotent.
- [ ] duplicate servers/tunnels are prevented.
- [ ] interrupted downloads can resume/retry safely.

---

## 45. Test plan

## Test A — official MiniMax H3 T2V workflow

Input:

```text
video_minimax_h3_t2v.json
```

Expected:

```text
H3 requirements detected
official sources resolved
~44.5 GB payload plan depending on current profile
disk preflight
models downloaded only into /content
ComfyUI starts
lockfile generated
```

## Test B — secret present

Place:

```text
/content/drive/MyDrive/ComfyUI-Colab/secret
```

with:

```text
HF_TOKEN=hf_xxxxxxxxx
```

Expected:

```text
secret detected
token loaded into memory
token never printed
authenticated Hugging Face downloads succeed
lockfile contains no token
```

## Test C — no secret, public models

Expected:

```text
anonymous download attempted
public H3 files succeed
```

## Test D — invalid secret

Expected:

```text
401/403 handled
repo/file identified
token itself never shown
```

## Test E — custom workflow with known custom node

Expected:

```text
missing node detected
trusted package resolved
package installed
exact commit written to lockfile
```

## Test F — unknown model

Input workflow references:

```text
totally_unknown_model.safetensors
```

Expected:

```text
UNRESOLVED
no guessed download
strict mode blocks final install/run
```

## Test G — restore on fresh session

Drive contains:

```text
workflow JSON
resolved_environment.json
secret
```

`/content` is empty.

Expected:

```text
token loaded
ComfyUI rebuilt
custom nodes rebuilt
models redownloaded to /content
workflow becomes runnable
```

## Test H — insufficient local disk

Expected:

```text
download plan shown
preflight fails
no large download begins
Drive is not used as overflow
```

## Test I — modified workflow

Expected:

```text
new SHA
environment diff
new requirements resolved
lockfile updated
```

---

## 46. Recommended UX: two main buttons/cells

The notebook should make the advanced machinery feel simple.

Conceptually the user should mostly do:

```python
workflow = select_or_upload_workflow()
```

then:

```python
plan = prepare_workflow(workflow)
```

which scans/resolves/displays the plan.

Then:

```python
install_workflow_requirements(plan)
```

and finally:

```python
start_comfyui()
```

A separate fast path:

```python
restore_environment("/path/to/resolved_environment.json")
```

should reconstruct an already-resolved setup.

---

## 47. Key conceptual rule

The persistent asset is NOT the model directory.

The persistent asset is:

```text
workflow.json
+
resolved_environment.json
+
model_registry_overrides.json (only when needed)
+
secret (user-owned authentication file)
```

Those tiny files describe how to recreate the temporary runtime.

The heavy runtime is disposable:

```text
/content/ComfyUI
/content/ComfyUI/models
/content/hf_cache
```

This is intentional.

---

## 48. Current authoritative starting references

Before implementation, verify current upstream behavior against:

## ComfyUI MiniMax H3 docs

```text
https://docs.comfy.org/tutorials/video/minimax/minimax-h3
```

## ComfyUI repository

```text
https://github.com/Comfy-Org/ComfyUI
```

## Official H3 ComfyUI weights

```text
https://huggingface.co/Comfy-Org/MiniMax-H3
```

## Official workflow templates

```text
https://github.com/Comfy-Org/workflow_templates/blob/main/templates/video_minimax_h3_t2v.json
https://github.com/Comfy-Org/workflow_templates/blob/main/templates/video_minimax_h3_i2v.json
https://github.com/Comfy-Org/workflow_templates/blob/main/templates/video_minimax_h3_r2v.json
```

## Current ComfyUI CLI

```text
https://github.com/Comfy-Org/ComfyUI/blob/master/comfy/cli_args.py
```

Do not copy assumptions from outdated notebooks when current official behavior differs.

---

## 50. Mandatory download test harness — NO LARGE DOWNLOADS BY DEFAULT

The notebook/project is NOT considered complete unless the entire model download apparatus is tested without requiring the developer/user to download the full MiniMax H3 payload.

Codex must implement a dedicated test harness.

The default test suite must verify as much of the real production download path as possible while transferring only tiny files / metadata.

The intended command/cell is conceptually:

```python
run_download_test_suite()
```

Expected final status:

```text
DOWNLOAD TEST SUITE
===================

[PASS] offline downloader unit tests
[PASS] secret loading
[PASS] secret redaction / no token leakage
[PASS] destination path validation
[PASS] partial-file recovery simulation
[PASS] disk preflight
[PASS] lockfile/model manifest resolution
[PASS] real Hugging Face metadata access
[PASS] real tiny-file authenticated download
[PASS] real MiniMax H3 dry-run
[PASS] large-download guard

Full MiniMax H3 weights downloaded: NO
```

This test suite is mandatory.

---

## 51. Test levels

Implement four distinct testing levels.

## Level 1 — Offline unit tests

These tests must not require network access.

Use:

- temporary directories;
- fake manifests;
- monkeypatch/mocks/fake transport where appropriate;
- tiny fixture files.

Test at least:

```text
model manifest parsing
destination resolution
path traversal protection
existing-file detection
missing-file detection
partial-file handling
download retry logic
resume-state logic where supported
size validation
checksum validation using tiny fixture files
disk-space preflight
Drive exclusion policy
secret parsing
secret redaction
lockfile generation
lockfile reconstruction
unknown model handling
authentication exception mapping
HTTP failure handling
timeout handling
```

Do not use 20 GB fixture files.

Simulate large files with metadata only.

---

## 52. Mandatory secret leakage tests

The test harness must specifically verify that the Hugging Face token never leaks into:

```text
stdout
stderr
Python exception messages generated by our code
logs
resolved_environment.json
model_registry_overrides.json
download plan output
subprocess argument display
ComfyUI bootstrap logs
```

Use a fake token such as:

```text
hf_TEST_DO_NOT_LEAK_123456789
```

during tests.

After the relevant test operations, scan captured output/files and assert that the literal token does not appear.

This is mandatory.

---

## 53. Hugging Face real metadata test

The test harness must contact the real Hugging Face Hub while avoiding large downloads.

Use current `huggingface_hub` APIs.

Preferred mechanism:

```python
hf_hub_download(
    repo_id=...,
    filename=...,
    token=hf_token,
    dry_run=True,
)
```

when supported by the installed version.

Alternatively or additionally use Hub metadata APIs such as:

```python
get_hf_file_metadata(...)
```

or an equivalent current official Hugging Face API.

The purpose is to validate:

```text
repository exists
file exists
authentication path works
remote metadata is reachable
real remote size is retrievable
revision/commit metadata is available
the destination mapping is correct
the downloader would download the expected file
```

Do not transfer the actual model payload.

---

## 54. Real MiniMax H3 dry-run test

The test harness must validate the real official H3 files using real Hub metadata.

At minimum test:

```text
Comfy-Org/MiniMax-H3
```

and the selected T2V/I2V files:

```text
diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors

text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors

vae/minimax_h3_video_vae_fp16.safetensors

vae/minimax_h3_audio_vae_fp32.safetensors

loras/minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors
```

If the current runtime selects a different official diffusion fallback, include that file too or validate the selected profile.

Expected conceptual output:

```text
REAL HUGGING FACE PREFLIGHT
===========================

Repository:
  Comfy-Org/MiniMax-H3

[OK] minimax_h3_fl2va_pruned_int8_convrot.safetensors
     exists: yes
     remote size: ~21 GB
     download performed: no

[OK] qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors
     exists: yes
     remote size: ~15.7 GB
     download performed: no

[OK] minimax_h3_video_vae_fp16.safetensors
     exists: yes
     remote size: ~5.21 GB
     download performed: no

[OK] minimax_h3_audio_vae_fp32.safetensors
     exists: yes
     remote size: ~605 MB
     download performed: no

[OK] minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors
     exists: yes
     remote size: ~1.96 GB
     download performed: no

Total estimated payload:
  ~44.5 GB

Actual large model data transferred:
  0 GB
```

Do not hardcode success based on known sizes.

The test must obtain current metadata from Hugging Face.

Allow reasonable upstream size drift.

---

## 55. Tiny real download test

Dry-run alone is not sufficient.

The test suite must perform at least one REAL Hugging Face download using the same authentication and download helper stack as production.

Use a very small file.

Preferred example:

```text
README.md
```

from:

```text
Comfy-Org/MiniMax-H3
```

or another clearly tiny file from the same official repository.

Requirements:

```text
same SecretLoader
same Hugging Face client configuration
same HF_HOME policy
same downloader abstraction
same destination/path validation
same error handling
```

The test must verify:

```text
file downloaded
file non-empty
correct local destination
no Drive model/cache writes
rerun detects/reuses valid file appropriately
```

Do not build a separate throwaway downloader just for the test.

The test must exercise the production downloader code path.

---

## 56. Large-download safety interlock

Codex must implement a hard anti-accident guard.

Suggested settings:

```python
TEST_MODE = True
ALLOW_LARGE_DOWNLOADS = False
MAX_TEST_DOWNLOAD_MB = 20
```

During tests, before any real payload transfer, the downloader must know or obtain the remote file size.

If:

```python
TEST_MODE is True
```

and the file exceeds:

```python
MAX_TEST_DOWNLOAD_MB
```

the real download must be blocked.

Raise a dedicated error, for example:

```text
LargeDownloadBlocked
```

with output such as:

```text
Large download blocked in TEST_MODE.

File:
  minimax_h3_fl2va_pruned_int8_convrot.safetensors

Remote size:
  21.0 GB

Test limit:
  20 MB

No model payload was downloaded.
```

This guard must sit in the central production downloader code path, not only in the notebook UI.

That way a mistaken test call cannot silently download 21 GB.

---

## 57. Double opt-in for destructive/large integration testing

The complete H3 payload test must be separate.

Conceptual configuration:

```python
TEST_MODE = False
ALLOW_LARGE_DOWNLOADS = True
RUN_FULL_H3_INTEGRATION_TEST = False
```

A full ~44.5+ GB H3 test may execute only when all required conditions are explicitly enabled.

The normal test suite must NEVER flip these values automatically.

Conceptual function:

```python
run_full_h3_integration_test()
```

must refuse to run unless:

```python
RUN_FULL_H3_INTEGRATION_TEST is True
ALLOW_LARGE_DOWNLOADS is True
TEST_MODE is False
```

Before execution it must still perform:

```text
GPU check
local disk preflight
RAM check
selected profile check
authentication check
download plan
```

The full integration test must use the ephemeral Colab disk:

```text
/content
```

not the developer's PC filesystem and not Google Drive.

---

## 58. Development machine safety

Codex may be executed on a local development machine rather than inside Colab.

Therefore the tests must not assume it is safe to download large assets just because `/content` does not exist.

Detect execution context.

Suggested concept:

```python
IS_COLAB = ...
```

In a non-Colab environment, default even more conservatively:

```python
TEST_MODE = True
ALLOW_LARGE_DOWNLOADS = False
```

Do not write large files into:

```text
~/Downloads
project directory
current working directory
system Hugging Face cache
```

during automated testing.

Use temporary test directories.

If the developer explicitly runs a full integration test outside Colab, require a configured destination and the same double opt-in.

---

## 59. Download test isolation

Tests should use a temporary cache root such as:

```text
/tmp/comfy_bootstrap_tests/
```

or Python's:

```python
tempfile.TemporaryDirectory()
```

for local test artifacts.

The real Hugging Face tiny-file test should set its cache/output to that test area.

Do not pollute:

```text
~/.cache/huggingface
```

when avoidable.

Do not write test files into Drive.

After tests, small temporary artifacts may be deleted automatically.

---

## 60. Drive write audit test

The test harness must verify the storage policy.

During download tests, instrument/check the Drive project folder.

Expected:

```text
large model writes to Drive: 0
HF cache writes to Drive: 0
temporary model writes to Drive: 0
```

It is acceptable for a specific test to write a tiny test workflow/lockfile into a temporary mock Drive directory.

The test must distinguish metadata persistence from weight persistence.

---

## 61. Dry-run download plan

The production planner should support:

```python
build_download_plan(..., dry_run=True)
```

or equivalent behavior.

A dry-run plan must:

```text
resolve source
query remote metadata when needed
compute remote size
compute destination
check whether file is already present
compute required local disk
identify authentication requirements
identify trust level
```

but must NOT:

```text
download model payload
install code
modify persistent state
start ComfyUI
```

This feature serves both users and automated tests.

---

## 62. Real downloader contract tests

Create a small set of contract tests against Hugging Face that prove the production downloader behaves correctly.

At minimum:

## Public tiny file

Expected:

```text
success
```

with or without token.

## Authenticated request

If the secret exists:

```text
success
```

using the token without leaking it.

## Missing file

Request a deliberately nonexistent tiny path.

Expected:

```text
clean not-found exception
no retry storm
```

## Invalid token

Use a fake token only in a controlled test where safe.

Expected:

```text
authentication error mapped cleanly
fake token not printed
```

Do not accidentally overwrite/use the user's real token for negative-auth tests.

---

## 63. Partial/resume simulation

Because creating a real partial 21 GB model download is wasteful, test resume behavior primarily using small fixtures or controlled fake transport.

Simulate states such as:

```text
completed file exists
zero-byte file exists
short/incomplete file exists
temporary/incomplete marker exists
metadata says expected size differs
network exception occurs mid-transfer
rerun occurs
```

The logic should prove that:

```text
valid complete files are reused
obviously invalid files are not trusted
partial state does not create duplicate final copies
rerun is safe
```

If `huggingface_hub` internally manages its own temporary/resume state, do not reimplement it poorly.

Test the wrapper behavior around it.

---

## 64. Size and checksum test strategy

Large H3 files should not be downloaded merely to test SHA-256 code.

Use small generated fixtures.

Example:

```python
data = b"hello comfy bootstrap"
```

Compute expected SHA-256 and test:

```text
valid hash passes
wrong hash fails
optional hash mode can be disabled
```

For real H3 dry-runs, validate:

```text
filename
remote size
repo
metadata access
```

without computing local SHA-256 because no payload exists.

---

## 65. Test report artifact

At the end of:

```python
run_download_test_suite()
```

generate a small machine-readable test report:

```text
download_test_report.json
```

Example:

```json
{
  "passed": true,
  "large_model_bytes_downloaded": 0,
  "real_network_tests": {
    "huggingface_metadata": true,
    "tiny_download": true
  },
  "h3_files_checked": 5,
  "token_leak_detected": false,
  "drive_large_writes_detected": false
}
```

Do not include:

```text
token
Authorization header
signed URLs
secret contents
```

Optionally persist this tiny report to Drive.

---

## 66. Mandatory assertion: zero H3 payload in normal tests

At the end of the normal test suite assert conceptually:

```python
assert h3_large_model_bytes_downloaded == 0
```

The test must FAIL if any large H3 `.safetensors` payload was actually downloaded.

A tiny official repository file such as a README does not count as H3 model payload.

The result should be explicit:

```text
MiniMax H3 large weights downloaded during test suite:
NO
```

---

## 67. Full integration test — optional final certification

Only after all zero-large-download tests pass may the optional full test be considered.

Full test:

```text
fresh Colab GPU runtime
↓
real secret loaded
↓
real workflow loaded
↓
real custom nodes installed
↓
real H3 weights downloaded to /content
↓
ComfyUI started
↓
workflow validation run
↓
small/short generation attempted
```

This is the only test permitted to incur the full model download cost.

It must be clearly labeled:

```text
OPTIONAL / EXPENSIVE / COLAB-EPHEMERAL
```

It is not required during normal local development.

---

## 68. Updated completion criteria

Codex must not claim the downloader is tested merely because:

```text
the code imports
a mocked function was called
the manifest parsed
```

Before the notebook is considered finished, the following must all pass:

```text
offline unit tests
secret leakage tests
filesystem/storage policy tests
real Hugging Face metadata test
real tiny-file download through production downloader
real H3 metadata/dry-run checks
large-download interlock test
lockfile reconstruction tests
```

And the report must confirm:

```text
large H3 model payload transferred during normal tests = 0 bytes
```

The optional full Colab test is a separate certification step.

---

## 70. Mandatory local-first architecture

The implementation MUST NOT place all production logic inside giant Colab notebook cells.

The Colab notebook is the user-facing orchestration layer.

The real reusable logic must live in normal Python modules that can be imported and tested on a local development machine before opening Colab.

Required principle:

```text
same production code
used by:
    local tests
    local CLI
    Colab notebook
```

Do not maintain one downloader for tests and a different downloader inside the notebook.

That would invalidate the test strategy.

---

## 71. Required project structure

Codex should create a project approximately like this:

```text
project/
├── MiniMax_H3_ComfyUI_Workflow_Bootstrapper_Colab.ipynb
│
├── bootstrap_core/
│   ├── __init__.py
│   ├── config.py
│   ├── workflow.py
│   ├── requirements.py
│   ├── resolver.py
│   ├── node_resolver.py
│   ├── model_registry.py
│   ├── overrides.py
│   ├── downloader.py
│   ├── secrets.py
│   ├── disk.py
│   ├── diagnostics.py
│   ├── lockfile.py
│   ├── comfy.py
│   ├── tunnel.py
│   └── output.py
│
├── scripts/
│   ├── test_local.py
│   └── inspect_workflow.py
│
├── tests/
│   ├── fixtures/
│   ├── test_workflow.py
│   ├── test_resolver.py
│   ├── test_model_registry.py
│   ├── test_downloader.py
│   ├── test_secret.py
│   ├── test_disk.py
│   ├── test_lockfile.py
│   ├── test_hf_smoke.py
│   └── test_storage_policy.py
│
├── requirements.txt
├── requirements-dev.txt
├── pyproject.toml              # preferred if practical
├── README.md
├── .gitignore
└── secret                     # user-owned, ignored by git
```

Some filenames may differ if there is a good reason.

The architecture requirement does not.

---

## 72. Notebook must be a thin orchestration layer

The notebook should mostly call reusable library functions.

Good:

```python
from bootstrap_core.workflow import load_workflow, scan_workflow
from bootstrap_core.resolver import resolve_requirements
from bootstrap_core.downloader import execute_download_plan
from bootstrap_core.lockfile import save_environment
```

Then notebook cells do approximately:

```python
workflow = load_workflow(WORKFLOW_PATH)

requirements = scan_workflow(workflow)

plan = resolve_requirements(requirements)

display_plan(plan)

run_preflight(plan)

install_custom_nodes(plan)

execute_download_plan(plan)

save_environment(plan)

start_comfyui()
```

Bad:

```python
# 900 lines of unique production implementation
# embedded directly into notebook cells
```

If useful, the notebook may generate/import the package during bootstrap, but the source-of-truth implementation must remain reusable and locally testable.

---

## 73. Local development environment

Codex must document how to test before Colab.

Example setup:

## Linux/macOS

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

## Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

Then:

```bash
pytest -v
```

No Colab runtime should be required for these tests.

---

## 74. Mandatory local CLI

Create:

```text
scripts/test_local.py
```

This script must exercise the SAME core code used by the notebook.

It should support at minimum:

```bash
python scripts/test_local.py --workflow path/to/workflow.json --dry-run
```

and:

```bash
python scripts/test_local.py --workflow path/to/workflow.json --tiny-download-test
```

and:

```bash
python scripts/test_local.py --workflow path/to/workflow.json --all-safe-tests
```

The exact CLI syntax may vary slightly, but these capabilities are mandatory.

---

## 75. `--all-safe-tests` behavior

This is the main pre-Colab validation command.

Conceptually:

```bash
python scripts/test_local.py \
  --workflow my_workflow.json \
  --all-safe-tests
```

It must run:

```text
1. offline unit tests / equivalent validation
2. workflow parser test
3. workflow dependency scan
4. model resolver test
5. custom-node resolver test
6. secret loading test
7. token leakage assertions
8. local filesystem/storage policy test
9. lockfile generation test
10. lockfile reconstruction test
11. real Hugging Face metadata access
12. real tiny-file download
13. real MiniMax H3 metadata/dry-run validation
14. large-download interlock test
15. final local validation report
```

It must NOT:

```text
download H3 model weights
install the entire ComfyUI runtime unless explicitly requested
mount Google Drive
require a GPU
require Colab
```

---

## 76. Expected local safe-test output

Produce clear output similar to:

```text
SAFE LOCAL VALIDATION
=====================

Environment:
  platform: Linux / macOS / Windows
  Colab: no
  large downloads allowed: no
  test mode: enabled

Workflow:
  file: my_workflow.json
  parse: PASS
  dependency scan: PASS

Security:
  secret loading: PASS
  token redaction: PASS
  token leakage detected: NO

Resolver:
  custom nodes: PASS
  model mappings: PASS
  unresolved requirements: 0

Hugging Face:
  connectivity: PASS
  authentication: PASS
  real metadata: PASS
  tiny download: PASS
  H3 dry-run: PASS

Storage:
  Drive writes: 0
  large model writes: 0
  temp isolation: PASS

Safety:
  large-download guard: PASS

Lockfile:
  generation: PASS
  reconstruction: PASS

MiniMax H3 large payload downloaded:
  0 bytes

STATUS:
  READY FOR COLAB INTEGRATION TEST
```

---

## 77. Local dry-run mode

The CLI must support:

```bash
python scripts/test_local.py \
  --workflow my_workflow.json \
  --dry-run
```

This should:

```text
load the workflow
scan dependencies
resolve known custom nodes
resolve known model sources
query real Hugging Face metadata when enabled
calculate download sizes
calculate intended destinations
show unresolved resources
build the lockfile candidate
```

but must NOT:

```text
download large model payloads
install custom-node code
start ComfyUI
modify Drive
```

Expected example:

```text
WORKFLOW DRY RUN
================

Workflow:
  cinematic_h3.json

Resolved models:
  minimax_h3_fl2va_pruned_int8_convrot.safetensors
    source: Comfy-Org/MiniMax-H3
    remote size: ~21 GB
    destination on Colab:
      /content/ComfyUI/models/diffusion_models/...

  qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors
    source: Comfy-Org/MiniMax-H3
    remote size: ~15.7 GB

Estimated payload:
  ~44.5 GB

Actual model payload downloaded:
  0 bytes
```

---

## 78. Local tiny-download smoke mode

Support:

```bash
python scripts/test_local.py \
  --workflow my_workflow.json \
  --tiny-download-test
```

This test must use the real production downloader.

It should download only a tiny safe file, for example:

```text
README.md
```

from the official MiniMax H3 Hugging Face repository.

Verify:

```text
secret/auth path
Hub client
TLS/network path
cache configuration
destination creation
file writing
retry/error handling
existing-file behavior
```

Do not create a special fake implementation for this test.

---

## 79. Local filesystem safety

When not running in Colab, production path constants like:

```text
/content/ComfyUI
/content/hf_cache
```

may not exist.

Local testing must therefore redirect ephemeral working paths into a temporary sandbox.

For example:

```text
/tmp/comfy_h3_bootstrap_test_XXXX/
```

or:

```python
tempfile.TemporaryDirectory()
```

Never let automated local tests accidentally write large data into:

```text
project root
user Downloads folder
user home
global Hugging Face cache
Google Drive mount
```

unless explicitly requested.

---

## 80. Colab environment adapter

The core business logic should not depend directly on:

```python
google.colab
```

except through a small adapter/orchestration layer.

For example:

```text
bootstrap_core/
    core logic independent of Colab

notebook / colab adapter:
    mount Drive
    browser upload
    detect Colab
    display notebook UI
```

This separation is mandatory enough that local tests can import the core package without having `google.colab` installed.

---

## 81. Platform detection

Implement safe environment detection.

Conceptually:

```python
def is_colab() -> bool:
    ...
```

Do not assume:

```text
/content exists == Colab
```

if a more reliable signal is available.

The local test runner should print:

```text
execution environment:
  local
```

or:

```text
execution environment:
  colab
```

---

## 82. What local testing does NOT need to prove

The local safe-test suite is not required to validate:

```text
actual Colab GPU assignment
Google Drive mount API
real /content disk performance
Cloudflare tunnel inside Colab
full 44.5+ GB H3 download
loading H3 weights into GPU memory
actual ComfyUI H3 generation
```

These belong to the later Colab integration phase.

Everything else should be tested locally where practical.

---

## 83. Mandatory staged validation workflow

Codex must document and support this exact development philosophy:

```text
PHASE 1 — LOCAL
pytest
    ↓
PASS

PHASE 2 — LOCAL
workflow dry-run
real Hugging Face metadata
    ↓
PASS

PHASE 3 — LOCAL
tiny real Hugging Face download
    ↓
PASS

PHASE 4 — LOCAL
--all-safe-tests
    ↓
READY FOR COLAB

PHASE 5 — COLAB
bootstrap integration without full H3 generation
    ↓
PASS

PHASE 6 — COLAB OPTIONAL EXPENSIVE TEST
full H3 download to /content
ComfyUI launch
small generation
```

Do not jump directly from code-writing to downloading all H3 weights.

---

## 84. Colab smoke integration before full H3

Before performing the full H3 model download, provide a cheaper Colab-only integration test.

Conceptually:

```python
run_colab_smoke_test()
```

It should validate:

```text
running inside Colab
GPU visible
/content writable
Drive mounts if enabled
secret can be found
ComfyUI can clone/install
workflow can load
resolver works
Hugging Face metadata works
tiny download works
ComfyUI can start without the H3 workflow being executed
tunnel can start if enabled
```

It must keep:

```python
ALLOW_LARGE_DOWNLOADS = False
```

This is the final gate before the expensive test.

---

## 85. Ready-for-Colab criteria

The project may print:

```text
READY FOR COLAB INTEGRATION TEST
```

only if:

```text
pytest/unit tests pass
workflow parses
resolver succeeds or unresolved items are clearly known
secret safety tests pass
real HF metadata checks pass
tiny real download passes
large-download guard passes
H3 payload downloaded == 0 bytes
```

If one fails, do not claim readiness.

---

## 86. Ready-for-full-H3 criteria

The project may print:

```text
READY FOR FULL H3 DOWNLOAD TEST
```

only after:

```text
all local safe tests passed
Colab environment detected
Colab smoke test passed
GPU present
local disk preflight passed
Hugging Face authentication passed
workflow dependencies resolved
large download explicitly enabled
```

---

## 87. README instructions for developer/user

Codex must create/update a README containing a short section:

```text
How to test before Colab
```

with the exact commands needed.

For example:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

pytest -v

python scripts/test_local.py \
  --workflow workflows/my_workflow.json \
  --all-safe-tests
```

On Windows, provide the appropriate activation command.

Then document:

```text
If this ends with READY FOR COLAB INTEGRATION TEST,
open the notebook in Colab.
```

---

## 88. Git secret hygiene

Because the local project contains a user-owned file named:

```text
secret
```

Codex must add appropriate ignore rules.

At minimum:

```gitignore
secret
**/secret
.env
.env.*
```

Do not commit the actual token.

Tests requiring an invalid/fake token must create their own temporary fake secret.

Never overwrite the user's real secret file.

---

---

# PART III — Unified implementation order

Codex should implement in this order:

```text
1. Project/package skeleton + configuration + errors
2. Environment/local-vs-Colab abstraction
3. Workflow directory discovery and validation
4. Workflow scanner / requirement extraction
5. Requirement data models and statuses
6. Built-in trusted MiniMax H3 registry
7. User override registry
8. Model resolver
9. Custom-node resolver
10. Secret loader + redaction tests
11. Hugging Face metadata layer
12. Central production downloader
13. TEST-mode large-download interlock
14. Download planner and disk preflight
15. Environment lockfile
16. Offline pytest suite
17. Real Hugging Face metadata contract tests
18. Tiny real download contract test
19. Local CLI / --all-safe-tests
20. Gradio state machine + GUI
21. Local GUI launcher
22. ComfyUI installer/updater
23. Custom-node installer
24. Production model downloader
25. ComfyUI server launcher
26. Tunnel launcher
27. Workflow registration/auto-open integration
28. Thin Colab notebook
29. Colab smoke test with large downloads disabled
30. Optional full MiniMax H3 production/integration test
```

Tests must be written as each component is implemented, not added only at the end.

---

# PART IV — Unified definition of done

The project is ready for normal local validation only when:

```text
- pytest passes
- local Gradio GUI launches
- TEST/PRODUCTION first screen works
- workflows/ scan works
- workflow JSON analysis works
- H3 model references resolve from the JSON
- known/unknown custom-node classification works
- secret loading/redaction works
- real Hugging Face metadata checks work
- a tiny real Hugging Face download uses the production downloader
- large model files are blocked in TEST mode
- test_report.json is generated
- large H3 payload downloaded during safe tests = 0 bytes
```

The project is ready for Colab integration only when it can truthfully print:

```text
READY FOR COLAB INTEGRATION TEST
```

The project is ready for a full H3 production download only after local safe tests and the Colab smoke test pass and it can truthfully print:

```text
READY FOR FULL H3 DOWNLOAD TEST
```

---

# FINAL INSTRUCTION TO CODEX

Build the project described by this master specification. Do not merely explain it. Produce the Git-ready application project and the thin Colab notebook.

Optimize in this priority order:

```text
1. The workflow JSON is the primary source of requirements.
2. The real code lives in the Git project, not in giant notebook cells.
3. The GUI always begins by asking TEST or PRODUCTION.
4. The GUI scans the workflow folder and lets the user choose a workflow.
5. TEST and PRODUCTION use the same core scanner/resolver/downloader code.
6. TEST physically blocks large model downloads while still testing real Hugging Face connectivity and a tiny real download.
7. Unknown model sources remain UNRESOLVED; never guess.
8. Hugging Face credentials remain secret.
9. Production shows a complete plan and disk preflight before downloading.
10. Large weights/cache/runtime stay on ephemeral storage, not Google Drive.
11. Production installs missing custom nodes and models, starts ComfyUI, and makes the selected workflow immediately available/open when supported.
12. The thin Colab notebook only mounts/configures, clones/updates the project, installs requirements, and launches the same GUI.
```

The intended user experience is:

```text
I place ComfyUI JSON workflows in a workflow folder.
I start the app.
It asks TEST or PRODUCTION.
I select a workflow.
It reads the JSON and determines what the workflow needs.

In TEST, it proves the scanner/resolver/auth/download/storage stack works without downloading giant model weights.

In PRODUCTION, it installs the necessary custom nodes, downloads the required models into temporary local storage, starts ComfyUI, and makes my selected workflow ready to use.

Google Drive keeps the small recipe, secret, workflows, lockfiles, inputs I choose, and outputs I choose — not tens of gigabytes of model weights.
```

That is the product.
