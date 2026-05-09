import json
import os
from groq import Groq
from tools import fetch_country_basics, fetch_economic_indicators

# Initialize the Groq client using the user's provided API key
os.environ["GROQ_API_KEY"] = os.environ.get("GROQ_API_KEY", "your_api_key_here")
client = Groq()
MODEL_NAME = "llama-3.3-70b-versatile" # A strong open-source model suitable for reasoning and structure

def step_1_parse_input(user_text, state):
    print("\n[Step 1] Parsing user input...")
    prompt = f"""
    You are an intelligent extraction assistant. 
    Analyze the following user request: "{user_text}"
    
    Extract the main country they are asking about, their specific focus areas, and their desired tone.
    Output ONLY a valid JSON object matching this structure:
    {{
        "country_target": "Name of the country",
        "focus": ["List", "of", "focus", "areas"],
        "tone": "professional or brief or whatever they requested"
    }}
    """
    
    response = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model=MODEL_NAME,
        response_format={"type": "json_object"},
        temperature=0.0
    )
    
    parsed_data = json.loads(response.choices[0].message.content)
    
    # Store into state
    state["country_target"] = parsed_data.get("country_target", "Unknown")
    state["focus"] = parsed_data.get("focus", [])
    state["tone"] = parsed_data.get("tone", "professional")
    
    print(f"  -> Extracted Target: {state['country_target']}")
    print(f"  -> Extracted Focus: {state['focus']}")
    
    return state

def step_2_fetch_demographics(state):
    print(f"\n[Step 2] Fetching demographics for {state['country_target']} via REST Countries API...")
    data = fetch_country_basics(state['country_target'])
    state["demographics"] = data
    if data.get("success"):
        state["iso_code"] = data.get("iso_code")
        print(f"  -> Found population: {data.get('population')} | ISO Code: {state['iso_code']}")
    else:
        print(f"  -> Error fetching demographics: {data.get('error')}")
    return state

def step_3_fetch_economics(state):
    iso = state.get("iso_code")
    if not iso:
        print("\n[Step 3] Skipping economic data due to missing ISO code.")
        state["economics"] = {"success": False, "error": "No ISO code"}
        return state
        
    print(f"\n[Step 3] Fetching economics for {iso} via World Bank API...")
    data = fetch_economic_indicators(iso)
    state["economics"] = data
    if data.get("success"):
        print(f"  -> Found data: GDP Growth={data.get('gdp_growth_pct')} Inflation={data.get('inflation_pct')}")
    else:
        print(f"  -> Error fetching economics: {data.get('error')}")
    return state

def step_4_analyst_synthesis(state):
    print("\n[Step 4] Synthesizing raw data into analytical trends...")
    
    # Prepare context for the analyst LLM
    context = {
        "demographics": state.get("demographics", {}),
        "economics": state.get("economics", {}),
        "user_focus": state.get("focus", [])
    }
    
    prompt = f"""
    You are an economic intelligence analyst. Look at the following raw data for {state['country_target']}:
    {json.dumps(context, indent=2)}
    
    Determine the most important findings based on their demographics, economic indicators, and the user's specific focus areas.
    Output ONLY a valid JSON object matching this structure:
    {{
        "demographic_summary": "A short summary of what the demographics imply",
        "economic_trend": "An analysis of the economic indicators (is growth good? is inflation high?)",
        "risk_factors": "List 1-2 major risks based on the numbers or the region"
    }}
    """
    
    response = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model=MODEL_NAME,
        response_format={"type": "json_object"},
        temperature=0.2
    )
    
    analysis = json.loads(response.choices[0].message.content)
    state["analysis"] = analysis
    print("  -> Analysis complete.")
    return state

def step_5_draft_briefing(state):
    print("\n[Step 5] Drafting narrative briefing based on analysis...")
    
    prompt = f"""
    You are an expert report drafter. Create a comprehensive markdown briefing about {state['country_target']}.
    The briefing must be written in a **{state['tone']}** tone.
    It MUST cover these specific focus areas: {', '.join(state['focus'])}.
    
    Here is the analyst's synthesis you must base your report on:
    {json.dumps(state['analysis'], indent=2)}
    
    Here are the raw numbers to include in a table:
    Population: {state.get('demographics', {}).get('population')}
    GDP Growth: {state.get('economics', {}).get('gdp_growth_pct')}
    Inflation: {state.get('economics', {}).get('inflation_pct')}
    Unemployment: {state.get('economics', {}).get('unemployment_pct')}
    
    Return pure Markdown content. Do not format your response as JSON.
    """
    
    response = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model=MODEL_NAME,
        temperature=0.5
    )
    
    state["draft_report"] = response.choices[0].message.content
    print("  -> Draft created.")
    return state

def step_6_editor_review(state):
    print("\n[Step 6] Final editorial review and formatting...")
    prompt = f"""
    You are the final editor for an intelligence briefing. 
    Review the following draft:
    
    {state['draft_report']}
    
    Your task:
    1. Ensure the markdown structure is beautiful (headers, bolding, a clean table).
    2. Add a professional disclaimer at the top stating the data sources (REST Countries & World Bank).
    3. Fix any grammar or flow issues.
    
    Return ONLY the final, polished Markdown text.
    """
    
    response = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model=MODEL_NAME,
        temperature=0.1
    )
    
    state["final_report"] = response.choices[0].message.content
    
    # Save the output
    output_filename = f"{state['country_target']}_briefing.md".replace(" ", "_")
    output_path = os.path.join(os.path.dirname(__file__), output_filename)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(state["final_report"])
        
    print(f"\n✅ COMPLETE! Final briefing saved to: {output_filename}")
    return state

if __name__ == "__main__":
    print("=" * 60)
    print(" COUNTRY INTELLIGENCE BRIEFING AGENT ")
    print("=" * 60)
    
    user_input = input("\nEnter your request (e.g., 'I want a brief overview of Japan focusing on technology and its aging population'): ")
    
    # Initialize the shared state
    shared_state = {}
    
    # Executing the multi-step chain
    shared_state = step_1_parse_input(user_input, shared_state)
    shared_state = step_2_fetch_demographics(shared_state)
    shared_state = step_3_fetch_economics(shared_state)
    shared_state = step_4_analyst_synthesis(shared_state)
    shared_state = step_5_draft_briefing(shared_state)
    shared_state = step_6_editor_review(shared_state)
