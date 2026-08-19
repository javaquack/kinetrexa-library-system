# Kinetrexa | Premium Library Management System

A production-ready, full-stack Python application implementing a modern, beautiful Library Management System (LMS) with proper Clean Layered Architecture, robust domain validations, database integration, security, and a premium single-page web dashboard.

---

## 🌟 Key Features

### 🛡️ Secure Authentication & Authorization
- **Self-Bootstrapping Access**: The very first user to register is automatically granted the `Librarian` role, while subsequent accounts default to `Member`.
- **Encryption**: Safe password storage using industry-standard `bcrypt` hashing (with auto-fallback to robust `hashlib` PBKDF2).
- **JWT Authorization**: Custom JSON Web Token validation for maintaining secure user sessions and route permissions.

### 📐 Clean Architecture & OOP
- Separation of concerns: Domain models have no knowledge of database structures or API route details.
- **Repository Pattern**: Abstracted database access that encapsulates all SQLite queries. Changing the database engine requires zero modifications to business logic.
- **Service Layer**: Models business actions (borrowing, returning, fine assessment) and enforces business policies.

### 💼 Library Policies & Business Rules
- **Borrow Limit**: Members are restricted to a maximum of **5 active borrows** at any time.
- **Duplicate Prevention**: Members cannot borrow multiple copies of the identical book concurrently.
- **Fine System**: Overdue items incur a fine of **$1.00 per day**.
- **Suspension Locks**: Members with unpaid fines or active overdue books are automatically **suspended** and blocked from borrowing new books until the issues are resolved.
- **Automatic Fines Calculation**: A scheduled librarian background task automatically calculates and updates fines daily.

### 🎨 Premium Web Single-Page Application (SPA)
- Modern dark mode styled using CSS variables, HSL colors, and smooth gradients.
- Glassmorphic card layouts, stats counters, interactive loaders, and responsive views.
- Real-time search/filters on books, modals for catalog adjustments, and responsive mobile adaptation.
- Beautiful custom Toast notifications reporting transaction status in real-time.

---

## 🏗️ Project Architecture

```
library_system/
├── config/              # Configuration (security settings, policies)
│   └── settings.py
├── core/                # Core domain layers
│   ├── models.py        # SQLAlchemy mapping models (User, Book, Transaction, Fine)
│   ├── schemas.py       # Pydantic input/output schemas
│   └── exceptions.py    # Custom domain exceptions
├── database/            # Connection layer
│   ├── base.py          # SQLAlchemy base model
│   └── connection.py    # Session generation and database initiation
├── repository/          # Data Access layer (Repository pattern)
│   ├── base.py          # Generic abstract base repository
│   ├── book_repo.py     # Book queries & search
│   ├── user_repo.py     # User email lookup
│   └── transaction_repo.py # Transaction & Fine log history queries
├── services/            # Business Logic layer
│   ├── auth_service.py  # Hashing & token lifecycle
│   ├── book_service.py  # Book inventory modifications
│   └── library_service.py # Core loan, returns, and stats rules
├── ui/                  # Presentation layer
│   └── web/             # Web API and SPA frontend
│       ├── api/         # FastAPI endpoint controllers
│       ├── static/      # Vanilla CSS, JS SPA app, and assets
│       └── templates/   # HTML views layout
├── tests/               # Test suites (pytest)
├── requirements.txt     # Dependency list
└── main.py              # Application runner
```

---

## 🛠️ Getting Started

### Prerequisites
- Python 3.10+ (Built and verified on Python 3.13)

### Installation

1. **Clone or navigate** to the project directory:
   ```bash
   cd "Kinetrexa 2"
   ```

2. **Create and activate a virtual environment**:
   - **Windows (PowerShell)**:
     ```powershell
     python -m venv .venv
     .venv\Scripts\Activate.ps1
     ```
   - **macOS/Linux**:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

### Running the Application

1. **Start the local server**:
   ```bash
   python -m uvicorn ui.web.main:app --reload --host 127.0.0.1 --port 8000
   ```
2. **Access the application**:
   - Web GUI: Open your browser and navigate to `http://127.0.0.1:8000`
   - API Docs (Swagger): Open `http://127.0.0.1:8000/docs`

*Note: On initial boot, registering your first account will automatically create the database file `library.db` and assign you the `Librarian` role.*

---

## 🧪 Testing

The project contains unit tests verifying catalog operations, password security, borrowing rules, overdue fine generation, account suspensions, and fine resolution.

To run the automated tests:
```bash
python -m pytest tests/
```
