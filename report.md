# Country Intelligence Briefing Agent: Design and Evaluation Report

## 1. Problem Statement

The objective of this project is to build an autonomous intelligence agent that generates reliable, targeted country briefings based on unstructured user requests. Relying on a single Large Language Model (LLM) prompt to generate a macroeconomic and demographic report presents two fatal flaws: first, LLMs suffer from severe data hallucination, especially concerning highly volatile statistics such as current GDP growth, inflation, and unemployment rates; second, a single prompt struggles to perform complex extraction, real-time data retrieval, analytical synthesis, and narrative formatting simultaneously. By employing a multi-step chain, this agent decomposes the problem into specialized tasks. It programmatically grounds the LLM’s analysis in live, highly accurate data fetched from external APIs, guaranteeing that the final briefing is both analytically sound and mathematically verifiable.

## 2. Chain Design

The agent is designed as a six-step pipeline consisting of four distinct LLM reasoning calls and two external tool calls, communicating via a shared Python dictionary state.

- **Step 1 (LLM 1) - The Intake Parser:** The agent receives unstructured text from the user. Instead of answering the prompt, the LLM is constrained to act purely as an entity extractor. It identifies the target country, the specific focus areas (e.g., "technology", "climate"), and the requested tone, structuring them into a predictable JSON object.
- **Step 2 & 3 (Tools 1 & 2) - Intelligence Gathering:** The pipeline uses the extracted country name to fetch demographic bounds (like population and ISO code) from the REST Countries API. The ISO code is subsequently passed to the World Bank API to retrieve precise economic indicators (GDP growth, inflation, unemployment).
- **Step 4 (LLM 2) - Data Synthesis:** The agent operates as an intelligence analyst. It receives the raw JSON metrics from the tools alongside the user's focus areas. The LLM correlates the numbers to synthesize macroeconomic trends and identify risk factors, outputting its findings as a strict JSON object.
- **Step 5 (LLM 3) - Narrative Drafter:** Taking the analyst's structured insights, the user's desired tone, and the raw statistics, this step drafts a cohesive Markdown report.
- **Step 6 (LLM 4) - Editor/Reviewer:** The final LLM step reviews the raw draft. It enforces aesthetic markdown formatting, ensures grammatical flow, and injects a mandatory data attribution disclaimer before writing the output to disk.

This separation of concerns ensures that the LLM generating the final text is not burdened with formatting JSON, and the LLM extracting user intent is not burdened with economic analysis.

## 3. Tool Integration

The agent integrates two non-LLM tools: the REST Countries API and the World Bank API. These were selected because they provide authoritative, public data securely via standard RESTful endpoints without the unpredictability of web scraping.
Initially, the first tool takes the hypothesized country string from Step 1 and searches the REST Countries endpoint. Crucially, it extracts the official 3-letter ISO code (`cca3`), which is a hard requirement for the World Bank API. The second tool then queries the World Bank for three specific indicators (GDP, CPI, Unemployment) using the ISO code. The JSON responses are parsed in Python, dropping unnecessary metadata, and inserted directly into the overarching state dictionary as clean floats and strings to be fed into the Step 4 LLM.

## 4. Limitations

The primary limitation of this chain is its brittleness regarding the REST Countries API's search parameters. If a user enters a highly colloquial name or a region that is not an internationally recognized sovereign state, Step 2 will return a 404 error. Consequently, Step 3 will fail due to a lack of an ISO code, causing the subsequent LLM synthesis to analyze empty data. Furthermore, the World Bank API often lacks recent data for developing or embargoed nations. The current pipeline handles this by passing "No recent data" into the state, but the Drafter LLM occasionally struggles to contextualize this absence naturally. I did not have time to build conditional logic to query alternative indicator APIs if the World Bank data is missing.

## 5. Reflection

If given more time, I would implement robust retry-logic and error handling. Specifically, I would add a self-correction LLM step that triggers if the REST Countries API fails. This LLM would attempt to map the user's unrecognized string (e.g., "Holland") to a recognized formal name ("United Kingdom of Great Britain and Northern Ireland" or "Netherlands"). Furthermore, during development, I heavily utilized GitHub Copilot to scaffold the API request logic and debug a Groq API model decommissioning error (`llama3-70b-8192` vs `llama-3.3-70b-versatile`). It helped clarify that enforcing JSON generation requires strict prompt guidance coupled with native `response_format` flags.

---

# Appendix: Prompt Design Explanation

### Step 1: The Intake Parser

**System / User Prompt:**

```text
You are an intelligent extraction assistant. 
Analyze the following user request: "{user_text}"

Extract the main country they are asking about, their specific focus areas, and their desired tone.
Output ONLY a valid JSON object matching this structure:
{{
    "country_target": "Name of the country",
    "focus": ["List", "of", "focus", "areas"],
    "tone": "professional or brief or whatever they requested"
}}
```

**Rationale:** This prompt forces the LLM to abandon standard conversational responses. By explicitly outlining the JSON schema, the subsequent Python code can reliably execute `json.loads()`. The downstream tools absolutely depend on `country_target` existing in the exact expected format.

**Prompt Iteration:** Initially, the prompt did not specify "Output ONLY a valid JSON object". During testing, the Groq Llama model would output conversational filler like "Here is the JSON you requested: { ... }", which immediately broke the Python `json.loads()` parser. I updated the prompt to enforce strict JSON output, which resolved the pipeline crash.

### Step 4: Analyst Synthesis

**System / User Prompt:**

```text
You are an economic intelligence analyst. Look at the following raw data for {state['country_target']}:
{json.dumps(context, indent=2)}

Determine the most important findings based on their demographics, economic indicators, and the user's specific focus areas.
Output ONLY a valid JSON object matching this structure:
{{
    "demographic_summary": "A short summary of what the demographics imply",
    "economic_trend": "An analysis of the economic indicators",
    "risk_factors": "List 1-2 major risks based on the numbers or the region"
}}
```

**Rationale:** At this stage, raw statistical data must be translated into verbal insights. By requesting a JSON object representing distinct analytical paragraphs, the Drafter LLM in the next step receives modular insights it can weave into distinct sections smoothly.

### Step 5: Draft Briefing

**System / User Prompt:**

```text
You are an expert report drafter. Create a comprehensive markdown briefing about {state['country_target']}.
The briefing must be written in a **{state['tone']}** tone.
It MUST cover these specific focus areas: {', '.join(state['focus'])}.

Here is the analyst's synthesis you must base your report on:
{json.dumps(state['analysis'], indent=2)}

Here are the raw numbers to include in a table:
Population: {state.get('demographics', {}).get('population')}
[...other stats...]

Return pure Markdown content. Do not format your response as JSON.
```

**Rationale:** The drafter converges the three diverse data streams assembled in the state object: the user intent (tone/focus), the raw tool numbers, and the synthetic insights from Step 4. It pivots the pipeline from machine-readable JSON to human-readable Markdown.

### Step 6: Editor/Reviewer

**System / User Prompt:**

```text
You are the final editor for an intelligence briefing. 
Review the following draft:

{state['draft_report']}

Your task:
1. Ensure the markdown structure is beautiful (headers, bolding, a clean table).
2. Add a professional disclaimer at the top stating the data sources (REST Countries & World Bank).
3. Fix any grammar or flow issues.

Return ONLY the final, polished Markdown text.
```

**Rationale:** The Editor acts as a quality assurance filter. The prompt explicitly demands the injection of a disclaimer to fulfill data attribution standards and ensures the raw text is transformed into a highly presentable final report.
