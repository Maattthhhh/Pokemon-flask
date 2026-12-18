
import os
import re
import time
import json
import urllib.request
from datetime import datetime
from tavily import TavilyClient


# ==========================================
# SETTINGS
# ==========================================

OUTPUT_FILE = "Pokemon_Commodity_Research.txt"

TAVILY_RESULTS = 3
SEARCH_DELAY = 0.3

# Preferred price difference.
# These are preferences, not strict rejection limits.
PREFERRED_DIFFERENCE = 25


# ==========================================
# POKEMON DATA
# Winning bids are the reference values in JPY.
# ==========================================

pokemon_goods = [
    {"name": "poliwag", "bid": 205536040, "height": 0.6, "weight": 12.4, "category": "Marine & Aquatic"},
    {"name": "sandshrew", "bid": 11236804, "height": 0.6, "weight": 12, "category": "Mineral & Geological"},
    {"name": "gengar", "bid": 9728260, "height": 1.5, "weight": 40.5, "category": "Chemical & Industrial"},
    {"name": "eevee", "bid": 9603664, "height": 0.3, "weight": 6.5, "category": "Specialty & Advanced Materials"},
    {"name": "ivysaur", "bid": 9496744, "height": 1, "weight": 13, "category": "Agricultural & Botanical"},
    {"name": "bulbasaur", "bid": 8555272, "height": 0.7, "weight": 6.9, "category": "Agricultural & Botanical"},
    {"name": "rhyhorn", "bid": 8405188, "height": 1, "weight": 115, "category": "Mineral & Geological"},
    {"name": "lapras", "bid": 6592696, "height": 2.5, "weight": 220, "category": "Transportation & Aerospace"},
    {"name": "psyduck", "bid": 5642944, "height": 0.8, "weight": 19.6, "category": "Marine & Aquatic"},
    {"name": "magnemite", "bid": 5623504, "height": 0.3, "weight": 6, "category": "Energy & Electrical"},
    {"name": "magneton", "bid": 5452864, "height": 1, "weight": 60, "category": "Energy & Electrical"},
    {"name": "rapidash", "bid": 5399296, "height": 1.7, "weight": 95, "category": "Energy & Electrical"},
    {"name": "jolteon", "bid": 4717924, "height": 0.8, "weight": 24.5, "category": "Energy & Electrical"},
    {"name": "porygon", "bid": 4483348, "height": 0.8, "weight": 36.5, "category": "Specialty & Advanced Materials"},
    {"name": "diglett", "bid": 4467076, "height": 0.2, "weight": 0.8, "category": "Mineral & Geological"},
    {"name": "chansey", "bid": 4445764, "height": 1.1, "weight": 34.6, "category": "Biological & Pharmaceutical"},
    {"name": "magikarp", "bid": 3714820, "height": 0.9, "weight": 10, "category": "Marine & Aquatic"},
    {"name": "pidgey", "bid": 3625540, "height": 0.3, "weight": 1.8, "category": "Transportation & Aerospace"},
    {"name": "gloom", "bid": 3158512, "height": 0.8, "weight": 8.6, "category": "Agricultural & Botanical"},
    {"name": "growlithe", "bid": 3127876, "height": 0.7, "weight": 19, "category": "Energy & Electrical"},
    {"name": "squirtle", "bid": 2983732, "height": 0.5, "weight": 9, "category": "Marine & Aquatic"},
    {"name": "paras", "bid": 2964040, "height": 0.3, "weight": 5.4, "category": "Biological & Pharmaceutical"},
    {"name": "victreebel", "bid": 2940304, "height": 1.7, "weight": 15.5, "category": "Agricultural & Botanical"},
    {"name": "charmander", "bid": 2873140, "height": 0.6, "weight": 8.5, "category": "Energy & Electrical"},
    {"name": "arbok", "bid": 2869828, "height": 3.5, "weight": 65, "category": "Chemical & Industrial"},
    {"name": "pidgeotto", "bid": 2869828, "height": 1.1, "weight": 30, "category": "Transportation & Aerospace"},
    {"name": "parasect", "bid": 2864968, "height": 1, "weight": 29.5, "category": "Biological & Pharmaceutical"},
    {"name": "shellder", "bid": 2819332, "height": 0.3, "weight": 4, "category": "Marine & Aquatic"},
    {"name": "tentacruel", "bid": 2757400, "height": 1.6, "weight": 55, "category": "Marine & Aquatic"},
    {"name": "rhydon", "bid": 2598856, "height": 1.9, "weight": 120, "category": "Mineral & Geological"},
    {"name": "krabby", "bid": 2583376, "height": 0.4, "weight": 6.5, "category": "Marine & Aquatic"},
    {"name": "golem", "bid": 2579200, "height": 1.4, "weight": 300, "category": "Mineral & Geological"},
    {"name": "tangela", "bid": 2497552, "height": 1, "weight": 35, "category": "Agricultural & Botanical"},
    {"name": "abra", "bid": 2228632, "height": 0.9, "weight": 19.5, "category": "Optical & Sensory"},
    {"name": "kakuna", "bid": 1881256, "height": 0.6, "weight": 10, "category": "Structural & Protective"},
    {"name": "poliwrath", "bid": 1815208, "height": 1.3, "weight": 54, "category": "Marine & Aquatic"},
    {"name": "fearow", "bid": 1795012, "height": 1.2, "weight": 38, "category": "Transportation & Aerospace"},
    {"name": "staryu", "bid": 1771780, "height": 0.8, "weight": 34.5, "category": "Marine & Aquatic"},
    {"name": "muk", "bid": 1744072, "height": 1.2, "weight": 30, "category": "Chemical & Industrial"},
    {"name": "arcanine", "bid": 1576576, "height": 1.9, "weight": 155, "category": "Energy & Electrical"},
    {"name": "persian", "bid": 1520224, "height": 1, "weight": 32, "category": "Specialty & Advanced Materials"},
    {"name": "metapod", "bid": 1498408, "height": 0.7, "weight": 9.9, "category": "Structural & Protective"},
    {"name": "magmar", "bid": 1461616, "height": 1.3, "weight": 44.5, "category": "Energy & Electrical"},
    {"name": "beedrill", "bid": 1436728, "height": 1, "weight": 29.5, "category": "Biological & Pharmaceutical"},
    {"name": "venusaur", "bid": 1397248, "height": 2, "weight": 100, "category": "Agricultural & Botanical"},
    {"name": "meowth", "bid": 1366864, "height": 0.4, "weight": 4.2, "category": "Specialty & Advanced Materials"},
    {"name": "raichu", "bid": 1276936, "height": 0.8, "weight": 30, "category": "Energy & Electrical"},
    {"name": "vulpix", "bid": 1188376, "height": 0.6, "weight": 9.9, "category": "Energy & Electrical"},
    {"name": "tentacool", "bid": 1138696, "height": 0.9, "weight": 45.5, "category": "Marine & Aquatic"},
    {"name": "nidoqueen", "bid": 1044628, "height": 1.3, "weight": 60, "category": "Mineral & Geological"},
    {"name": "oddish", "bid": 984196, "height": 0.5, "weight": 5.4, "category": "Agricultural & Botanical"},
    {"name": "machamp", "bid": 960628, "height": 1.6, "weight": 130, "category": "Structural & Protective"},
    {"name": "seadra", "bid": 954016, "height": 1.2, "weight": 25, "category": "Marine & Aquatic"},
    {"name": "venonat", "bid": 937220, "height": 1, "weight": 30, "category": "Optical & Sensory"},
    {"name": "starmie", "bid": 908632, "height": 1.1, "weight": 80, "category": "Optical & Sensory"},
    {"name": "nidorino", "bid": 876868, "height": 0.9, "weight": 19.5, "category": "Chemical & Industrial"},
    {"name": "nidorina", "bid": 817936, "height": 0.8, "weight": 20, "category": "Chemical & Industrial"},
    {"name": "exeggutor", "bid": 796516, "height": 2, "weight": 120, "category": "Agricultural & Botanical"},
    {"name": "dodrio", "bid": 781696, "height": 1.8, "weight": 85.2, "category": "Transportation & Aerospace"},
    {"name": "charizard", "bid": 721696, "height": 1.7, "weight": 90.5, "category": "Energy & Electrical"},
    {"name": "hitmonchan", "bid": 687384, "height": 1.4, "weight": 50.2, "category": "Structural & Protective"},
    {"name": "cloyster", "bid": 665824, "height": 1.5, "weight": 132.5, "category": "Marine & Aquatic"},
    {"name": "venomoth", "bid": 588724, "height": 1.5, "weight": 12.5, "category": "Optical & Sensory"},
    {"name": "geodude", "bid": 535560, "height": 0.4, "weight": 20, "category": "Mineral & Geological"},
    {"name": "voltorb", "bid": 520504, "height": 0.5, "weight": 10.4, "category": "Energy & Electrical"},
    {"name": "butterfree", "bid": 520296, "height": 1.1, "weight": 32, "category": "Biological & Pharmaceutical"},
    {"name": "hypno", "bid": 503656, "height": 1.6, "weight": 75.6, "category": "Biological & Pharmaceutical"},
    {"name": "blastoise", "bid": 495856, "height": 1.6, "weight": 85.5, "category": "Marine & Aquatic"},
    {"name": "drowzee", "bid": 491632, "height": 1, "weight": 32.4, "category": "Biological & Pharmaceutical"},
    {"name": "electrode", "bid": 439648, "height": 1.2, "weight": 66.6, "category": "Energy & Electrical"},
    {"name": "electabuzz", "bid": 409556, "height": 1.1, "weight": 30, "category": "Energy & Electrical"},
    {"name": "clefable", "bid": 390148, "height": 1.3, "weight": 40, "category": "Specialty & Advanced Materials"},
    {"name": "raticate", "bid": 365632, "height": 0.7, "weight": 18.5, "category": "Biological & Pharmaceutical"},
    {"name": "nidoking", "bid": 298900, "height": 1.4, "weight": 62, "category": "Mineral & Geological"},
    {"name": "pikachu", "bid": 292552, "height": 0.4, "weight": 6, "category": "Energy & Electrical"},
    {"name": "doduo", "bid": 290756, "height": 1.4, "weight": 39.2, "category": "Transportation & Aerospace"},
    {"name": "nidoran-f", "bid": 260320, "height": 0.4, "weight": 7, "category": None},
    {"name": "kangaskhan", "bid": 250504, "height": 2.2, "weight": 80, "category": "Biological & Pharmaceutical"},
    {"name": "caterpie", "bid": 186388, "height": 0.3, "weight": 2.9, "category": "Biological & Pharmaceutical"},
    {"name": "aerodactyl", "bid": 184984, "height": 1.8, "weight": 59, "category": "Transportation & Aerospace"},
    {"name": "slowpoke", "bid": 147696, "height": 1.2, "weight": 36, "category": "Biological & Pharmaceutical"},
    {"name": "poliwhirl", "bid": 100916, "height": 1, "weight": 20, "category": "Marine & Aquatic"},
    {"name": "wigglytuff", "bid": 93960, "height": 1, "weight": 12, "category": "Specialty & Advanced Materials"},
    {"name": "ekans", "bid": 80116, "height": 2, "weight": 6.9, "category": "Biological & Pharmaceutical"},
    {"name": "kabuto", "bid": 24136, "height": 0.5, "weight": 11.5, "category": "Marine & Aquatic"},
    {"name": "koffing", "bid": 1672, "height": 0.6, "weight": 1, "category": "Chemical & Industrial"},
]


# ==========================================
# CURRENCY CONVERSION
# One exchange-rate request for the whole run.
# Rates are expressed as foreign currency per JPY.
# ==========================================

def get_exchange_rates():
    url = "https://open.er-api.com/v6/latest/JPY"

    try:
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "PokemonCommodityResearch/1.0"}
        )

        with urllib.request.urlopen(request, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))

        if data.get("result") != "success":
            raise ValueError("Exchange-rate service did not return success.")

        print("Exchange rates loaded.")
        print("Rate date:", data.get("time_last_update_utc"))

        return data["rates"], data.get("time_last_update_utc")

    except Exception as error:
        print("Currency conversion unavailable:", error)
        return None, None


CURRENCY_SYMBOLS = {
    "$": "USD",
    "US$": "USD",
    "€": "EUR",
    "£": "GBP",
    "¥": "JPY",
    "￥": "JPY",
}


def convert_to_yen(amount, currency, rates):
    currency = currency.upper().strip()

    if currency in ("YEN", "JPY", "JP¥"):
        return amount

    if not rates or currency not in rates:
        return None

    rate = rates[currency]

    if not rate:
        return None

    return amount / rate


# ==========================================
# PRICE EXTRACTION
# Reads a clearly stated price from Tavily's
# structured answer, when available.
# ==========================================

def extract_price(answer):
    if not answer:
        return None, None

    patterns = [
        r"(?:PRICE|MARKET VALUE|ESTIMATED VALUE|VALUE)\s*:\s*"
        r"(USD|EUR|GBP|JPY|CNY|CAD|AUD|CHF|INR|KRW|SGD|HKD|THB|PHP)\s*"
        r"([\d,]+(?:\.\d+)?)",

        r"(?:PRICE|MARKET VALUE|ESTIMATED VALUE|VALUE)\s*:\s*"
        r"([\$€£¥￥])\s*([\d,]+(?:\.\d+)?)",

        r"(USD|EUR|GBP|JPY|CNY|CAD|AUD|CHF|INR|KRW|SGD|HKD|THB|PHP)\s*"
        r"([\d,]+(?:\.\d+)?)",
    ]

    for pattern in patterns:
        match = re.search(pattern, answer, re.IGNORECASE)

        if match:
            first = match.group(1)
            second = match.group(2)

            if first in CURRENCY_SYMBOLS:
                currency = CURRENCY_SYMBOLS[first]
            else:
                currency = first.upper()

            amount = float(second.replace(",", ""))

            return amount, currency

    return None, None


# ==========================================
# TAVILY SEARCH
# ==========================================

def generate_query(entry):
    category = entry["category"] or "Unclassified commodity"

    return (
        f"Find a real-world commodity or product related to {category} "
        f"that has documented import or export restrictions, trade sanctions, "
        f"embargoes, government seizures, or documented illicit-market activity. "
        f"Research publicly documented cases only. "
        f"Find a credible market valuation or documented transaction value "
        f"closest to JPY {entry['bid']:,}. "
        f"Do not invent prices, sanctions, countries, or trade restrictions. "
        f"Prefer official government, customs, court, sanctions authority, "
        f"or reputable industry sources. "
        f"Return at most one strongest candidate. "
        f"Keep the answer very short and use this exact format:\n"
        f"COMMODITY: name\n"
        f"COUNTRY: country\n"
        f"TRADE STATUS: documented restriction, sanction, seizure, or illicit trade\n"
        f"PRICE: currency code and numeric amount, or Not found\n"
        f"PRICE BASIS: retail, wholesale, auction, seizure valuation, or other\n"
        f"CONNECTION: one short explanation\n"
        f"SOURCE: URL\n"
        f"If no credible match exists, say No credible match found."
    )


def research_pokemon(client, entry):
    query = generate_query(entry)

    response = client.search(
        query=query,
        search_depth="basic",
        max_results=TAVILY_RESULTS,
        include_answer="basic"
    )

    answer = response.get("answer") or "No concise answer returned."
    results = response.get("results", [])

    sources = []

    for result in results:
        url = result.get("url", "")
        title = result.get("title", "")
        content = result.get("content", "")

        if url:
            sources.append({
                "title": title,
                "url": url,
                "content": content
            })

    return answer, sources


# ==========================================
# REPORT OUTPUT
# ==========================================

def write_header(file, rates_date):
    file.write("POKEMON COMMODITY RESEARCH\n")
    file.write("=" * 65 + "\n")
    file.write(f"Research date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    file.write("Exchange-rate source: open.er-api.com\n")
    file.write(f"Exchange-rate update: {rates_date or 'Unavailable'}\n")
    file.write(f"Pokémon entries: {len(pokemon_goods)}\n")
    file.write("=" * 65 + "\n\n")


def write_result(file, entry, answer, sources, rates):
    target_bid = entry["bid"]

    price, currency = extract_price(answer)

    yen_value = None
    difference = None

    if price is not None:
        yen_value = convert_to_yen(price, currency, rates)

        if yen_value is not None:
            difference = (
                abs(yen_value - target_bid) / target_bid
            ) * 100

    file.write(f"POKEMON: {entry['name'].upper()}\n")
    file.write("-" * 65 + "\n")

    file.write(f"Winning bid: ¥{target_bid:,.0f}\n")
    file.write(f"Height: {entry['height']} m\n")
    file.write(f"Weight: {entry['weight']} kg\n")
    file.write(f"Ability category: {entry['category'] or 'Unclassified'}\n\n")

    file.write("RESEARCH RESULT\n")
    file.write(answer.strip() + "\n\n")

    if price is not None:
        file.write(f"Extracted original price: {currency} {price:,.2f}\n")

        if yen_value is not None:
            file.write(f"Converted price: ¥{yen_value:,.2f}\n")
            file.write(f"Difference from winning bid: {difference:.2f}%\n")

            if difference <= 10:
                match_quality = "Excellent price match"
            elif difference <= PREFERRED_DIFFERENCE:
                match_quality = "Good price match"
            elif difference <= 50:
                match_quality = "Acceptable price match"
            else:
                match_quality = "Distant price match"

            file.write(f"Price comparison: {match_quality}\n")
        else:
            file.write("Converted price: Unavailable - currency rate missing\n")

    else:
        file.write("Extracted price: No reliable numeric price identified\n")

    file.write("\nSOURCE LINKS\n")

    if sources:
        for source in sources:
            file.write(f"- {source['title']}\n")
            file.write(f"  {source['url']}\n")
    else:
        file.write("No source links returned.\n")

    file.write("\n" + "=" * 65 + "\n\n")
    file.flush()


# ==========================================
# MAIN PROGRAM
# ==========================================

def main():
    api_key = os.environ.get("TAVILY_API_KEY")

    if not api_key:
        print("ERROR: TAVILY_API_KEY is not set.")
        print("Set it in Command Prompt using:")
        print("set TAVILY_API_KEY=your_actual_api_key_here")
        return

    client = TavilyClient(api_key=api_key)

    print("Loading currency exchange rates...")
    rates, rates_date = get_exchange_rates()

    print(f"\nStarting research for {len(pokemon_goods)} Pokémon.")
    print("Results will be saved as they are completed.\n")

    completed = 0
    failed = 0

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        write_header(file, rates_date)

        for index, entry in enumerate(pokemon_goods, start=1):
            print(
                f"[{index}/{len(pokemon_goods)}] "
                f"Researching {entry['name']}..."
            )

            try:
                answer, sources = research_pokemon(client, entry)

                write_result(
                    file,
                    entry,
                    answer,
                    sources,
                    rates
                )

                completed += 1
                print(f"Saved: {entry['name']}")

            except KeyboardInterrupt:
                print("\nResearch interrupted. Completed results are saved.")
                break

            except Exception as error:
                failed += 1

                file.write(f"POKEMON: {entry['name'].upper()}\n")
                file.write(f"RESEARCH ERROR: {error}\n")
                file.write("=" * 65 + "\n\n")
                file.flush()

                print(f"Error researching {entry['name']}: {error}")

            if index < len(pokemon_goods):
                time.sleep(SEARCH_DELAY)

    print("\nResearch finished.")
    print(f"Successfully researched: {completed}")
    print(f"Failed searches: {failed}")
    print(f"Report saved to: {os.path.abspath(OUTPUT_FILE)}")


if __name__ == "__main__":
    main()
