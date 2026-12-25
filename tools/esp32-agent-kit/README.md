# ESP32 agent kit

Claude Code skills and rules for ESP32 firmware, picked from four public repositories, plus one ESP32 rule and one
porting skill. A single script installs them into any ESP-IDF, Arduino or PlatformIO project.

## Install into another project

You need Python 3.10+, git and access to GitHub.

1. Get the kit: clone this repository, or copy the `tools/esp32-agent-kit` folder anywhere. It is self-contained.
2. Preview the changes:

   ```bash
   python3 tools/esp32-agent-kit/install.py /path/to/project --dry-run
   ```

3. Install:

   ```bash
   python3 tools/esp32-agent-kit/install.py /path/to/project
   ```

4. Give the project a `CLAUDE.md`. The installer never creates or changes it. Run `/init` in Claude Code, then ask:

   > Add to CLAUDE.md: the exact chip and module, flash and PSRAM size, framework and ESP-IDF version, the build command
   > for each target, the host test commands, where pins are defined, which files are generated, and the partition
   > layout. Check each one in the repository and mark anything you could not confirm.

5. Start a new session in the project and check: `/memory` lists both rule files, and typing `/` shows
   `esp32-target-port`.
6. Commit `.claude/` and `CLAUDE.md` so that the whole team and cloud sessions get the same setup. If the project's
   `.gitignore` excludes `.claude/`, remove that line first.

The kit adds only files under `.claude/`: `rules/`, `skills/`, `third-party-licenses/` and a lock file. If you edited an
installed file, the next run keeps your version and tells you. `--force` overwrites it.

## Using it

The two rules are always active. Claude picks most skills by itself, and you can call any of them by name.

| You want to | Type |
| --- | --- |
| Work out what a new feature should do | `/brainstorming` |
| Build logic test-first, on the PC | `/tdd` |
| Settle a design or hardware decision before coding | `/grill-with-docs` |
| Add or swap an ESP32 chip | `/esp32-target-port ESP32-S31-WROOM-1` |
| Track down a crash or hang | `/diagnosing-bugs` and paste the serial log |
| Plan a larger change | `/writing-plans` |
| Continue in a new session, for example after testing on the board | `/handoff` |

## What is included, and why

| Item | From | Why it suits firmware |
| --- | --- | --- |
| `karpathy-guidelines` (rule) | karpathy | Small, targeted changes and stated assumptions |
| `verification-before-completion` | superpowers | Stops "it builds" being reported as "it works" |
| `brainstorming` | superpowers | Agrees what to build before any code. It starts by itself on most new work; a clear, small request goes straight ahead |
| `writing-plans` | superpowers | Steps with an expected result, adapted here with stops for hardware tests |
| `diagnosing-bugs` | mattpocock | Reproduce first; includes a script for a person pressing buttons at the board |
| `tdd` | mattpocock | Tests only at agreed interfaces, so logic is tested on the PC and drivers are not mocked |
| `codebase-design` | mattpocock | Clean hardware abstraction, needed once a second chip arrives |
| `research` | mattpocock | Answers from datasheets and source code, with citations |
| `grill-with-docs`, `grilling`, `domain-modeling` | mattpocock | Settle pin, power and toolchain decisions and write them down |
| `handoff` | mattpocock | Carry state across bench sessions |
| `esp32-firmware` (rule) | this kit | eFuse and flash safety, levels of verification, ISR/DMA/PSRAM rules, which skill to use |
| `esp32-target-port` | this kit | Chip and module porting, with checked ESP32-S3 to ESP32-S31 data |

## What was left out

| Left out | Reason |
| --- | --- |
| superpowers `test-driven-development`, `systematic-debugging` | Overlap with `tdd` and `diagnosing-bugs`. The first also demands a failing test before *all* code, which does not work for register-level code |
| superpowers `executing-plans`, `subagent-driven-development` | Told to run without stopping, but a hardware test needs a person |
| superpowers `using-superpowers` | Makes Claude look for a skill before every reply, which Claude Code already does when one fits |
| superpowers worktree, branch-finishing and review skills | General git workflow; Claude Code already has `/code-review` |
| mattpocock ticket and spec flow (`triage`, `to-tickets`, `implement`, ...) | Needs an issue-tracker setup |
| mattpocock TypeScript, course and writing skills | Not firmware |
| graphify | Optional, see below |

### graphify

Tested at version 0.9.133 on the T5S3 Reader. It is fast (5 to 12 seconds), runs offline for code, and is good at listing which files
include a header. But its call graph had no links through the compile-time `Board::` facade or global objects, and it
found nothing in the `#define` pin files. That is the code a chip port changes, and for it the tool fell back to a plain
text search. It also adds hooks that push Claude to ask the graph first.

It may still help in a large, unfamiliar codebase. To try it, create two files in the project root. `.graphifyrc`:

```ini
language.h=cpp
```

`.graphifyignore`, for large generated data (adjust to your project):

```text
build/
managed_components/
.pio/
```

Then install the tool and build the graph:

```bash
uv tool install graphifyy==0.9.133
```

```bash
graphify extract . --code-only
```

Add `graphify-out/` to `.gitignore`. `graphify install --project` adds the skill and hooks, and it also edits `CLAUDE.md`.

## Maintaining the kit

- **Upgrade a source:** read the upstream changes, put the new commit in `manifest.json`, and re-run the installer. Skills
  are instructions that Claude follows, so review them like code. Commits are pinned for that reason.
- **Add or remove a skill:** edit `items` in `manifest.json` and re-run. Files that are no longer listed are removed.
- **Change the ESP32 rule or the porting skill:** edit them here, not in `.claude/`, and re-run.
- **Uninstall:** delete the files listed in `.claude/esp32-agent-kit.lock.json`.

## Licences

superpowers and mattpocock/skills are MIT, and their licence texts are installed with them. The karpathy repository
declares MIT in its `plugin.json` but ships no licence file. All upstream files are copied unmodified.
