# Country Intelligence Briefing Agent

## What the Agent Does
This is a multi-step LLM pipeline built from scratch without any agent frameworks (like LangChain). It takes a messy, unstructured user request for a country briefing, extracts the intent, and then programmatically fetches live demographic and economic data from two different public APIs. It acts as an autonomous economic analyst to synthesize those statistics, and finally drafts and formats a polished Markdown intelligence report. 

The pipeline guarantees data accuracy by anchoring the LLM's analysis explicitly to live numbers, completely avoiding LLM hallucination of statistical data.

## Chain Structure
The agent operates via a shared Python dictionary (`state`) in 6 distinct steps:
1. **LLM 1 (Parser):** Extracts target country and focus areas from raw text into JSON.
2. **Tool 1 (REST Countries API):** Fetches population and ISO code.
3. **Tool 2 (World Bank API):** Uses the ISO code to fetch live GDP, Inflation, and Unemployment data.
4. **LLM 2 (Analyst):** Synthesizes the raw data JSON into analytical trends and risk factors.
5. **LLM 3 (Drafter):** Weaves the extracted insights and target focus areas into a narrative draft.
6. **LLM 4 (Editor):** Polishes the draft, enforces Markdown tables, adds an attribution disclaimer, and saves the final `.md` file.

## How to Install Dependencies
1. Ensure you have Python 3.8+ installed.
2. Clone this repository.
3. Install the required packages by running:
```bash
pip install -r requirements.txt
```

## How to Run It
1. Open `agent.py` and ensure your Groq API key is set properly (currently hardcoded as `os.environ["GROQ_API_KEY"] = ...`).
2. Run the script via the command line:
```bash
python agent.py
```

## Expected Inputs
The agent expects a single string of natural language text in the terminal.
*Example input:* `"I want a brief overview of Japan focusing on technology and its aging population"`
*Output:* A beautifully formatted file named `Japan_briefing.md` saved in the exact same directory.