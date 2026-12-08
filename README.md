# National Agriculture Portal — Vivasayi

Official AI-powered farming support portal providing multilingual assistance, working-capital expense tracking, crop disease diagnostics, and localized agromet weather advisories for Indian agriculture.

## Features

- **AI Assistant (8 Languages):** Interactive chat in English, हिंदी, தமிழ், తెలుగు, ಕನ್ನಡ, मराठी, বাংলা, and ગુજરાતી with browser voice-input support. Uses Gemini API when `GEMINI_API_KEY` is set, with a built-in offline Vivasayi Agricultural Expert fallback.
- **Expense Ledger:** Track farm income and expenditure with automatic working-capital balance calculation and browser persistence.
- **Farm Doctor (E-Doctor Clinic):** Upload crop leaf photos (`JPG`, `PNG`, `WEBP`, `BMP`) for automated disease identification, infection density, and treatment protocols.
- **Agromet Weather Advisory:** Localized temperature, humidity, wind velocity, rain probability, and actionable field advisories.

## Project Structure

```text
National-Agriculture-Portal/
├── app.py                  # Flask backend (/ , /chat , /diagnose)
├── requirements.txt        # Python dependencies
├── .env.example            # Optional environment variables
├── .gitignore
├── templates/
│   └── index.html          # Portal HTML template
├── static/
│   ├── css/
│   │   └── style.css       # Portal styles
│   └── js/
│       └── app.js          # Frontend state, chat, ledger, doctor, weather
└── tests/
    └── test_app.py         # Automated backend tests
```

## Setup & Run Locally

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000/` in your browser.

## Run Tests

```bash
python -m unittest discover -s tests -v
```
