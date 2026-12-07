![CalcX AI Scientific Calculator](assets/calcx-banner.png)

# CalcX
AI-powered scientific calculator built with Python, CustomTkinter, MySQL and Ollama.

# CalcX - AI-Powered Scientific Calculator

A desktop scientific calculator built with **Python, CustomTkinter, MySQL and Ollama**.

CalcX combines a secure mathematical engine with an AI assistant that explains calculations in beginner-friendly language. The calculator engine performs the actual mathematical operations; the AI assistant explains the results and helps users understand the steps.

Calculation history, AI conversations, and application settings are stored persistently in MySQL.

![CalcX Screenshot](assets/screenshots/main-window.png)

<!-- Save a screenshot of the running application as assets/screenshots/main-window.png -->

## Features

| Area | What you get |
|---|---|
| Calculator | Full mathematical expressions, DEG/RAD modes, memory (MC/MR/M+/M-), keyboard input, copy result, percentages, powers, implicit multiplication, scientific notation and configurable precision |
| Functions | sin, cos, tan, asin, acos, atan, sinh, cosh, tanh, log, ln, sqrt, cbrt, square, cube, power, factorial, abs, exp, pi and e |
| Calculation engine | Restricted AST evaluator (no `eval()`), whitelisted operators/functions/constants, complexity limits, domain and overflow handling, division-by-zero handling and step-by-step calculation traces |
| Calculation history | Persistent MySQL history, search, reuse, delete individual entries, clear history and CSV export |
| AI assistant | Beginner-friendly and detailed explanations, function and formula explanations, alternative methods, practice explanations, error explanations and follow-up conversations |
| AI conversations | Separate saved conversations, conversation titles, New Chat, reopening previous chats and deleting individual conversations |
| Settings | Configurable decimal precision, scientific notation, default angle mode and persistent dark/light theme |
| Reliability | Graceful handling of database or AI service unavailability; calculator functionality remains available when MySQL is offline |

## Architecture

```mermaid
flowchart LR
    subgraph GUI["interface/ - CustomTkinter"]
        H[HistoryPanel]
        C[CalculatorPanel]
        A[AIPanel]
    end

    C -->|Expression| P["calculator/parser.py"]
    P --> E["calculator/engine.py"]
    E --> S["calculator/scientific.py"]
    E -->|Result and trace| C

    C -->|Save calculation| DB[("MySQL - calcx_calculator")]
    H <-->|Search, delete, export| DB

    A -->|AI request| AI["ai/explanation.py"]
    E -.->|Calculation context| AI
    AI -->|Explanation| A
    A <-->|Save and load conversations| DB
```

**Design principles:**

- The calculator engine is the source of truth for mathematical results.
- The AI assistant explains calculations; it does not replace the calculation engine.
- The GUI, calculator engine, AI integration and database logic are separated into independent modules.
- Calculation history and AI conversations are stored in MySQL.

## Project structure

```text
AI-Scientific-Calculator/
│
├── main.py
├── config.py
├── create_icon.py
├── requirements.txt
├── pytest.ini
├── .env.example
├── .gitignore
│
├── ai/
│   ├── prompts.py
│   └── explanation.py
│
├── calculator/
│   ├── errors.py
│   ├── parser.py
│   ├── engine.py
│   ├── scientific.py
│   └── memory.py
│
├── database/
│   ├── schema.sql
│   ├── connection.py
│   ├── history.py
│   └── settings.py
│
├── interface/
│   ├── window.py
│   ├── calculator_ui.py
│   ├── history_ui.py
│   ├── ai_ui.py
│   ├── settings_ui.py
│   └── theme.py
│
├── tests/
│   ├── conftest.py
│   ├── test_engine.py
│   ├── test_parser.py
│   ├── test_ai.py
│   └── test_setup.py
│
└── assets/
```

## Installation

### Requirements

- Python 3.10 or newer
- MySQL Server 8.0 or newer
- Ollama
- Git

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/AI-Scientific-Calculator.git

cd AI-Scientific-Calculator
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

On Windows Command Prompt:

```cmd
venv\Scripts\activate
```

On macOS/Linux:

```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up MySQL

Start your MySQL Server and create the application databases:

```sql
CREATE DATABASE calcx_calculator;
CREATE DATABASE calcx_calculator_test;
```

The application uses `calcx_calculator` for normal operation. Automated database tests use the separate `calcx_calculator_test` database.

Configure a MySQL user with the required privileges for both databases.

### 5. Configure environment variables

Create your local environment file:

```powershell
copy .env.example .env
```

On macOS/Linux:

```bash
cp .env.example .env
```

Open `.env` and configure your MySQL username and password:

```ini
DB_HOST=localhost
DB_PORT=3306
DB_USER=your_mysql_username
DB_PASSWORD=your_mysql_password
DB_NAME=calcx_calculator

TEST_DB_NAME=calcx_calculator_test

OPENAI_API_KEY=ollama
OPENAI_MODEL=qwen2.5:3b
OLLAMA_BASE_URL=http://localhost:11434/v1

ANGLE_MODE=DEG
DECIMAL_PRECISION=10
THEME=dark
```

**Important:** `OPENAI_API_KEY=ollama` is a compatibility value for the local Ollama service. It is not a real OpenAI API key. Do not replace it with an actual API key when using the local Ollama configuration.

Never commit your `.env` file or expose your database credentials.

### 6. Set up Ollama

Download and install Ollama from:

https://ollama.com/

Pull the model used by CalcX:

```bash
ollama pull qwen2.5:3b
```

Make sure Ollama is running locally. CalcX uses its OpenAI-compatible API endpoint:

```text
http://localhost:11434/v1
```

### 7. Run CalcX

```bash
python main.py
```

## Testing

Run the automated test suite:

```bash
python -m pytest -v
```

The tests cover:

- Mathematical expression parsing and evaluation.
- Scientific calculator operations and error handling.
- AI integration and AI service error handling.
- Application configuration and setup.
- Database-related functionality.

**Database safety:** Database tests use the separate `TEST_DB_NAME` database, which defaults to `calcx_calculator_test`. Tests refuse to run if the configured test database matches the production database or does not end in `_test`.

Tests that require MySQL are skipped automatically when the test database is unavailable.

## Security notes

- No unrestricted `eval()` is used to evaluate mathematical expressions.
- Expressions are parsed and checked against an allowed set of operators, functions and constants.
- SQL queries use parameterized statements.
- Database credentials are stored in `.env`, which is excluded from Git.
- Expression length, depth, node count, exponent and factorial limits help prevent excessive computation.
- Calculation explanations use the selected calculation context; the calculator engine remains responsible for the actual result.

## Resume description

**CalcX - AI-Powered Scientific Calculator** | Python, CustomTkinter, MySQL, Ollama, pytest

Designed and developed a modular desktop scientific calculator featuring a secure AST-based expression engine, scientific functions, DEG/RAD support and step-by-step calculation traces. Implemented persistent MySQL calculation history, saved AI conversations, configurable application settings and an AI-powered mathematical assistant using a locally hosted Ollama model. Built a responsive dark/light interface with background-threaded AI requests and CSV history export. Developed an automated test suite covering calculator operations, parsing, AI integration and application configuration.

## Troubleshooting

| Problem | Possible solution |
|---|---|
| Cannot connect to MySQL | Start the MySQL service and check `DB_HOST`, `DB_USER`, `DB_PASSWORD` and `DB_PORT` in `.env` |
| Access denied for MySQL user | Verify the username, password and database privileges |
| AI assistant cannot reach the server | Make sure Ollama is installed and running |
| Model not found | Run `ollama pull qwen2.5:3b` |
| AI authentication/configuration error | Check the Ollama settings in `.env` |
| `No module named '_tkinter'` on Linux | Install the Python Tk package, for example `sudo apt install python3-tk` |
| Database tests are skipped | Check that MySQL is running and `TEST_DB_NAME` is configured correctly |

## License

Add your chosen license here and include the corresponding license file in the repository.