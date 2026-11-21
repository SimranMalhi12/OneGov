# OneGov Platform

OneGov is a Django-based citizen‑government interaction platform that provides a unified portal for citizens to register, manage their profiles, upload documents, and apply for various government services such as scholarships, income certificates, and more. The project demonstrates end‑to‑end workflows including:

- Citizen registration and profile completion
- Secure login with optional demo‑login helpers (removed per request)
- Document upload with reusable vault functionality
- Integrated application submission leveraging auto‑populated fields from the citizen profile and previously uploaded documents
- Administrator dashboard for reviewing, approving, or rejecting applications
- Comprehensive automated end‑to‑end test suite (`test_complete_journey.py`)

## Features

- **Modular apps** – `accounts`, `departments`, `documents`, `applications`, etc.
- **Django authentication** with custom citizen profile model.
- **Reusable document vault** to avoid re‑uploading the same documents across multiple services.
- **Inter‑operability service layer** that handles field reuse and audit logging.
- **Bootstrap‑based UI** with a clean, responsive design.
- **Automated tests** covering registration, login, profile completion, document upload, service applications, tracking, and admin actions.

## Getting Started

### Prerequisites

- Python 3.11+ (tested with 3.12)
- Git
- Recommended: a virtual environment (`venv` or `conda`)

### Installation

```bash
# Clone the repository (once it is pushed to GitHub)
# git clone <repo-url>
# cd DjangoCAProject

# Create a virtual environment
python -m venv venv
source venv/Scripts/activate  # Windows

# Install dependencies
pip install -r requirements.txt
```

### Configuration

1. **Database** – The project ships with a SQLite database (`db.sqlite3`). For production, configure `DATABASES` in `onegov/settings.py`.
2. **Secret key** – Replace the placeholder secret key in `settings.py` with a secure value.
3. **Static files** – Run `python manage.py collectstatic` after configuring `STATIC_ROOT`.

### Running the Development Server

```bash
python manage.py migrate
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser.

### Running Tests

```bash
python test_complete_journey.py
```

The script executes a full end‑to‑end flow using Django's test client.

## Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository.
2. Create a feature branch (`git checkout -b feature/awesome-feature`).
3. Commit your changes with clear messages.
4. Open a Pull Request targeting the `main` branch.

Make sure all tests pass and that you adhere to PEP8 style.

## License

This project is licensed under the MIT License – see the `LICENSE` file for details.

---

*Generated automatically by Antigravity.*
