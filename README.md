![CalcX AI Scientific Calculator](assets/calcx-banner.png)

<div align="center">

# CalcX – AI-Powered Scientific Calculator

**Calculate. Understand. Explore.**

A modern desktop scientific calculator built with Python, CustomTkinter, MySQL and Ollama.

[View Repository](https://github.com/Gollapudi-Pardha-Saradhi/CalcX)

</div>

---

## Overview

CalcX is a desktop scientific calculator that combines advanced mathematical operations with an AI-powered mathematical assistant.

Its calculator engine performs mathematical calculations, while the AI assistant explains results in clear, beginner-friendly language.

**Key capabilities:**

- Scientific calculations with DEG/RAD support.
- AI-powered mathematical explanations.
- Persistent calculation history using MySQL.
- Separate saved AI conversations.
- Customizable application settings and themes.
- Local AI inference using Ollama.

## Application Screenshot

![CalcX Application Screenshot](assets/screenshots/main-window.png)

## Features

### 🧮 Scientific Calculator

- Evaluates complete mathematical expressions.
- Supports DEG and RAD angle modes.
- Calculator memory operations: MC, MR, M+, M-.
- Keyboard input and copy-result functionality.
- Supports percentages, powers, implicit multiplication and scientific notation.
- Configurable decimal precision.

### 📐 Mathematical Functions

Includes commonly used mathematical and scientific functions:

- **Trigonometric:** sin, cos, tan, asin, acos, atan.
- **Hyperbolic:** sinh, cosh, tanh.
- **Logarithmic:** log, ln, exp.
- **Roots and powers:** sqrt, cbrt, square, cube, power.
- **Other operations:** factorial, abs.
- **Constants:** π and e.

### ⚙️ Calculation Engine

- Restricted AST-based expression evaluator without using `eval()`.
- Whitelisted mathematical operators, functions and constants.
- Expression complexity limits.
- Domain and overflow error handling.
- Division-by-zero protection.
- Step-by-step calculation traces.

### 📚 Calculation History

- Persistent calculation history using MySQL.
- Search previous calculations.
- Reuse previous expressions.
- Delete individual history entries.
- Clear calculation history.
- Export history to CSV.

### 🤖 AI Mathematical Assistant

- Beginner-friendly and detailed mathematical explanations.
- Function and formula explanations.
- Alternative solution methods.
- Practice problem explanations.
- Mathematical error explanations.
- Follow-up conversations for additional questions.

### 💬 AI Conversation Management

- Separate saved AI conversations.
- Automatically generated conversation titles.
- Create new conversations using New Chat.
- Reopen previous conversations.
- Delete individual conversations.
- Persistent conversation and message storage using MySQL.

### 🎨 Customizable Settings

- Configurable decimal precision.
- Scientific notation preferences.
- Default DEG/RAD angle mode.
- Persistent dark and light themes.

### 🛡️ Reliability and Error Handling

- Graceful handling of database unavailability.
- Graceful handling of AI service errors.
- Core calculator functionality remains available when MySQL is offline.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.10+ | Core programming language |
| CustomTkinter | Modern desktop graphical user interface |
| SymPy | Mathematical functionality |
| MySQL | Persistent storage for calculation history, AI conversations and settings |
| Ollama | Local AI model runtime |
| Qwen 2.5 (3B) | Local language model for mathematical explanations and AI assistance |
| OpenAI Python SDK | Communication with Ollama through its OpenAI-compatible API |
| python-dotenv | Environment variable and configuration management |
| pytest | Automated testing |
| httpx | HTTP client and AI service testing |

### Development Tools

- **Visual Studio Code** – Development environment
- **Git and GitHub** – Version control and project hosting
- **PowerShell** – Command-line operations

## Architecture

CalcX follows a modular architecture that separates the graphical interface, mathematical processing, AI integration and database operations.

### System Architecture

```mermaid
flowchart TB
    U[User]

    subgraph GUI["Presentation Layer - CustomTkinter"]
        C[Calculator Panel]
        H[History Panel]
        A[AI Assistant Panel]
        S[Settings Panel]
    end

    subgraph CORE["Application Logic"]
        P[Expression Parser]
        E[Calculation Engine]
        M[Calculator Memory]
        AI[AI Explanation Service]
    end

    subgraph DATA["Data Persistence - MySQL"]
        DB[(calcx_calculator)]
        HR[History Repository]
        CR[Conversation Repository]
        SR[Settings Repository]
    end

    subgraph LOCALAI["Local AI Runtime"]
        O[Ollama]
        Q[Qwen 2.5 3B]
    end

    U --> C
    U --> H
    U --> A
    U --> S

    C --> P
    P --> E
    E <--> M
    E --> C
    E --> AI

    A --> AI
    AI --> O
    O --> Q
    Q --> O
    O --> AI
    AI --> A

    C --> HR
    H <--> HR
    A <--> CR
    S <--> SR

    HR --> DB
    CR --> DB
    SR --> DB
```

### Design Principles

- **Separation of concerns:** The interface, calculator engine, AI services and database operations are organized into separate modules.
- **Reliable calculations:** The mathematical engine is responsible for calculating results. The AI assistant provides explanations rather than replacing the calculation engine.
- **Persistent storage:** MySQL stores calculation history, AI conversations, messages and application settings.
- **Local AI processing:** Ollama runs the language model locally through an OpenAI-compatible API.
- **Error handling:** Database and AI service failures are handled gracefully so core calculator functionality remains available when MySQL is offline.

## Project Structure

```text
CalcX/
│
├── main.py
├── config.py
├── create_icon.py
├── requirements.txt
├── pytest.ini
├── .env.example
├── .gitignore
├── README.md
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
│   ├── conversations.py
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
    ├── calcx-banner.png
    └── screenshots/
        └── main-window.png
```

## Installation

Follow these steps to install and run CalcX on your computer.

### Requirements

- Python 3.10 or newer
- MySQL Server 8.0.16 or newer
- Ollama
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Gollapudi-Pardha-Saradhi/CalcX.git

cd CalcX
```

### 2. Create a Virtual Environment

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

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure MySQL

Install and start MySQL Server 8.0.16 or newer.

The application automatically creates the configured database and required tables during initialization.

The default databases are:

- `calcx_calculator` – Stores application data.
- `calcx_calculator_test` – Used for automated database tests.

Make sure the MySQL user configured in `.env` has permission to create databases and tables.

**Note:** You do not need to manually create the databases or execute `schema.sql`. The application initializes the database schema automatically.

### 5. Configure Environment Variables

Create your local environment file.

On Windows PowerShell:

```powershell
copy .env.example .env
```

On macOS/Linux:

```bash
cp .env.example .env
```

Open `.env` and configure your MySQL credentials and application settings:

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

**Important:** `OPENAI_API_KEY=ollama` is a compatibility value used when connecting to the local Ollama service. It is not a real OpenAI API key.

Never commit your `.env` file or expose your database credentials.

### 6. Set Up Ollama

Download and install Ollama:

https://ollama.com/

Download the language model used by CalcX:

```bash
ollama pull qwen2.5:3b
```

Make sure Ollama is running locally.

CalcX communicates with Ollama through its OpenAI-compatible API endpoint:

```text
http://localhost:11434/v1
```

### 7. Run CalcX

With your virtual environment activated, run:

```bash
python main.py
```

---

## Testing

CalcX includes an automated test suite using pytest.

Run all tests:

```bash
python -m pytest -v
```

The test suite covers:

- Mathematical expression parsing and evaluation.
- Scientific calculator operations.
- Mathematical error handling.
- AI integration and service error handling.
- Application configuration and setup.
- Database-related functionality.

### Database Test Safety

Database tests use a separate database configured through `TEST_DB_NAME`, which defaults to `calcx_calculator_test`.

Tests are designed to refuse execution if the configured test database matches the production database or does not end in `_test`.

The test database and its tables are initialized automatically when database tests run.

Tests requiring MySQL are skipped automatically when the test database is unavailable.

## Security Notes

- No unrestricted `eval()` is used to evaluate mathematical expressions.
- Expressions are parsed and checked against an allowed set of operators, functions and constants.
- SQL queries use parameterized statements.
- Database credentials are stored in `.env`, which is excluded from Git.
- Expression length, depth, node count, exponent and factorial limits help prevent excessive computation.
- Calculation explanations use the selected calculation context; the calculator engine remains responsible for the actual result.

## Resume Description

**CalcX - AI-Powered Scientific Calculator** | Python, CustomTkinter, MySQL, Ollama, pytest

Designed and developed a modular desktop scientific calculator featuring a secure AST-based expression engine, scientific functions, DEG/RAD support and step-by-step calculation traces. Implemented persistent MySQL calculation history, saved AI conversations, configurable application settings and an AI-powered mathematical assistant using a locally hosted Ollama model. Built a responsive dark/light interface with background-threaded AI requests and CSV history export. Developed an automated test suite covering calculator operations, parsing, AI integration and application configuration.

## Troubleshooting

| Problem | Possible Solution |
|---|---|
| Cannot connect to MySQL | Start the MySQL service and check `DB_HOST`, `DB_USER`, `DB_PASSWORD` and `DB_PORT` in `.env`. |
| Access denied for MySQL user | Verify the username, password and database creation privileges. |
| AI assistant cannot reach the server | Make sure Ollama is installed and running. |
| Model not found | Run `ollama pull qwen2.5:3b`. |
| AI authentication/configuration error | Check the Ollama settings in `.env`. |
| `No module named '_tkinter'` on Linux | Install the Python Tk package, for example `sudo apt install python3-tk`. |
| Database tests are skipped | Check that MySQL is running and `TEST_DB_NAME` is configured correctly. |

## License

No license has been provided with this repository.

The source code is publicly viewable on GitHub, but no permission is automatically granted to reuse, modify or distribute it. Contact the repository owner for permission.
