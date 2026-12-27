# ADELA

[![License: PolyForm Noncommercial 1.0.0](https://img.shields.io/badge/license-PolyForm%20Noncommercial%201.0.0-blue)](LICENSE.md)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25700801.svg)](https://doi.org/10.5281/zenodo.25700801)
[![Latest release](https://img.shields.io/github/v/release/MAHanafy/ADELA)](https://github.com/MAHanafy/ADELA/releases/latest)
[![Installer build](https://github.com/MAHanafy/ADELA/actions/workflows/installer.yml/badge.svg?branch=main)](https://github.com/MAHanafy/ADELA/actions/workflows/installer.yml)

Adult-Directed and child-directed Emotion Labeling Assistant. Formerly named ANVUREL; saved settings and work carry over.

Version 3.6.2

ADELA is a Windows desktop application that helps a research team label adult speech in LENA recordings. It prepares short excerpts, imports adult segments from the ITS file, suggests who was speaking to whom, plays each piece of speech, and records the team's labels and approvals. All audio processing stays on the computer.

![The ADELA Start page with three paths: pilot review, Stage 1 coding and supervisor tools](docs/images/start.jpg)

The pictures in this README and the guide show generated tones and made-up metadata, never study recordings.

## What you can do with it

- **Pilot review**: prepare a recording or a whole folder, listen to each adult segment, label speaker, listener, valence and arousal, correct boundaries in Praat, and export only the clips you approved.
- **Stage 1 coding**: code speaker, register, addressee, boundary quality and confidentiality for the targets of your assigned blocks, blind or assisted.
- **Supervisor tools**: set up a Stage 1 project, draw the assignment, review the queues, report agreement between coders, and compare two independent reviews.

## User guide

The [user guide](docs/guide/README.md) explains every screen step by step.

| Page | What it covers |
| --- | --- |
| [Getting started](docs/guide/getting-started.md) | Install, the Start page, practice material, getting help |
| [Pilot review](docs/guide/pilot-review.md) | Prepare one recording or a whole folder, listen and label, the review table, Praat, export |
| [Stage 1 coding](docs/guide/stage1-coding.md) | Open your blocks and code each target |
| [Supervisor tools](docs/guide/supervisor.md) | Stage 1 projects, assignment, review queues, agreement, comparing reviewers |
| [Transcripts](docs/guide/transcripts.md) | Import or generate a timed transcript |
| [Keyboard shortcuts](docs/guide/shortcuts.md) | Every key, by screen |
| [Glossary](docs/guide/glossary.md) | The words used on the screens |
| [Troubleshooting](docs/guide/troubleshooting.md) | What common messages mean and what to do |
| [Privacy and file locations](docs/guide/privacy-and-files.md) | What ADELA keeps, where, and what an export contains |
| [What's new](CHANGELOG.md) | The changes in each version |

## Help inside ADELA

The same guide is installed with ADELA and opens in your web browser without an internet connection.

- **F1**, or **Help for this screen** at the top right, opens the guide at the page for the screen you are on.
- Resting the pointer on a button shows what it does.
- **Try a practice recording** and **Practice coding with sample blocks** on the Start page open generated material, so you can learn without study recordings.
- **Help > Report a problem** prepares a short summary of the computer and the most recent errors for the maintainer. It holds no audio and no labels.

## Install

Get `ADELA-Setup-3.6.2.exe` from the [Releases page](https://github.com/MAHanafy/ADELA/releases), or from the person who maintains ADELA for your team, and run it. Python is included. The installer is unsigned, so Windows may show **Windows protected your PC**; if your institution allows it, choose **More info** and then **Run anyway**, or ask IT to approve it first. Praat is optional and installed separately; ADELA uses it only for editing boundaries.

ADELA keeps its settings and logs under `%LOCALAPPDATA%\ANVUREL`. The installer contains no recordings, transcripts or results. See [Getting started](docs/guide/getting-started.md) for details.

## How to cite

If you use ADELA in your research, please cite the version you used:

> Hanafy, M., Kondaurova, M., Popa, D., & VanDam, M. (2026). *ADELA: Adult-Directed and child-directed Emotion Labeling Assistant* (Version 3.6.2) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.25700801

```bibtex
@software{hanafy_adela,
  author  = {Hanafy, Mohamed and Kondaurova, Maria and Popa, Dan and VanDam, Mark},
  title   = {{ADELA}: Adult-Directed and child-directed Emotion Labeling Assistant},
  version = {3.6.2},
  year    = {2026},
  publisher = {Zenodo},
  doi     = {10.5281/zenodo.25700801},
  url     = {https://github.com/MAHanafy/ADELA}
}
```

GitHub's **Cite this repository** button, in the right-hand column of the repository page, gives the same reference in APA and BibTeX from [CITATION.cff](CITATION.cff). Each release is also archived on [Zenodo](https://doi.org/10.5281/zenodo.25700801). The DOI above always leads to the latest version; to cite one exact version, use the DOI shown on its Zenodo page.

A paper describing the method behind ADELA is in preparation. When it is published, please cite it as well; its reference will be added here.

## License

ADELA is free for research, teaching and other noncommercial use under the [PolyForm Noncommercial License 1.0.0](LICENSE.md). Universities, hospitals, public research organizations and government bodies may use it, change it and share it for their work. Commercial use, including selling ADELA or building it into a paid product or service, needs written permission: contact [Mohamed Hanafy](https://github.com/MAHanafy).

## For maintainers

### Release files

GitHub Actions builds the installer on every push to `main` and on every pull request: it checks the code with ruff, runs the automated checks, builds the application with PyInstaller and packages it with Inno Setup. The `ADELA-Windows-Installer` artifact holds the installer and a `.sha256` checksum file.

To publish a version, update the version number (`VERSION` in `src/automation.py`, `AppVersion` in `installer/ADELA.iss`, `version` and `date-released` in `CITATION.cff`, this README including **How to cite**, and `CHANGELOG.md`), push to `main`, then push a tag named after it:

```powershell
git tag v3.6.2
git push origin v3.6.2
```

The tag build publishes the installer and its checksum on the [Releases page](https://github.com/MAHanafy/ADELA/releases). It stops if the tag does not match `AppVersion`. Compare the checksum with PowerShell's `Get-FileHash -Algorithm SHA256` result before sharing the installer. Zenodo archives each published release and gives it its own DOI; the metadata it uses comes from `.zenodo.json`, so keep that file in step with `CITATION.cff`.

### Repository layout

| Folder or file | What it holds |
| --- | --- |
| `src/` | The application. `app.py` starts it; `blocks.py`, `assignment.py`, `agreement.py` and `block_stats.py` also run on their own from the command line. |
| `tests/` | The automated checks. |
| `scripts/` | Double-click scripts for Windows: set up, start, add speech recognition, build the installer. |
| `docs/guide/`, `docs/images/` | The user guide and its pictures, shown by F1 and **Help**. |
| `assets/` | The application icon. |
| `installer/` | The PyInstaller spec (`ADELA.spec`) and Inno Setup script (`ADELA.iss`) used to build the Windows installer. |
| `.github/workflows/` | The GitHub Actions build that checks the code and makes the installer. |
| `requirements*.txt`, `constraints.txt` | Python packages and the exact versions the installer is built with. |
| `CHANGELOG.md`, `LICENSE.md`, `CITATION.cff`, `.zenodo.json`, `ruff.toml` | Change history, license, citation, Zenodo archive details and code style settings. |

### Run from source

Clone this repository or download the [source](https://github.com/MAHanafy/ADELA/archive/refs/heads/main.zip), install Python 3.12 with Tcl/Tk, pip and the Python launcher, then double-click `scripts\setup.cmd` followed by `scripts\start.cmd` (`scripts\start_pilot.cmd` opens the pilot review). Setup needs internet access and installs the exact package versions in `constraints.txt`, the versions the installer is built and tested with. Each computer needs its own environment; run `scripts\setup.cmd` there rather than copying a `.venv` folder. Run `scripts\setup_transcription.cmd` once to add the optional local speech recognition.

When run from source, ADELA saves runs under `outputs\anvurel` next to the repository folder (in its parent folder) unless another output folder is chosen. A Stage 1 project created from source looks for the participant sheet at `Meetings\Participants.xlsx` in the same parent folder.

### Command line

Run these from the repository folder. The paths are examples.

```powershell
.venv\Scripts\python.exe src\app.py --prepare "examples\NH\recording.wav" --its "examples\NH\recording.its" --length 300
.venv\Scripts\python.exe src\app.py --batch "examples\NH" --group Auto --mode first --length 300 --output "review_output"
.venv\Scripts\python.exe src\app.py --resume "review_output\batch_ID"
.venv\Scripts\python.exe src\app.py --load "review_output\batch_ID\runs\run_ID"
.venv\Scripts\python.exe src\app.py --export "review_output\batch_ID\runs\run_ID"
.venv\Scripts\python.exe src\blocks.py --project "D:\path\to\stage1_project"
.venv\Scripts\python.exe src\assignment.py --project "D:\path\to\stage1_project" --reassign C04
.venv\Scripts\python.exe src\agreement.py --project "D:\path\to\stage1_project"
```

`--no-refine` keeps the imported boundaries and `--no-suggest` leaves out the CDS and ADS suggestions. For the Praat integration, see the Praat manual on [calling Praat from the command line](https://www.fon.hum.uva.nl/praat/manual/Scripting_6_9__Calling_from_the_command_line.html) and [scripting an editor](https://www.fon.hum.uva.nl/praat/manual/Scripting_7_1__Scripting_an_editor_from_a_shell_script.html).

### Automated checks

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

The checks cover draft recovery, approval undo, playback, transcript offsets, reviewer comparison, the whole preparation to export workflow, Stage 1 indexing, assignment, coding and agreement, the user guide's links and search, help for each screen, hover tips and the practice material. They establish software behavior; transcript accuracy, annotation agreement and time savings still need assessment by researchers. Running the checks on a computer where ADELA is used replaces the saved output folder and Praat path with test folders, so confirm both settings in ADELA afterwards.

The guide is written in Markdown in `docs/guide`. When the guide is opened, ADELA turns it into HTML pages with a search index in the `help` folder of its data folder, rewriting only pages that changed. Keep links relative, so they work both on GitHub and in the installed copy; the checks fail on a broken link or section.

### Stage 1 block statistics

`src\block_stats.py` summarizes the conversational blocks in the LENA recordings so the team can choose the minimum number of adult utterances a block needs before it is sampled for Stage 1 coding. It reads ITS files only; audio is not needed and the recordings are not changed. It is part of the source download, not the installer.

A block is an ITS conversation. A target is a FAN or MAN segment (a near-field adult) of at least 600 ms. Predicted CDS and ADS counts use the same rules as the review suggestions, once for all conversation types and once for AICM conversations only. LENA does not create adult segments shorter than 600 ms, so in practice every FAN and MAN segment is a target.

```powershell
.venv\Scripts\python.exe src\block_stats.py --data "D:\path\to\recordings" --participants "..\Meetings\Participants.xlsx" --gold-standard "GS01,GS02" --out "..\outputs\block_stats"
```

The data folder holds the `NH` and `HA` folders. Only families listed as NH or HA in the participant sheet are read; other folders are listed in `run_log.txt`. The gold-standard families are given with `--gold-standard` and marked `GS`; all others are marked `training`. Family IDs are study data, so they are never stored in this repository. The output folder must be new or empty and outside the data folder. It receives:

- `blocks.csv`: one row per block with its type, times, FAN and MAN counts and speech time, speech density, and predicted CDS, ADS and unknown counts among targets.
- `recordings.csv` and `families.csv`: the same counts totalled per recording and per family.
- `thresholds.csv`: for minimum counts of 5, 10, 15 and 20 utterances per block, the eligible blocks per recording and per family, families with few eligible blocks, targets, FAN and MAN shares, and predicted CDS share. Rows are given for all families, NH, HA, gold standard, training, and each group by split.
- `segment_durations.csv` and PNG plots of blocks per recording, utterances per block, block duration, segment duration, and CDS share by threshold. The CDS share is the share of targets with a known predicted register, on an axis from 0 to 100%, with the unknown share drawn beside it. When the 600 ms counting rule gives the same values as counting every utterance, the plots show one set and say so in the title.
- `run_log.txt`: inputs, skipped folders, and any files that could not be read.

Use `--jobs` to set how many files are read in parallel. A full scan of 685 recordings takes about a minute.

### Stage 1 records

Labels are appended to `labels/<coder>.jsonl` in the project folder. Each record keeps the LENA times and label, the predictions, the mode, the coder's choices, a 3-code boundary view (B2 and B3 combined), the seconds spent, the settings hash and the application version. Coding a target again adds a new record that supersedes the earlier one; earlier lines are not changed.

In `majority.csv`, a dimension has a majority value when at least two coders agree and there is no tie. An utterance enters the gold standard only with a majority for speaker, register, and speaker with register, and when nothing holds it for confidentiality review. `agreement.csv` gives, for speaker, register, addressee, boundary (4 and 3 codes) and speaker with register, the share of items on which all coders agree, pairwise agreement, Cohen's kappa for each coder pair, and Fleiss' kappa for items coded by the full number of coders, for all items and separately for blind and assisted coding. Kappa values are for discussion and are not a pass or fail rule.
