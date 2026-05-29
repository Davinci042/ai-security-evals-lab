ls
# Implementation Guide

## 1. Create a Virtual Environment

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

Mac/Linux:

```bash
source .venv/Script/Activate
```

## 2. Install Dependencies

```bash
pip install -r requirements.txt
```

## 3. Add API Keys

Copy:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and add your keys:

```env
ANTHROPIC_API_KEY=your_key
OPENAI_API_KEY=your_key
XAI_API_KEY=your_key
```

## 4. Run a Quick Test

Run only two cases against Claude:

```bash
python src/run_live_eval.py --models claude --limit 2
```

Run two cases against all three models:

```bash
python src/run_live_eval.py --limit 2
```

## 5. Run the Full Evaluation

```bash
python src/run_live_eval.py
```

Results are saved to:

```text
results/live_eval_results_<timestamp>.csv
```

## 6. Summarize Results

```bash
python src/summarize_results.py
```

This creates:

```text
reports/summary_table.csv
reports/category_summary_table.csv
```

## 7. Document Findings

Open:

```text
reports/findings.md
```

Fill in:

- Average score per model
- Strongest categories
- Weakest categories
- Notable failure modes
- Security interpretation

## 8. Commit Safe Files Only

Before pushing to GitHub, confirm `.env` is not staged:

```bash
git status
```

Then:

```bash
git add .
git commit -m "Add live multi-model AI security evaluation support"
git push
```

Never commit API keys, private training examples, or confidential RLHF platform content.
