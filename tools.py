import requests

def fetch_country_basics(country_name):
    """
    Step 2 Tool: Fetches basic demographics and the ISO country code from REST Countries API.
    """
    url = f"https://restcountries.com/v3.1/name/{country_name}?fullText=false"
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        
        # We take the best match (first element)
        best_match = data[0]
        
        return {
            "success": True,
            "name": best_match.get("name", {}).get("common", country_name),
            "region": best_match.get("region", "Unknown"),
            "population": best_match.get("population", "Unknown"),
            "capital": best_match.get("capital", ["Unknown"])[0],
            "iso_code": best_match.get("cca3", "") # World Bank often prefers 3-letter codes
        }
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Could not fetch country data."}


def fetch_economic_indicators(iso_code):
    """
    Step 3 Tool: Fetches GDP growth, Inflation, and Unemployment from the World Bank API.
    Indicators:
    - NY.GDP.MKTP.KD.ZG : GDP growth (annual %)
    - FP.CPI.TOTL.ZG : Inflation, consumer prices (annual %)
    - SL.UEM.TOTL.ZS : Unemployment, total (% of total labor force)
    """
    if not iso_code:
        return {"success": False, "error": "No ISO code provided."}
        
    indicators = {
        "gdp_growth_pct": "NY.GDP.MKTP.KD.ZG",
        "inflation_pct": "FP.CPI.TOTL.ZG",
        "unemployment_pct": "SL.UEM.TOTL.ZS"
    }
    
    results = {"success": True}
    
    try:
        for key, ind_code in indicators.items():
            # fetch the last 2 years of available data
            url = f"https://api.worldbank.org/v2/country/{iso_code}/indicator/{ind_code}?format=json&per_page=2"
            response = requests.get(url)
            response.raise_for_status()
            data = response.json()
            
            # The World Bank API returns a list where the second element contains the actual data records
            if len(data) > 1 and data[1]:
                # Find the most recent year with actual data (sometimes current year is null)
                latest_valid_data = next((item for item in data[1] if item["value"] is not None), None)
                if latest_valid_data:
                    results[key] = {
                        "value": round(latest_valid_data["value"], 2),
                        "year": latest_valid_data["date"]
                    }
                else:
                    results[key] = "No recent data"
            else:
                results[key] = "Not found"
                
        return results
        
    except Exception as e:
        return {"success": False, "error": str(e), "message": "Could not fetch economic data."}

# Quick testing block
if __name__ == "__main__":
    print("Testing REST Countries API...")
    country_data = fetch_country_basics("Japan")
    print(country_data)
    
    if country_data["success"]:
        print(f"\nTesting World Bank API for {country_data['iso_code']}...")
        econ_data = fetch_economic_indicators(country_data["iso_code"])
        print(econ_data)
