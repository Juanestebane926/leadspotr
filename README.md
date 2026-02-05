# Google Maps Business Scraper

**Find business leads directly from Google Maps - 100% Free, no API keys required for scraping.**

A Python tool that automates Google Maps searches to find businesses, extract contact information, and optionally analyze their websites using AI.

## What does this project do?

This scraper helps you **find businesses that need a website** or have outdated websites. It's perfect for:

- **Web developers** looking for potential clients
- **Marketing agencies** generating leads
- **Market research** in any city worldwide

### Key Features

| Feature | Description |
|---------|-------------|
| **100% Free** | No paid APIs, no usage limits |
| **Global** | Search businesses in any city worldwide |
| **AI Analysis** | Evaluate websites with Gemini (free) or GPT |
| **Export** | Excel, CSV and JSON formats |
| **Visible Mode** | Watch the browser while scraping |

---

## Prerequisites

Before starting, make sure you have:

- **Python 3.10 or higher** - [Download here](https://python.org/downloads)
- **Git** (optional) - [Download here](https://git-scm.com/downloads)

---

## Step-by-Step Installation

### Step 1: Download the project

**Option A: With Git (recommended)**
```bash
git clone https://github.com/your-username/google-maps-scrapper.git
cd google-maps-scrapper
```

**Option B: Download ZIP**
1. Click the green "Code" button above
2. Select "Download ZIP"
3. Extract the file and open a terminal in that folder

### Step 2: Install UV (dependency manager)

**On Windows (PowerShell):**
```powershell
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**On Mac/Linux:**
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Step 3: Install dependencies

```bash
uv sync
```

### Step 4: Install the automated browser

```bash
uv run playwright install chromium
```

### Done! You can now use the scraper

---

## How to Use the Scraper

### Basic Search

```bash
# Search restaurants in Bogota
uv run python -m src.cli_free search "restaurantes" "Bogota, Colombia"

# Search dentists in Madrid
uv run python -m src.cli_free search "dentistas" "Madrid, Spain"

# Search hotels in Paris with more results
uv run python -m src.cli_free search "hotels" "Paris, France" --max 50
```

### Watch the browser while scraping

```bash
uv run python -m src.cli_free search "gyms" "Lima, Peru" --visible
```

### Quick demo (5 results)

```bash
uv run python -m src.cli_free demo
```

---

## AI Analysis (Optional)

AI analysis allows you to automatically evaluate the websites of the businesses you find to identify which ones need improvements.

### Step 1: Get a FREE Gemini API Key

1. Go to **[Google AI Studio](https://aistudio.google.com/api-keys)**
2. Sign in with your Google account
3. Click **"Create API Key"**
4. Copy the generated API key

> **Note:** The Gemini API is **FREE** with a generous limit of ~60 requests/minute

### Step 2: Configure the API Key

Create a `.env` file in the project folder:

```bash
# Windows
copy .env.example .env

# Mac/Linux
cp .env.example .env
```

Open the `.env` file and paste your API key:

```env
# AI Configuration
AI_PROVIDER=gemini
AI_MODEL=gemini-3.0-flash-preview

# Your API Key (FREE from https://aistudio.google.com/api-keys)
GOOGLE_GEMINI_API_KEY=your_api_key_here
```

### Step 3: Analyze websites

```bash
# Search AND analyze in a single command
uv run python -m src.cli_free search "cafeterias" "Buenos Aires" --analyze

# Or analyze a previously saved file
uv run python -m src.cli_free analyze data/search_20260101_120000.json
```

---

## Available AI Models

### Google Gemini (FREE - Recommended)

| Model | Description | Speed |
|-------|-------------|-------|
| `gemini-3.0-flash-preview` | Latest model, very fast | Fast |
| `gemini-2.0-flash` | Stable and fast | Fast |
| `gemini-2.0-flash-lite` | Lighter version | Very Fast |
| `gemini-1.5-pro` | More capable but slower | Slow |

### OpenAI GPT (Paid)

| Model | Description | Speed |
|-------|-------------|-------|
| `gpt-5.2` | Latest model | Fast |
| `gpt-5.1` | Very capable | Fast |
| `gpt-5` | Series 5 base | Fast |
| `gpt-4o-mini` | Economical | Very Fast |

### Changing Models

**Option 1: In the command**
```bash
uv run python -m src.cli_free analyze data.json --model gemini-3.0-flash-preview
```

**Option 2: In the .env file**
```env
AI_PROVIDER=gemini
AI_MODEL=gemini-3.0-flash-preview
```

**Option 3: Use OpenAI**
```env
AI_PROVIDER=openai
AI_MODEL=gpt-5.2
OPENAI_API_KEY=your_openai_api_key
```

### View available models

```bash
uv run python -m src.cli_free models
```

---

## Available Commands

| Command | Description |
|---------|-------------|
| `search` | Search businesses on Google Maps |
| `analyze` | Analyze websites with AI |
| `list-data` | View saved files |
| `models` | View available AI models |
| `demo` | Quick demonstration |

### Complete Examples

```bash
# Simple search
uv run python -m src.cli_free search "peluquerias" "Medellin, Colombia"

# Search with AI analysis
uv run python -m src.cli_free search "clinicas dentales" "Santiago, Chile" --analyze

# Search with visible browser and more results
uv run python -m src.cli_free search "gimnasios" "CDMX, Mexico" --max 30 --visible

# View saved files
uv run python -m src.cli_free list-data

# Analyze saved file with specific model
uv run python -m src.cli_free analyze data/search_xxx.json --model gemini-3.0-flash-preview

# Export to CSV instead of Excel
uv run python -m src.cli_free search "restaurantes" "Quito, Ecuador" --format csv
```

---

## File Structure

```
google-maps-scrapper/
├── data/                         # Saved results (JSON)
├── output/                       # Exported files (Excel, CSV)
├── src/
│   ├── cli_free.py              # Main CLI
│   ├── services/
│   │   └── playwright_scraper.py    # Google Maps scraper
│   └── agents/
│       └── gemini_analyzer.py       # AI analyzer
├── .env                          # Your configuration (not uploaded to Git)
├── .env.example                  # Configuration example
├── pyproject.toml                # Project dependencies
└── README.md                     # This file
```

---

## Recommended Workflow

```
1. SEARCH
   uv run python -m src.cli_free search "businesses" "city"
                          |
                          v
2. REVIEW LEADS
   - Businesses WITHOUT website = direct leads (contact them)
   - Businesses WITH website = analyze with AI
                          |
                          v
3. ANALYZE WITH AI (optional)
   uv run python -m src.cli_free analyze data/file.json
                          |
                          v
4. PRIORITIZE
   - High Lead Score = bad website, good opportunity
   - Low Lead Score = good website, difficult sale
```

---

## Supported Locations

You can search in **any location worldwide**:

- `"Bogota, Colombia"`, `"Medellin, Colombia"`
- `"CDMX, Mexico"`, `"Guadalajara, Mexico"`
- `"Buenos Aires, Argentina"`
- `"Santiago, Chile"`
- `"Madrid, Spain"`, `"Barcelona, Spain"`
- `"New York, USA"`, `"Los Angeles, USA"`
- `"Paris, France"`
- `"Berlin, Germany"`
- `"Tokyo, Japan"`

---

## Frequently Asked Questions

### Why is it free?

We use **Playwright** to automate a real browser that accesses Google Maps. We don't depend on paid APIs.

### Can I use newer models?

Yes! You can use **any model** that exists in the Gemini or OpenAI API, just type the name:

```bash
uv run python -m src.cli_free analyze data.json --model gemini-3.0-flash-preview
```

### How many businesses can I scrape?

There's no technical limit, but we recommend:
- Up to 50 results per search for better speed
- Wait a few seconds between large searches

### Can Google block me?

The scraper uses realistic wait times and browser automation to mimic normal user behavior. Temporary blocks can occur with heavy usage. If this happens, wait 15-30 minutes before trying again. For best results:
- Limit searches to 20-30 results at a time
- Wait a few seconds between searches
- Use the `--visible` flag to monitor for CAPTCHAs

---

## Disclaimer

This tool is provided for **educational and research purposes only**. 

- Web scraping may violate the Terms of Service of some websites
- Users are responsible for ensuring their use complies with applicable laws and website policies
- The authors do not encourage or condone the use of this tool for any illegal or unethical purposes
- Use responsibly and respect rate limits

---

## Troubleshooting

### Error: "playwright install"

```bash
uv run playwright install chromium --with-deps
```

### Error: "TimeoutError"

The site is slow to load. Try with `--visible` to see what's happening:

```bash
uv run python -m src.cli_free search "restaurantes" "Bogota" --visible
```

### Error: "API key not found"

Make sure:
1. You have the `.env` file in the root folder
2. The API key is correctly pasted (no spaces)

---

## License

MIT License - Personal and commercial use permitted.
