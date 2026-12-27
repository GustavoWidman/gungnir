<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/spear-dark.webp">
  <img src="docs/img/spear-light.webp" alt="a spear in flight, drawn in characters. it has a long steel blade and a grip wound with gold, and thin threads of air run along its shaft">
</picture>

# gungnir

does the language matter to a coding agent?

[![paper](https://img.shields.io/badge/paper-ssrn-a86f00)](https://doi.org/10.2139/ssrn.7695922)
[![records](https://img.shields.io/badge/records-zenodo-a86f00)](https://doi.org/10.5281/zenodo.24120074)
[![license: mit](https://img.shields.io/badge/license-mit-5d6675)](#license)

</div>

gungnir gives coding agents the same programs to write in eight languages. it tests what they wrote, times it, and keeps every transcript. i built it because i still pick the language when i hand a program to an agent, and i wanted that choice to rest on something better than a hunch.

nine models wrote 5,888 programs with it, and that became [a paper](https://doi.org/10.2139/ssrn.7695922) with laíza ribeiro da silva. there's also [a blog post](https://blog.guswid.com/gungnir) with pieces of the transcripts in it.

the short answer: a good model gets the program right in any language, but the language changes what the program costs you and how fast it runs. rust came first for every one of the nine.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/index-dark.svg">
  <img src="docs/img/index-light.svg" alt="dot plot of the gungnir index, where 100 is the average language. over all nine models: rust 133, go 117, c++ 109, c 102, javascript 100, typescript 95, zig 78, python 78. a smaller dot for each model shows rust first for all nine of them.">
</picture>

it's named after odin's spear, which never misses. agents do, so this one keeps count.

## what came out

the score in that chart is five measurements put together, each against the average language for the same model on the same task:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/measurements-dark.svg">
  <img src="docs/img/measurements-light.svg" alt="table of the five scores behind each language's index. rust: passes the tests 99, fewer tokens 120, shorter sessions 116, faster programs 184, simpler code 164. go: 106, 126, 114, 149, 97. c++: 99, 105, 96, 170, 91. c: 101, 91, 94, 179, 72. javascript: 101, 132, 122, 57, 105. typescript: 103, 109, 111, 60, 103. zig: 96, 42, 61, 177, 69. python: 96, 115, 103, 19, 131.">
</picture>

- **strong models pass in any language.** seven of the nine passed every hidden test in 94% to 99.5% of their tries. the other two passed about half, and for them the standard library mattered more than the type system. on the big-integer calculator, gpt-6 luna passed 80% of its tries in go, which has big integers built in, and 27% in rust, which doesn't.
- **a type checker didn't make programs more correct.** javascript and typescript run on the same runtime and differ by the checker. of 736 matching pairs, 32 passed only in javascript and 33 only in typescript.
- **the borrow checker isn't why rust won.** it complained 78 times in 736 sessions. rust is ahead because its programs were the fastest and the simplest, and its sessions cost fewer tokens than most.
- **zig is where agents struggle.** every model had more failed builds in zig than in anything else, and spent more tokens on it. part of that is old habits: 679 of the 4,450 errors they got were about names that don't exist in zig 0.17.
- **python lost on speed.** take the speed score out and python goes from 78 to 110.

how much each of the five should count is a matter of taste, so the paper also tries 100,000 random ways to weigh them. rust is first in 94%.

## how a try goes

```mermaid
flowchart LR
  t["a task in prose<br>and 3 examples"] --> r["<b>run</b><br>an agent writes it<br>in a sandbox"]
  r --> g["<b>grade</b><br>73 to 120 tests<br>it never saw"]
  g -- "passed all of them" --> m["<b>measure</b><br>timed against<br>a reference"]
  g & m --> c(["csv tables"])
```

- **run** starts the vendor's own cli, claude code or codex, with nobody at the keyboard. it gets the task, the build command and the version of the language, and it only has the standard library. its sandbox can reach the model's provider and nothing else, and the hidden tests aren't in there.
- **grade** builds the program offline and runs every hidden test in a sandbox of its own. the output has to match byte for byte.
- **measure** takes the programs that passed everything and times each one against a reference in the same language. the two take turns on one pinned core.

a session only counts if the agent finished by itself. when the provider goes down or the rate limit hits, gungnir throws that session away and tries again later.

each step ends up as a folder that is either complete or not there, so you can stop at any moment and pick it up the next day. every record also knows which prompt, tests, toolchain and timing rules it was made with. change one of those and `gungnir status` tells you which results are stale.

## the tasks

each one is a few pages of prose that fix the output down to the byte, and comes with a reference solution in all eight languages.

| task | what the program does | hidden tests |
| --- | --- | ---: |
| `bigint-calc` | evaluates integer expressions of any size, exactly | 73 |
| `exact-cover` | counts the ways to tile a board with a set of pieces | 98 |
| `json-path` | parses json and answers path queries over it | 116 |
| `ledger` | runs a bank ledger with holds, reversals and past balances | 120 |
| `line-diff` | prints the shortest line diff between two documents | 87 |
| `regex-lite` | counts the matches of a small regex language | 118 |
| `route-fuel` | finds the cheapest and the fastest trip with fuel stops on the way | 97 |
| `tiny-vm` | assembles and runs programs for a small stack machine | 120 |

`interval-cover` and `word-freq` are there too. they're from the pilot, and turned out too easy to tell anyone apart.

## running it

you need linux and [nix](https://nixos.org/download/) with flakes. the sandboxes are bubblewrap inside systemd scopes, so a mac won't do. nix brings the agents, the eight toolchains and everything else.

```sh
git clone https://github.com/GustavoWidman/gungnir && cd gungnir
nix build
alias gungnir=$PWD/result/bin/gungnir

# no model needed: build and test every reference solution
gungnir check

# what an experiment would run, without running it
gungnir plan experiments/study-openai.toml
```

a real run needs a login or a key for each provider in the experiment, and it spends real tokens. the study went through 8.4 billion of them. [`experiments/smoke.toml`](experiments/smoke.toml) is the small one: four models, one easy task, python.

```sh
# start the agents, and keep going until every trial has a session that counts
gungnir run experiments/smoke.toml

# test what they wrote
gungnir grade experiments/smoke.toml

# time what passed. this one refuses a busy machine, and any core that isn't held at 3 ghz
gungnir measure experiments/smoke.toml

# where everything stands, and what's stale
gungnir status experiments/smoke.toml

# csv tables of every session
gungnir report experiments/smoke.toml --out runs/report

# the score of each language, for experiments that have more than one
gungnir index experiments/study-openai.toml experiments/study-claude.toml
```

[docs/running.md](docs/running.md) has the keys, the machine setup, the experiment files, quotas, and how to get the paper's figures out of the records.

## adding to it

- **a model** is one `[[models]]` entry in [`gungnir.toml`](gungnir.toml), with its prices.
- **a language** is a folder in [`languages/`](languages): its packages, how to build and run it, an empty project, and the few lines the agent is told about it.
- **a task** is a folder in [`scenarios/`](scenarios): the spec, the examples, a generator for the hidden tests, and a reference in every language. `gungnir check` tells you whether the references agree.

## what to be careful with

- **the result is about the whole setup.** an agent is a cli, a model and an effort level together. the same model in another cli might do better or worse.
- **these are small programs from scratch.** eight tasks, standard library only. it says nothing about an agent in your ten-year-old codebase.
- **the middle of the chart is close.** eight tasks make for wide intervals: 97 to 119 for c++ and 89 to 113 for c, so don't read much into which of the two is ahead. what holds up is the top, with rust first and go second for every one of the nine models.
- **the references have an author too.** claude opus 5.5 wrote them, one algorithm per task, the same in every language. all of them pass every hidden test.
- **costs are list prices**, worked out from the tokens. nobody was billed exactly that.

## file structure

```text
.
├── gungnir.toml           # the models, their providers and their prices
├── languages/             # one folder per language
├── scenarios/             # one folder per task: spec, examples, hidden tests, references
├── experiments/           # which models, tasks and languages to run together
├── src/                   # the program itself, in rust
├── nix/                   # the toolchains each sandbox gets
├── paper/                 # the manuscript, its figures and the analysis behind them
└── docs/
    ├── running.md         # setting it up and running a study
    ├── architecture.md    # how it works, in detail
    └── charts.py          # draws the charts on this page
```

## the paper

gustavo wagon widman and laíza ribeiro da silva (2026). *does the language matter to a coding agent? correctness, cost and speed in eight languages.* ssrn. [doi.org/10.2139/ssrn.7695922](https://doi.org/10.2139/ssrn.7695922)

```bibtex
@misc{widman2026gungnir,
  author = {Widman, Gustavo Wagon and da Silva, La{\'i}za Ribeiro},
  title  = {Does the Language Matter to a Coding Agent? {C}orrectness, Cost and Speed in Eight Languages},
  year   = {2026},
  howpublished = {SSRN},
  doi    = {10.2139/ssrn.7695922}
}
```

the records of all 5,888 programs, transcripts included, are on [zenodo](https://doi.org/10.5281/zenodo.24120074).

## hacking on it

```sh
nix develop       # rust, typst and the sandbox toolchains
cargo test        # doesn't call any model
nix flake check   # clippy, formatting and the package
```

[docs/architecture.md](docs/architecture.md) is the contract the code follows, and [AGENTS.md](AGENTS.md) maps the repository.

## license

[mit](LICENSE) for everything outside `paper/`. the manuscript in there is © its authors, all rights reserved. the records on zenodo are cc by 4.0.

---

one model took 70 minutes and 115 failed builds to write the calculator in zig. it passed every test.
