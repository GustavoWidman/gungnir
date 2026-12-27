# running gungnir

how to set it up, what an experiment file says, and how the paper's numbers come out of the records. the [readme](../readme.md) has the short version, and [architecture.md](architecture.md) has how every part works.

## what it needs

- **linux** with a systemd user manager that delegates the `memory` and `pids` controllers, and unprivileged user namespaces for bubblewrap.
- **nix** with flakes. `nix build` makes the cli with its sandbox toolchains and bubblewrap already wired in. `nix develop` gives the same toolchains to `cargo run`, plus rust, typst and what the paper's analysis needs.
- **a login or a key** for each provider an experiment uses, in the files that [`gungnir.toml`](../gungnir.toml) names:

  | provider | file | what it is |
  | --- | --- | --- |
  | anthropic | `~/.config/gungnir/claude/oauth_token` | from `claude setup-token` |
  | openai | `~/.config/gungnir/codex/` | a `CODEX_HOME` after `codex login` |
  | z.ai | `~/.config/gungnir/glm/api_key` | an api key |
  | nvidia | `~/.config/gungnir/nvidia/api_key` | an api key |
  | deepseek | `~/.config/gungnir/deepseek/api_key` | an api key |
  | cliproxyapi | `~/.config/gungnir/cliproxy/api_key` | an api key |
  | lm studio | `~/.config/gungnir/lmstudio/api_key` | any text, it checks nothing |

- **for timing, a quiet machine** with `kernel.perf_event_paranoid` at 2 or less. isolated cores (`isolcpus`, `nohz_full`) help a lot: `measure` runs one comparison at a time on the first thread of each. so do fixed clocks, which `clock_mhz` checks.

## who runs what

| cli | provider | models |
| --- | --- | --- |
| claude code | anthropic | claude haiku 5.5, sonnet 5.5, opus 5.5, fable 5.1 |
| claude code | z.ai | glm-5.3, glm-5.3-flash |
| codex | openai | gpt-6 luna, gpt-6.1 terra, gpt-6.1 sol, gpt-6 astra |
| codex | nvidia | nemotron 3.5 super vl |
| codex | deepseek | deepseek v4.1 flash |
| codex | cliproxyapi | gemini 3.8 flash |
| codex | lm studio, on a machine of your own | ornith 1.5 35b-a3b |

the paper uses haiku, sonnet, opus, and the openai, nvidia and deepseek models. fable, glm, gemini and ornith have experiments of their own that it leaves out.

| language | toolchain | build |
| --- | --- | --- |
| python | cpython 3.15, uv | `uv sync --offline` |
| rust | nightly, through fenix | `cargo build --release` |
| zig | 0.17 | `zig build-exe -O ReleaseFast` |
| go | 1.27 | `go build` |
| c | clang 23 | `-std=gnu23 -O3 -DNDEBUG` |
| c++ | clang 23, libstdc++ | `-std=gnu++23 -O3 -DNDEBUG` |
| javascript | bun 1.4 | parsed by `bun build`, run by bun |
| typescript | typescript 7.0, bun 1.4 | strict `tsc --noEmit`, run by bun |

## the sandbox

every agent and every program under test runs in bubblewrap, inside a transient systemd scope with limits on memory, tasks and time. a sandbox sees only the nix closures of its own toolchains, never the whole store, so no hidden test or reference is within reach. grading and timing have no network at all.

an agent reaches the network through a proxy on the host that lets it talk to its provider's hosts on port 443, and logs every connection. for nvidia, whose free tier refuses bursts of requests, and for deepseek, the proxy makes the model requests itself. it adds the key, so the agent never holds one, and tries a refused request again for up to 10 minutes. it does the same for the two providers a tunnel can't reach: cliproxyapi on port 8317, and lm studio over plain http on the local network.

credentials are copied into a throwaway home for each session, and struck out of every transcript and log that's kept.

## commands

| command | what it does |
| --- | --- |
| `plan` | checks an experiment and prints every combination it would run |
| `check` | builds and tests every reference solution, and rewrites timing inputs that are missing or changed |
| `run` | runs the pending trials, side by side for each provider |
| `grade` | tests finished runs against the hidden cases, offline |
| `measure` | times the programs that passed, one comparison per core (`--cores`) |
| `bench` | times any workspace against a reference, or a reference against itself |
| `profile` | runs one trial and its reference under perf and writes flame graphs |
| `machine` | prints this machine's identity, to pin an experiment to it |
| `status` | counts trials by how far they got, and the stale ones |
| `report` | writes the records of one or more experiments as csv tables |
| `index` | scores each language, with 95% bootstrap intervals. `--out` writes them as csv |

`--help` on any of them has the rest.

### keeping an eye on the quota

`run` can stop before a subscription runs dry:

```sh
# stop using a provider at a share of one of its quota windows
gungnir run experiments/study-claude.toml --quota-ceiling anthropic:seven_day=0.75

# or at a time of day
gungnir run experiments/study-claude.toml --stop-at anthropic=2026-11-04T04:00:00-03:00

# see what it would start and what it would throw away, without doing either
gungnir run experiments/study-claude.toml --dry-run
```

a provider that publishes its usage, like z.ai, is read from the host, and its trials wait while a window is 80% used (`--quota-hold`). three errors in a row stop a provider (`--max-errors`), and a trial gets five attempts before it's left for next time (`--max-attempts`).

the first ctrl-c lets running agents finish. the second kills them.

### the index

each language is scored against the average language for the same model and task, on tests passed, tokens, session time, program speed and simplicity. 100 is average and higher is better. `--weight speed=0` drops one of the five or changes how much it counts. a repetition of the tasks counts only once 95% of it is graded, at every effort level of its model (`--complete`). [architecture.md](architecture.md) has the formula.

## experiment files

an experiment names the models, tasks and languages to combine, and how to run them:

```toml
name = "study-openai"
results = "../runs/study-openai"
repetitions = 1
scenarios = ["bigint-calc", "exact-cover", "json-path", "ledger", "line-diff", "regex-lite", "route-fuel", "tiny-vm"]
languages = ["python", "rust", "zig", "go", "c", "cpp", "javascript", "typescript"]

[machine]          # `measure` refuses any other machine. `gungnir machine` prints this
cpu = "13th Gen Intel(R) Core(TM) i9-13900K"
host = "11b301add99fa61a4eb9f0a36eae41f1"

[measure]          # 6 rounds, 3 runs of each program per round, on cores held at 3 ghz
blocks = 6
runs = 3
warmup = 0
clock_mhz = 3000

[pins]             # the exact version of the cli
codex = "0.166.0"

[budget]           # how long one session may take, and how long it may say nothing
wall = "4h"
idle = "30m"

[concurrency]      # sessions at once, per provider
openai = 6

[[systems]]
model = "gpt-6-luna"
efforts = "all"
repetitions = 5
```

`[measure]` is optional, and those are its defaults, except for the clock, which isn't checked without `clock_mhz`. a timing taken under other rules is stale, so `measure` takes it again.

trials go repetition by repetition, so a run that stops early still covers every combination evenly. the results go to `runs/`, which git ignores.

## reading the results

- **costs are list prices**, worked out from the tokens and the dated prices in `gungnir.toml`. they aren't bills.
- **an nvidia session's time includes waiting** for the free tier to let it back in. `egress.jsonl` in each attempt has the waits.
- **token kinds don't compare across vendors as they come.** only anthropic reports cache writes. openai, z.ai, nvidia and deepseek count them as plain input. compare new input (uncached input plus cache writes), cache reads and output separately.
- **claude code cuts a long answer** from a model it doesn't know at 32,000 output tokens and asks the model to go on, up to three times in a row. the next cut ends the session, and it doesn't count. `max-output-tokens` in `gungnir.toml` raises that limit. the claude and glm models have it set.
- **a pass rate near 100% can't tell models apart.** the ones that pass nearly everything still differ in speed, tokens and cost.
- **one repetition is one program**, not a verdict on the model. claims about speed need every repetition timed, on the one machine.

## the paper's numbers

`paper/analysis/` turns a report and an index of the study into the figures and numbers the manuscript reads. from inside `nix develop`:

```sh
study="experiments/study-openai.toml experiments/study-astra.toml experiments/study-claude.toml
  experiments/study-nvidia.toml experiments/study-deepseek.toml"
gungnir report $study --out runs/report/study
gungnir index $study --out runs/index/study
cd paper
python3 -m analysis ../runs/report/study ../runs/index/study ../runs .
python3 -m analysis.crashes ../runs/report/study ../runs/index/study ../runs ../scenarios .
python3 -m analysis.weights ../runs/index/study .
typst compile main.typ
```

the records themselves are on [zenodo](https://doi.org/10.5281/zenodo.24120074), and `python3 docs/charts.py` draws the readme's charts from `paper/data/`.
