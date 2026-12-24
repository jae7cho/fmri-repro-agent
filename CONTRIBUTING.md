# Contributing

Thanks for your interest in `fmri-repro-agent`!

This project is in pre-alpha. Issue templates, PR templates, and more detailed contribution guidelines will land once the MVP stabilizes.

For now:

- **Small fixes** (typos, docs, obvious bugs): open a PR directly.
- **Anything larger** (new agents, schema changes, scope expansions, dependency additions): please open a GitHub Discussion or Issue first so we can align on direction before you invest the time.
- **Questions, ideas, or curious lurking**: Discussions are the right place.

## Development environment

The repository builds one Python package from two code folders: `src/fmri_repro` (the schema) and
`extractor_mvp/src/extractor_mvp` (the extractor behind `aespa-report`). The package, its runtime
dependencies, and the command are defined in the root `pyproject.toml`. Each folder has its own
development environment, and both install the package from the checkout:

| Interpreter | Set up with | Used for |
|---|---|---|
| `extractor_mvp/.venv/bin/python` | `cd extractor_mvp && uv sync --all-extras` | the extractor: its tests and batches |
| `.venv/bin/python` (repository root) | `uv sync --all-extras` | the schema's tests, the label scripts, the git hooks |

### The knowledge base

[fmri-defaults-kb](https://github.com/jae7cho/fmri-defaults-kb) is installed from GitHub at the commit
named in the root `pyproject.toml`. A checkout of it beside this one is not read. To try local changes
to its data, point to that checkout's data folder:

```bash
export FMRI_DEFAULTS_KB_PATH=/path/to/fmri-defaults-kb/kb
```

To move to a newer commit, push the knowledge base, change the commit in the root `pyproject.toml`, run
`uv lock` in the root and in `extractor_mvp`, and commit the three files together.

### The shell's `grep` can hide `results/` from you

An environment fact that silently changes a result: in some shells here `grep` is a **function** that
filters git-ignored paths on a recursive search from a directory. Measured:

```
grep -rl 'no_base_pipeline_named' .            ->   0 hits under results/
/usr/bin/grep -rl 'no_base_pipeline_named' .   -> 106 hits under results/
```

An **explicit** path (`grep -r pattern extractor_mvp/results/...`) is not filtered, which is why this
goes unnoticed: most probes work. It bites a *recursive* search used to establish an absence — the
result is a clean zero with no error, and `results/` holds the paid draws, the stored reports and every
diagnostic.

Use `/usr/bin/grep` when the question is "is this anywhere under `results/`", or `git grep` when the
question is about tracked files (it is tracked-only by design, which is correct for that question and
wrong for this one). And state a positive control beside any zero — that is what caught this.

Run a batch with the extractor's own interpreter:

```bash
cd extractor_mvp
./.venv/bin/python -m extractor_mvp.batch --config configs/<name>_config.yaml
```

Batch configs live in `extractor_mvp/configs/` and are tracked. Run output goes to
`extractor_mvp/results/`, which is ignored in full; see that directory's `.gitignore`.

## Run the tests the way CI runs them

```bash
cd extractor_mvp && uv sync --all-extras --frozen && uv run pytest -m "not live" --cov=extractor_mvp --cov-report=term-missing --cov-fail-under=70
```

Those are the `extractor-mvp` job's own two steps, verbatim from `.github/workflows/ci.yml`. Use both. A
green result from any other invocation is not evidence that CI is green.

**The `uv sync --all-extras` step is not optional, and leaving it out reproduces the bug this section
was written about.** `pandas` is declared in `[project.optional-dependencies] dev` — an *extra*. A bare
`uv run pytest` syncs the project's default groups and **not** extras, so on a venv that has not had
extras installed it fails at collection with `ModuleNotFoundError: No module named 'pandas'` — the
same error that kept CI red for twenty days, from the same cause, produced by a command this file
previously gave as CI's. Measured 2026-10-19.

**The pass count is environment-dependent, so compare like with like.** All three of these are the
same 335 collected tests:

| where | result | why |
|---|---|---|
| CI, or any machine without the local corpus | `326 passed, 7 skipped, 2 deselected` | 5 corpus tests + 2 render tests skip |
| **this working checkout**, CI's two steps | `333 passed, 2 deselected` (0 skipped) | corpus *and* `results/` on disk, so all 333 selected tests run |
| a fresh clone or `git worktree` **on this machine** | `331 passed, 2 skipped, 2 deselected` | the corpus is still reachable through an absolute path, but `results/` is not copied |
| `python -m pytest tests` with no `-m` | `333 passed, 2 skipped` | the `live` pair skips by marker instead of being deselected |

All four are the same 335 collected tests. The second and third rows differ only in whether gitignored
`results/` is present, which is why a worktree is not a stand-in for CI.

Two guards make the difference, and both key on paths outside the checkout, so a git worktree or a
fresh clone on this machine does **not** reproduce CI:

- `tests/test_methods_finder.py:12` skips on `Path("/Users/cwook/.../tested_lit/sfn_batch")` — an
  absolute path, so it resolves the same from any checkout on this machine.
- `tests/test_render.py:1083`, `:1110` skip when gitignored batch output under `results/` is absent.

**`326 passed, 7 skipped, 2 deselected` is the number to check CI against**, and it is the only row
here that CI produces. This table has now been wrong twice, both times by reporting a local count as
CI's: first 331, measured in a scratchpad worktree that reached the laptop's corpus through that
absolute path; then again by listing 331 as *this checkout's* figure when this checkout has `results/`
and gives 333. Each correction was found by running the command rather than reasoning about it, which
is the only method that has worked on this section.

**Why this is stated as a rule rather than a preference.** An earlier version of this section
prescribed `../.venv/bin/python -m pytest tests -q` and listed two "wrong" invocations whose failures
were `No module named 'pandas'` and `No module named 'tests'`. Those were not local quirks. They were,
verbatim, the two collection errors that had been failing the `extractor-mvp` job since 2026-09-12 —
documented here as environment trivia, with the one invocation that hides them written down as the
procedure. `python -m pytest` puts the cwd on `sys.path` and the root env happened to carry `pandas`,
so the masking was complete and the suite reported a clean count for three weeks.

The generalisation, which is the point: **verify against the checker that will actually run.** A
number produced by a harness nobody else uses certifies the harness, not the code.

## Before and after a push

`git ls-remote origin main` confirms what arrived; it does not confirm the arrival was good. The
remote runs the checks, so read the remote's verdict — both jobs, on the pushed head:

```bash
gh run list --workflow=ci.yml --branch=main --limit=1
gh run view <run-id>
```

Both `lint-and-test` and `extractor-mvp` must read `success`. A job that is merely *queued* is not a
pass, and the overall conclusion can be `failure` with one job green — which is exactly how a red job
stayed unnoticed across 6 pushes and 32 commits. CI runs per **push**, not per commit, so only the
pushed head is ever tested: in one case 21 commits went out together and 15 of them rode in on an
already-broken suite without being tested on their own. Small pushes, checked, or the bisect is yours
to do later.

All contributors are expected to follow the [Code of Conduct](CODE_OF_CONDUCT.md).
