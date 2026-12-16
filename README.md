# Pokémon Flask Application

An interactive Pokémon web application built with **Python, Flask, HTML, CSS, and JavaScript**, combining Pokédex functionality, Pokémon information retrieval, historical records, and an auction marketplace.

## Overview

This project is a Flask-based Pokémon application that allows users to generate random Pokémon, explore their Pokédex information, view Japanese names and Romaji translations, and retrieve previously saved Pokémon records.

It also integrates Pokémon auction information, connecting the Pokémon experience with a separate auction marketplace.

## Features

### 1. Random Pokémon Generator
- Generate a random Pokémon from the original 150 Pokémon.
- Retrieve Pokémon descriptions and abilities.
- Display Generation II Pokémon sprites.
- Switch between Silver, Crystal, and Gold sprite versions.
- Display official Pokémon artwork.

### 2. Pokémon Information
- Retrieve Pokémon descriptions and abilities.
- Display Japanese Pokémon names.
- Convert Japanese Katakana names into Romaji when a translation is unavailable.
- Retrieve Pokémon information using the PokéAPI.

### 3. Pokémon History
- Save and retrieve previously generated Pokémon.
- Browse saved Pokémon records.
- View Pokédex IDs, abilities, descriptions, and saved timestamps.

### 4. Auction Integration
- Connect Pokémon records with auction information.
- Display auction updates through an interactive flipping Pokémon card.
- Retrieve AI-generated Pokémon auction stories.
- Display final auction bids in Japanese Yen.
- Navigate to the Pokémon Auction Marketplace.

### 5. External Integrations
- **PokéAPI** – Pokémon information, species data, sprites, and official artwork.
- **Tracking-ISS** – Link to the International Space Station tracking project.
- **Flask Backend** – Handles Pokémon retrieval, record management, and synchronization.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| HTML5 | Application structure |
| CSS3 | Styling and animations |
| JavaScript | Interactive functionality |
| SQLite | Data persistence |
| PokéAPI | Pokémon information and artwork |

<img width="1866" height="861" alt="Screenshot 2026-12-16 122149" src="https://github.com/user-attachments/assets/de6c3f3f-3c4e-4765-a731-b3fe52a076a3" />
<img width="1826" height="852" alt="Screenshot 2026-12-08 180622" src="https://github.com/user-attachments/assets/f055739c-f7a0-4879-9bd0-740b126b68dd" />

1. Clone the repository:

   ```bash
   git clone https://github.com/Maattthhhh/Pokemon-flask.git
   ```

2. Navigate to the project directory:

   ```bash
   cd Pokemon-flask
   ```

3. Install the required dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Run the Flask application:

   ```bash
   python app.py
   ```

5. Open your browser:

   ```text
   http://127.0.0.1:5000
   ```

## Project Structure

```text
Pokemon-flask/
│
├── app.py
├── pokemon.db
├── requirements.txt
│
├── static/
│   ├── pokemon_dictionary.js
│   ├── pokeball.jpg
│   └── ...
│
└── templates/
    └── index.html
```

*Note: The project structure above is illustrative. Additional files and folders may be present.*

## External Resources

- [PokéAPI](https://pokeapi.co/)
- [Pokémon Official Website](https://www.pokemon.com/)
- [Tracking-ISS Project](https://maattthhhh.github.io/Tracking-ISS/tracking_iss.html)

## Author

**Maattthhhh**

GitHub: [@Maattthhhh](https://github.com/Maattthhhh)
