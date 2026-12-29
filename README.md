# Invoice desk

Takes an invoice PDF and gives one of four decisions, with every step and reason visible:

| Decision | Meaning |
|---|---|
| Approve | Pay it |
| Hold | A named person must answer a specific question |
| Return | The vendor must fix the invoice (email drafted) |
| Reject | Do not pay |

## Start

Needs Python 3.10 or newer.

```
python -m venv .venv
.venv\Scripts\activate          (Windows)
source .venv/bin/activate       (Mac or Linux)
pip install -r requirements.txt
streamlit run app.py
```

Without the dashboard: `python run.py` for all samples, `python run.py invoices/05*.pdf` for one with full detail.
Tests: `python -m pytest -q`

## AI reading (optional)

Copy `.env.example` to `.env`, add a Gemini or Claude key, restart. Without a key a built-in parser is used. It handles
ordinary labelled invoices, including the samples, but **an unfamiliar layout needs the AI reader**.
If the AI call fails, the built-in parser takes over and the step log says so.

## How it works

```
PDF -> read (text layer, or OCR for scans) -> extract fields -> check document -> check vendor and bank
    -> find PO -> look for duplicates -> compare price, quantity, balance -> decide -> save to log
```

| File | Job |
|---|---|
| `apdesk/config.py` | Every threshold. Change one and restart |
| `apdesk/read.py` | PDF to text, OCR |
| `apdesk/extract.py` | Text to fields (AI or built-in) |
| `apdesk/match.py` | Vendor, PO and duplicate matching |
| `apdesk/pipeline.py` | The steps, the checks and the decision |
| `apdesk/store.py` | PO spreadsheet in, run log out |
| `generate_data.py` | Creates the sample invoices and `data/procurement.xlsx` |

All companies, people and numbers in the samples are invented.
