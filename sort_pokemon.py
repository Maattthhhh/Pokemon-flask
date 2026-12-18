import sqlite3
import json
import re
from collections import defaultdict

DB_PATH = "pokemon.db"

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

cursor.execute("""
    SELECT id, name, abilities, description
    FROM pokemon
    ORDER BY name COLLATE NOCASE
""")

records = cursor.fetchall()

pokemon_types = defaultdict(list)
pokemon_abilities = defaultdict(list)

for pokemon in records:

    name = pokemon["name"].capitalize()

    # Extract Pokémon types from description
    description = pokemon["description"] or ""

    type_match = re.search(
        r'\b([A-Za-z]+(?:\s*/\s*[A-Za-z]+)?)\s+type\b',
        description,
        re.IGNORECASE
    )

    if type_match:
        types = [
            item.strip().lower()
            for item in type_match.group(1).split("/")
        ]

        for pokemon_type in types:
            pokemon_types[pokemon_type].append(name)

    # Extract abilities from JSON
    abilities = pokemon["abilities"] or "[]"

    try:
        abilities = json.loads(abilities)
    except json.JSONDecodeError:
        abilities = []

    for ability in abilities:
        pokemon_abilities[ability].append(name)


# DISPLAY RESULTS

print("\n========== POKEMON TYPES ==========\n")

for pokemon_type in sorted(pokemon_types):
    pokemon_list = sorted(pokemon_types[pokemon_type])

    print(f"{pokemon_type.upper()} ({len(pokemon_list)})")
    print(", ".join(pokemon_list))
    print()


print("\n========== POKEMON ABILITIES ==========\n")

for ability in sorted(pokemon_abilities):
    pokemon_list = sorted(pokemon_abilities[ability])

    print(f"{ability.upper()} ({len(pokemon_list)})")
    print(", ".join(pokemon_list))
    print()


print("========== SUMMARY ==========")
print(f"Total Pokémon records: {len(records)}")
print(f"Unique Pokémon types: {len(pokemon_types)}")
print(f"Unique abilities: {len(pokemon_abilities)}")

conn.close()
