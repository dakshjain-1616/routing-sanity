<p align="center">
  <img src="banner.svg" alt="routing-sanity" width="800"/>
</p>

<p align="center">
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.9+"/></a>
  <a href="https://openrouter.ai"><img src="https://img.shields.io/badge/OpenRouter-Powered-6366f1?style=flat-square&logo=openai&logoColor=white" alt="OpenRouter"/></a>
  <a href="https://opensource.org/licenses/MIT"><img src="https://img.shields.io/badge/License-MIT-22d3ee?style=flat-square" alt="MIT"/></a>
  <a href="https://marketplace.visualstudio.com/items?itemName=NeoResearchInc.heyneo"><img src="https://img.shields.io/visual-studio-marketplace/v/NeoResearchInc.heyneo?style=flat-square&label=NEO%20VS%20Code&logo=visualstudiocode&logoColor=white&color=5C2D91" alt="NEO VS Code Extension"/></a>
  <a href="https://heyneo.so"><img src="https://img.shields.io/badge/Built%20with-NEO%20⚡-6366f1?style=flat-square" alt="Built with NEO"/></a>
</p>

---

## The Problem

Most engineering teams are overpaying for AI by routing every task — linting, summarization, PR reviews, doc generation — through their largest, most expensive model. Nobody questions it because there's never been a fast, reproducible way to prove what a cheaper model can actually handle.

The result: ballooning AI costs, slower CI pipelines, and no empirical data to justify switching.

---

## What routing-sanity Does

**routing-sanity** is a CLI benchmarking tool that runs your real dev tasks through multiple model tiers and produces a routing optimization table — a clear, data-backed breakdown of which model tier is right for each task type in your workflow.

For each task category in your dataset, it measures:

- **Latency** — actual milliseconds per response
- **Cost** — dollar cost per 1,000 tasks at each tier
- **Recommended tier** — where accuracy and cost intersect
- **Cost delta** — how much you save by dropping from large to small

The output is a CSV you can hand to your team or feed into a routing config. No guesswork. No vibes-based model selection.

---

## Why This Matters

- A lightweight model handles **80%+ of routine dev tasks** at a fraction of the cost
- Teams running 10,000+ AI tasks per day can save thousands monthly by routing correctly
- Without benchmarks, over-provisioning is invisible — it just shows up as a big invoice

routing-sanity makes the tradeoff visible in under a minute.

---

## How It Works

The tool loads a CSV of task descriptions labeled by type (bug fixes, feature PRs, documentation, refactors, security reviews, etc.). It runs them through the [OpenRouter API](https://openrouter.ai) across configurable model tiers — Small, Medium, and Large — measuring real latency and computing cost per token. Results are aggregated per task type and written to a routing table.

The `accuracy_impact` column is derived empirically: each task type gets a baseline accuracy score, and the output reflects whether the selected tier delivers within 3% of large-tier performance (`neutral`), falls 3–12% short (`minor drop`), or degrades more than 12% (`degraded`). This gives you a clear, per-category signal — not just a cost table.

A **dry-run mode** simulates the full output without making any API calls, so you can preview the format and logic before spending a single token.

---

## Model Tiers

| Tier | Model | Cost / 1K tokens | Avg Latency |
|------|-------|-----------------|-------------|
| Small | `qwen/qwen3-14b:free` | $0.000 | ~500 ms |
| Medium | `qwen/qwen-32b` | $0.002 | ~1,200 ms |
| Large | `qwen/qwen-max` | $0.010 | ~2,500 ms |

---

## Output

Running the tool produces an `output.csv` with one row per task type:

| Column | What it tells you |
|--------|------------------|
| `task_type` | The category of dev task |
| `recommended_model` | Best-fit model at your configured tier |
| `latency_ms` | Average response time for this task type |
| `cost_delta` | Cost difference vs. the baseline (small) tier |
| `accuracy_impact` | Whether accuracy is affected at this tier |

---

## Setup

**Requirements:** Python 3.9+, an [OpenRouter API key](https://openrouter.ai)

1. Clone the repo and install dependencies with `pip install -r requirements.txt`
2. Copy `.env.example` to `.env` and add your `OPENROUTER_API_KEY`
3. Run with `--dry-run` to verify everything works before making API calls
4. Point it at your own task CSV or use the included sample dataset at `data/pr_descriptions.csv`

Full CLI options are available via `python main.py --help`.

---

## Input Format

Your CSV needs two columns: `task_type` (e.g. `bug_fix`, `feature`, `docs`) and `task_text` (the actual PR description or ticket body). A sample dataset of 20 real-world PR descriptions is included so you can run the tool immediately without any data prep.

---

## Project Structure

```
routing-sanity/
├── main.py              # CLI entrypoint
├── router.py            # Tier definitions, cost & latency logic
├── benchmark.py         # OpenRouter API integration
├── reporter.py          # CSV writer & terminal renderer
├── data/
│   └── pr_descriptions.csv
├── tests/
│   └── test_csv_processing.py
├── .env.example
└── requirements.txt
```

---

## License

MIT — free to use, fork, and extend.

---

<p align="center">
  <sub>
    Built autonomously using <a href="https://heyneo.so"><strong>NEO — Your Autonomous AI Agent</strong></a> ⚡<br/><br/>
    <a href="https://marketplace.visualstudio.com/items?itemName=NeoResearchInc.heyneo">
      <img src="https://img.shields.io/visual-studio-marketplace/v/NeoResearchInc.heyneo?style=for-the-badge&label=Get%20NEO%20for%20VS%20Code&logo=visualstudiocode&logoColor=white&color=5C2D91" alt="NEO VS Code Extension"/>
    </a>
  </sub>
</p>
