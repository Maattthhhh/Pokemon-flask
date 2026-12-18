import os
import requests
import random
from bs4 import BeautifulSoup as soup
from flask import Flask, render_template, send_from_directory, jsonify, request
import sqlite3
from dotenv import load_dotenv
from pathlib import Path
from contextlib import closing
from flask_cors import CORS
from datetime import datetime, timezone
import json
import re

DJANGO_API_URL = "http://127.0.0.1:8000/api/tasks/"
iss_db = Path(__file__).resolve().parent.parent / "tracking-iss-flask" / "iss_history.db"

load_dotenv()
gemini_key = os.getenv("GEMINI_API_KEY")
hubspot_key = os.getenv("HUBSPOT_SERVICE_KEY")
headers = {
    "Authorization": f"Bearer {hubspot_key}"
}
my_email = os.getenv("MY_SCRAPER_EMAIL", "satoshi.kon.fanboy@gmail.com")
app = Flask(__name__)
CORS(app, origins=["https://maattthhhh.github.io"])

def create_database():
    conn = sqlite3.connect('pokemon.db')
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pokemon (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            abilities TEXT,
            description TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS hubspot_sync (
            pokemon_id INTEGER PRIMARY KEY,
            hubspot_product_id TEXT NOT NULL,
            synced_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (pokemon_id) REFERENCES pokemon(id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pokemon_ai_stories (
            pokemon_id INTEGER PRIMARY KEY,
            final_yen_bid INTEGER NOT NULL,
            story TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (pokemon_id) REFERENCES pokemon(id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pokemon_iss_assignments (
            pokemon_id INTEGER PRIMARY KEY,
            iss_record_id INTEGER NOT NULL UNIQUE,
            assigned_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (pokemon_id) REFERENCES pokemon(id)
        )
    """)
    conn.commit()
    conn.close()

COLLATZ_DATABASE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "Collatz-flask",
    "collatz.db"
)
print("Using Collatz database:", os.path.abspath(COLLATZ_DATABASE))

if not os.path.isfile(COLLATZ_DATABASE):
    raise FileNotFoundError(
        f"Collatz database not found: {COLLATZ_DATABASE}"
    )

def get_collatz_db():
    conn = sqlite3.connect(COLLATZ_DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def assign_iss_records():
    conn = sqlite3.connect('pokemon.db')
    # Get Pokémon already linked to HubSpot
    pokemon = conn.execute("""
        SELECT pokemon_id
        FROM hubspot_sync
    """).fetchall()
    existing = conn.execute("""
        SELECT pokemon_id, iss_record_id
        FROM pokemon_iss_assignments
    """).fetchall()

    assigned_pokemon = {row[0] for row in existing}
    used_records = {row[1] for row in existing}
    pokemon_to_assign = [
        row[0] for row in pokemon
        if row[0] not in assigned_pokemon
    ]

    iss_conn = sqlite3.connect(iss_db)
    iss_records = iss_conn.execute("""
        SELECT id
        FROM iss_records
    """).fetchall()

    iss_conn.close()

    available_records = [
        row[0] for row in iss_records
        if row[0] not in used_records
    ]
    if len(available_records) < len(pokemon_to_assign):
        print("Not enough unused ISS records. Assigning what's available.")
        pokemon_to_assign = pokemon_to_assign[:len(available_records)]

    selected_records = random.sample(
        available_records,
        len(pokemon_to_assign)
    )

    assignments = list(zip(pokemon_to_assign, selected_records))
    conn.executemany("""
        INSERT INTO pokemon_iss_assignments
        (pokemon_id, iss_record_id)
        VALUES (?, ?)
    """, assignments)

    conn.commit()

    total = conn.execute("""
        SELECT COUNT(*)
        FROM pokemon_iss_assignments
    """).fetchone()[0]

    conn.close()

    print("New ISS assignments:", len(assignments))
    print("Total ISS assignments:", total)

def sync_iss_to_hubspot():
    conn = sqlite3.connect('pokemon.db')
    conn.row_factory = sqlite3.Row
    conn.execute("ATTACH DATABASE ? AS issdb", (str(iss_db),))
    records = conn.execute("""
        SELECT
            hs.hubspot_product_id,
            iss.id,
            iss.recorded_at,
            iss.location,
            iss.latitude,
            iss.longitude,
            iss.weather,
            iss.temperature,
            iss.wiki_title,
            iss.wiki_url,
            iss.wiki_description,
            iss.wiki_image
        FROM hubspot_sync hs
        JOIN pokemon_iss_assignments pa
            ON hs.pokemon_id = pa.pokemon_id
        JOIN issdb.iss_records iss
            ON pa.iss_record_id = iss.id
    """).fetchall()
    conn.close()
    updated = 0

    for record in records:
        url = (
            "https://api.hubapi.com/crm/v3/objects/products/"
            f"{record['hubspot_product_id']}"
        )
        properties = {
            "iss_record_id": record["id"],
            "iss_observed_at": record["recorded_at"],
            "iss_location": record["location"] or "",
            "iss_latitude": record["latitude"],
            "iss_longitude": record["longitude"],
            "iss_weather": record["weather"] or "",
            "iss_temperature": round(float(str(record["temperature"]).replace("°C", "").strip())),
            "wikipedia_title": record["wiki_title"] or "",
            "wikipedia_url": record["wiki_url"] or "",
            "wikipedia_description": record["wiki_description"] or "",
            "wikipedia_image": record["wiki_image"] or ""
        }
        response = requests.patch(
            url,
            headers=headers,
            json={"properties": properties}
        )
        if not response.ok:
            print("HubSpot status:", response.status_code)
            print("HubSpot response:", response.text)
            return False
        updated += 1
    print("HubSpot products updated with ISS data:", updated)
    return True


@app.route('/save_iss_observation', methods=['POST'])
def save_iss_observation():
    data = request.get_json()

    if not data or not all(
        key in data for key in ['latitude', 'longitude', 'location', 'weather', 'temperature']
    ):
        return jsonify({"status": "error", "message": "Missing ISS data"}), 400

    connection = sqlite3.connect(iss_db)
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO iss_records
        (
            recorded_at,
            latitude,
            longitude,
            location,
            weather,
            temperature,
            wiki_title,
            wiki_url,
            wiki_description,
            wiki_image
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        data['latitude'],
        data['longitude'],
        data['location'],
        data['weather'],
        data['temperature'],
        data.get('wiki_title'),
        data.get('wiki_url'),
        data.get('wiki_description'),
        data.get('wiki_image')
    ))

    connection.commit()
    connection.close()
    assign_iss_records()
    hubspot_synced = sync_iss_to_hubspot()

    if not hubspot_synced:
        return jsonify({
            "status": "partial_success",
            "message": "ISS observation saved, but HubSpot synchronization failed."
        }), 502

    return jsonify({
        "status": "success",
        "message": "ISS observation saved and HubSpot synchronization completed."
            if hubspot_synced
            else "ISS observation saved, but HubSpot synchronization failed."
    }), 200

def sync_pokemon_to_hubspot():
    if not hubspot_key:
        print("HubSpot Service Key is missing.")
        return
    product_url = "https://api.hubapi.com/crm/v3/objects/products"

    conn = sqlite3.connect('pokemon.db')
    conn.row_factory = sqlite3.Row

    pokemon_records = conn.execute("""
        SELECT *
        FROM pokemon
    """).fetchall()

    for pokemon in pokemon_records:
        pokemon_id = str(pokemon['id'])
        properties = {
            "name": pokemon['name'],
            "description": pokemon['description'] or "",
            "hs_sku": pokemon_id,
            "abilities": ", ".join(json.loads(pokemon['abilities'] or "[]"))
        }
        try:
            search_response = requests.post(
                f"{product_url}/search",
                headers=headers,
                json={
                    "filterGroups": [{
                        "filters": [{
                            "propertyName": "hs_sku",
                            "operator": "EQ",
                            "value": pokemon_id
                        }]
                    }],
                    "properties": ["name", "hs_sku"],
                    "limit": 2
                },
                timeout=20
            )
            search_response.raise_for_status()
            if not search_response.ok:
                print("Search error:", search_response.status_code)
                print(search_response.text)
                continue
            results = search_response.json()['results']

            if len(results) > 1:
                print(f"Multiple HubSpot products found for {pokemon['name']}. Skipping.")
                continue

            if len(results) == 1:
                # Update the existing product
                product_id = results[0]['id']

                response = requests.patch(
                    f"{product_url}/{product_id}",
                    headers=headers,
                    json={"properties": properties},
                    timeout=20
                )
                action = "Updated"

            else:
                response = requests.post(
                    product_url,
                    headers=headers,
                    json={"properties": properties},
                    timeout=20
                )
                action = "Created"

            if response.ok:
                product_id = response.json()['id']
                conn.execute("""
                    INSERT OR REPLACE INTO hubspot_sync
                    (pokemon_id, hubspot_product_id)
                    VALUES (?, ?)
                """, (pokemon['id'], product_id))
                conn.commit()
                print(f"{action}: {pokemon['name']} | HubSpot ID: {product_id}")
            else:
                print(f"HubSpot error for {pokemon['name']}:")
                print(response.status_code, response.text)
        except requests.RequestException as error:
            print(f"Connection error for {pokemon['name']}: {error}")

    conn.close()
@app.route('/sync_pokemon', methods=['POST'])
def sync_pokemon():
    sync_pokemon_to_hubspot()
    assign_iss_records()
    sync_iss_to_hubspot()
    return jsonify({
        "message": "Pokémon and ISS synchronization finished."
    })

@app.route('/get_auction_history/<int:pokemon_id>', methods=['GET'])
def get_auction_history(pokemon_id):
    with closing(get_collatz_db()) as conn:
        auctions = conn.execute("""
            SELECT id, starting_number, iterations, max_value,
                   pokemon_id, pokemon_name, created_at
            FROM collatz_records
            WHERE pokemon_id = ?
            ORDER BY created_at DESC
        """, (pokemon_id,)).fetchall()
        if not auctions:
            auctions = conn.execute("""
                SELECT auction_id AS id, starting_number,
                       iterations, max_value, pokemon_id,
                       pokemon_name, created_at
                FROM pokemon_auctions
                WHERE pokemon_id = ?
                ORDER BY created_at DESC
            """, (pokemon_id,)).fetchall()
    return jsonify({
        "pokemon_id": pokemon_id,
        "auction_history": [dict(row) for row in auctions]
    })
@app.route('/get_all_auction_history')
def get_all_auction_history():
    with closing(get_collatz_db()) as conn:
        auctions = conn.execute("""
            SELECT id, starting_number, iterations, max_value,
                   pokemon_id, pokemon_name, created_at
            FROM collatz_records
            WHERE pokemon_id IS NOT NULL
            ORDER BY created_at DESC
        """).fetchall()
    return jsonify({
        "auction_history": [dict(row) for row in auctions]
    })

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/get_pokemon')
def get_pokemon():
    AD = request.args.get('pokemonName')
    ketchum = AD.lower()
    req = requests.get("https://pokeapi.co/api/v2/pokemon/" + ketchum)

    if req.status_code == 200:
        ash = req.json()
        abilities = []

        for ability in ash['abilities']:
            abilities.append(ability['ability']['name'])
            height = ash['height'] / 10
            weight = ash['weight'] / 10
    else:
        return jsonify(cleaned_text="Pokemon not found!")

    my_url = "https://pokemondb.net/pokedex/" + AD
    headers = {
        "User-Agent": f"Maattthhhh ({my_email}) Python-requests"
    }

    try:
        response = requests.get(my_url, headers=headers)

        if response.status_code != 200:
            return jsonify(cleaned_text=f"Could not find a page for {my_url}!")

        page_soup = soup(response.content, "html.parser")
        paragraphs = page_soup.find_all('p')
        filter_phrases = ["was the", "is the", "are the", "was a", "is a", "are a"]
        cleaned_text = ""

        for p in paragraphs:
            paragraph_text = p.get_text().lower()

            if any(phrase in paragraph_text for phrase in filter_phrases):
                text_with_notations = p.get_text()
                cleaned_text = re.sub(r'\[\d+\]', '', text_with_notations)

                print()
                print(cleaned_text)
                print()

        # Save Pokémon AFTER the loop
        conn = sqlite3.connect('pokemon.db')
        conn.execute("""
            INSERT OR REPLACE INTO pokemon
            (id, name, abilities, description, height_m, weight_kg)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            ash['id'],
            ash['name'],
            json.dumps(abilities),
            cleaned_text,
            height,
            weight
        ))
        conn.commit()
        conn.close()

        # Retrieve Pokémon auction history
        with closing(get_collatz_db()) as auction_conn:
            auctions = auction_conn.execute("""
                SELECT id, starting_number, iterations,
                       max_value, created_at
                FROM collatz_records
                WHERE pokemon_id = ?
                ORDER BY created_at DESC
            """, (ash['id'],)).fetchall()

            if not auctions:
                auctions = auction_conn.execute("""
                    SELECT auction_id AS id, starting_number,
                           iterations, max_value, created_at
                    FROM pokemon_auctions
                    WHERE pokemon_id = ?
                    ORDER BY created_at DESC
                """, (ash['id'],)).fetchall()

        with closing(sqlite3.connect('pokemon.db')) as iss_conn:
            iss_conn.row_factory = sqlite3.Row
            iss_conn.execute(
                "ATTACH DATABASE ? AS issdb",
                (str(iss_db),)
            )
            iss_observation = iss_conn.execute("""
                SELECT
                    iss.id,
                    iss.recorded_at,
                    iss.location,
                    iss.latitude,
                    iss.longitude,
                    iss.weather,
                    iss.temperature
                FROM pokemon_iss_assignments pa
                JOIN issdb.iss_records iss
                    ON pa.iss_record_id = iss.id
                WHERE pa.pokemon_id = ?
            """, (ash['id'],)).fetchone()
        return jsonify(
            cleaned_text=cleaned_text,
            abilities=abilities,
            auction_history=[dict(row) for row in auctions],
            iss_observation=dict(iss_observation) if iss_observation else None
        )
    except Exception as e:
        return jsonify(cleaned_text=f"An error occurred: {str(e)}")

@app.route('/get_pokemon_records')
def get_pokemon_records():
    conn = sqlite3.connect('pokemon.db')
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, name, abilities, description, created_at
        FROM pokemon
        ORDER BY id
    """)

    records = cursor.fetchall()
    conn.close()
    pokemon_records = []

    for record in records:
        pokemon_records.append({
            'id': record[0],
            'name': record[1],
            'abilities': json.loads(record[2]),
            'description': record[3],
            'created_at': record[4]
        })
    return jsonify(pokemon_records)

@app.route('/get_pokemon_story')
def get_pokemon_story():
    pokemon_id = request.args.get('pokemon_id', type=int)
    print("DATABASE:", os.path.abspath('pokemon.db'))
    print("REQUESTED POKEMON ID:", pokemon_id)
    with closing(sqlite3.connect('pokemon.db')) as conn:
        conn.row_factory = sqlite3.Row
        story = conn.execute("""
            SELECT final_yen_bid, story
            FROM pokemon_ai_stories
            WHERE pokemon_id = ?
        """, (pokemon_id,)).fetchone()

    if story:
        return jsonify(
            final_yen_bid=story['final_yen_bid'],
            story=story['story']
        )
    return jsonify(story=None)

@app.route('/auction')
def auction():
    return render_template('auction.html')
@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory('static', filename)

@app.route('/generate_auction_story/<int:pokemon_id>', methods=['POST'])
def generate_auction_story(pokemon_id):
    if not gemini_key:
        return jsonify({"error": "GEMINI_API_KEY missing"}), 500
    # 1. Grab Pokémon + ISS + Wikipedia data from pokemon.db / issdb
    with closing(sqlite3.connect('pokemon.db')) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("ATTACH DATABASE ? AS issdb", (str(iss_db),))
        poke_iss = conn.execute("""
            SELECT
                p.name, p.abilities, p.description,
                iss.recorded_at, iss.location, iss.weather, iss.temperature,
                iss.wiki_title, iss.wiki_description
            FROM pokemon p
            LEFT JOIN pokemon_iss_assignments pa ON p.id = pa.pokemon_id
            LEFT JOIN issdb.iss_records iss ON pa.iss_record_id = iss.id
            WHERE p.id = ?
        """, (pokemon_id,)).fetchone()
    if not poke_iss:
        return jsonify({"error": "Pokémon not found in database"}), 404
    
    # 2. Grab latest auction record
    with closing(get_collatz_db()) as auction_conn:
        auction = auction_conn.execute("""
            SELECT starting_number, iterations, max_value, created_at
            FROM collatz_records
            WHERE pokemon_id = ?
            ORDER BY created_at DESC
            LIMIT 1
        """, (pokemon_id,)).fetchone()

        if not auction:
            auction = auction_conn.execute("""
                SELECT starting_number, iterations, max_value, created_at
                FROM pokemon_auctions
                WHERE pokemon_id = ?
                ORDER BY created_at DESC
                LIMIT 1
            """, (pokemon_id,)).fetchone()
    if not auction:
        return jsonify({"error": "No auction record found for this Pokémon"}), 404

    # Replace this with however your Collatz app calculates Yen
    final_yen_bid = auction["max_value"]

    with closing(sqlite3.connect('pokemon.db')) as conn:
        conn.row_factory = sqlite3.Row
        existing_story = conn.execute("""
            SELECT story
            FROM pokemon_ai_stories
            WHERE pokemon_id = ?
        """, (pokemon_id,)).fetchone()

    if existing_story:
        return jsonify({
            "pokemon": poke_iss["name"],
            "final_yen_bid": final_yen_bid,
            "story": existing_story["story"]
        })

    prompt = f"""
    You are an unhinged, overly paranoid black-market orbital Pokémon auctioneer.

    Write a bizarre 2-3 paragraph story explaining WHY the final auction bid landed
    on ¥{final_yen_bid:,} JPY.

    Weave ALL of these real facts together into an eerie conspiracy/incident:
    - Pokémon: {poke_iss['name'].title()}
    - Abilities: {poke_iss['abilities']}
    - Pokédex Lore: {poke_iss['description']}
    - Capture / ISS Flyover Location: {poke_iss['location'] or 'Open Ocean'}
    - Local Weather at Capture: {poke_iss['weather'] or 'Unknown'}, {poke_iss['temperature']}
    - Wikipedia Fact About Capture Site ({poke_iss['wiki_title']}): {poke_iss['wiki_description'] or 'No wiki data'}
    
    - Auction Records (the ONLY bidding statistics):
    Starting price: ¥{auction['starting_number']:,}
    Number of chaotic bids and outbids: {auction['iterations']}
    Winning bid: ¥{auction['max_value']:,}

    IMPORTANT AUCTION RULES:
    - DO NOT mention the Collatz Conjecture.
    - DO NOT mention mathematical sequences, algorithms, or calculations.
    - ONLY the three explicitly listed auction fields below are auction statistics.
    - Starting price refers exclusively to auction['starting_number'].
    - Number of bids and outbids refers exclusively to auction['iterations'].
    - Winning bid refers exclusively to auction['max_value'].
    - NEVER interpret geographical coordinates, latitude, longitude,
    temperature, weather data, or other Pokémon information as bidding figures.
    - NEVER use latitude or longitude as currency or auction prices.
    - Treat all geographical and environmental information as story context,
    not financial data.

    Analyze whether ¥{final_yen_bid:,} was a steal, an overpay, or a money laundering scheme.

    Be funny, specific, bizarre, and theatrical.
    """
    payload = {
        "input": prompt,
        "model": "gemini-3-flash-preview"
    }
    try:
        response = requests.post(
            "https://generativelanguage.googleapis.com/v1beta/interactions",
            headers={
                "x-goog-api-key": gemini_key,
                "Content-Type": "application/json"
            },
            json=payload,
            timeout=(15, 180)
        )
    except requests.exceptions.Timeout:
        return jsonify({
            "error": "Gemini took too long to respond. Please try again later."
        }), 504

    response_data = response.json()
    if response.status_code != 200:
        return jsonify({
            "error": response_data.get("error", {}).get("message", "Gemini API request failed"),
            "code": response_data.get("error", {}).get("code")
        }), response.status_code

    story = ""

    for step in response_data.get("steps", []):
        if step.get("type") == "model_output":
            for content in step.get("content", []):
                if content.get("type") == "text":
                    story += content.get("text", "")

    if not story:
        return jsonify({"error": "Gemini returned no story"}), 502
        # 5. Save AI sales pitch to pokemon.db
    
    with closing(sqlite3.connect('pokemon.db')) as conn:
        conn.execute("""
            INSERT INTO pokemon_ai_stories
            (pokemon_id, final_yen_bid, story)
            VALUES (?, ?, ?)
        """, (pokemon_id, final_yen_bid, story))
        conn.commit()
        # 6. Sync AI sales pitch to HubSpot
    
    with closing(sqlite3.connect('pokemon.db')) as conn:
        conn.row_factory = sqlite3.Row
        hubspot_product = conn.execute("""
            SELECT hubspot_product_id
            FROM hubspot_sync
            WHERE pokemon_id = ?
        """, (pokemon_id,)).fetchone()

    if hubspot_product:
        hubspot_response = requests.patch(
            f"https://api.hubapi.com/crm/v3/objects/products/{hubspot_product['hubspot_product_id']}",
            headers=headers,
            json={
                "properties": {
                    "ai_sales_pitch": story
                }
            },
            timeout=30
        )
        if hubspot_response.status_code != 200:
            print("HubSpot story sync failed:", hubspot_response.status_code)
            print(hubspot_response.text)
    
    return jsonify({
        "pokemon": poke_iss["name"],
        "final_yen_bid": final_yen_bid,
        "story": story
    })

@app.route('/api/django-tasks', methods=['GET', 'POST'])
def add_django_task():
    if request.method == 'GET':
        response = requests.get(
            DJANGO_API_URL,
            timeout=10
    )
    else:
        data = request.get_json()
        response = requests.post(
            DJANGO_API_URL + "add/",
            json=data,
            timeout=10
    )

    return jsonify(response.json()), response.status_code

@app.route('/django-tasks')
def django_tasks_page():
    return render_template('django_tasks.html')

if __name__ == '__main__':
    create_database()
    app.run(debug=True)