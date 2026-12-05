import os
import re
import requests
import random
from bs4 import BeautifulSoup as soup
from flask import Flask, render_template, send_from_directory, jsonify, request
import sqlite3
import json
from dotenv import load_dotenv
from pathlib import Path

iss_db = Path(__file__).resolve().parent.parent / "tracking-iss-flask" / "iss_history.db"

load_dotenv()
hubspot_key = os.getenv("HUBSPOT_SERVICE_KEY")
headers = {
    "Authorization": f"Bearer {hubspot_key}"
}
my_email = os.getenv("MY_SCRAPER_EMAIL", "satoshi.kon.fanboy@gmail.com")
app = Flask(__name__)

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
        CREATE TABLE IF NOT EXISTS pokemon_iss_assignments (
            pokemon_id INTEGER PRIMARY KEY,
            iss_record_id INTEGER NOT NULL UNIQUE,
            assigned_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (pokemon_id) REFERENCES pokemon(id)
        )
    """)
    conn.commit()
    conn.close()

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

    # Randomly select unique ISS observations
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
            iss.temperature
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
            "iss_temperature": record["temperature"]
        }

        response = requests.patch(
            url,
            headers=headers,
            json={"properties": properties}
        )
        if response.status_code != 200:
            print("HubSpot error:", response.text)
            response.raise_for_status()

        updated += 1

    print("HubSpot products updated with ISS data:", updated)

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
            (id, name, abilities, description)
            VALUES (?, ?, ?, ?)
        """, (
            ash['id'],
            ash['name'],
            json.dumps(abilities),
            cleaned_text
        ))

        conn.commit()
        conn.close()

        return jsonify(cleaned_text=cleaned_text, abilities=abilities)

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


@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory('static', filename)

if __name__ == '__main__':
    create_database()
    app.run(debug=True)