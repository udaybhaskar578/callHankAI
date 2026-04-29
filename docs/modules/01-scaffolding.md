# Module 1: Project Scaffolding

## Overview
This module documents the initial project setup for the callHankAI FastAPI backend application, including directory structure, dependencies, environment configuration, and test infrastructure.

## What Was Set Up

### Directory Structure
Created the following directory hierarchy:
```
callHankAI/
├── app/                  # Main application package
├── sql/                  # SQL scripts and migrations
├── scripts/             # Utility scripts
├── tests/               # Test suite
└── docs/                # Documentation
    └── modules/         # Module-specific documentation
```

### Files Created

1. **requirements.txt** - Python package dependencies
   - `fastapi` - Web framework for building APIs
   - `uvicorn[standard]` - ASGI server with performance enhancements
   - `psycopg2-binary` - PostgreSQL database adapter
   - `tokenrouter` - Token-based request routing (custom dependency)
   - `python-dotenv` - Environment variable management
   - `pytest` - Testing framework
   - `httpx` - Async HTTP client for testing

2. **.env.example** - Template for environment configuration
   - `RETELL_API_KEY` - API key for Retell voice service
   - `RETELL_AGENT_ID_CUSTOMER` - Customer agent identifier
   - `RETELL_AGENT_ID_HANDYMAN` - Handyman agent identifier
   - `TOKENROUTER_API_KEY` - API key for tokenrouter service
   - `DATABASE_URL` - PostgreSQL connection string
   - `BASE_URL` - Base URL for ngrok tunnel (for webhook callbacks)

3. **app/__init__.py** - Python package marker for the app module

4. **tests/__init__.py** - Python package marker for the tests module

5. **tests/conftest.py** - Pytest configuration and shared fixtures
   - Sets default `TOKENROUTER_API_KEY` to `"tr_test"` for testing
   - Sets default `DATABASE_URL` to local PostgreSQL connection
   - Allows test suite to run without requiring actual API credentials

## How to Verify It's Working

### 1. Check Directory Structure
```bash
ls -la app/
ls -la tests/
ls -la sql/
ls -la scripts/
```

### 2. Verify Files Created
```bash
cat requirements.txt
cat .env.example
cat tests/conftest.py
```

### 3. Verify Virtual Environment and Dependencies
```bash
source venv/bin/activate
pip list
# Should show all packages from requirements.txt
```

### 4. Verify Pytest Works
```bash
source venv/bin/activate
pytest --version
pytest tests/  # Should find no tests yet (expected)
```

### 5. Verify Git Initialization
```bash
git log --oneline
# Should show: ac2cea3 chore: project scaffolding
```

### 6. Install Requirements (First Run)
```bash
source venv/bin/activate
pip install -r requirements.txt
# Successfully installs all 30+ dependencies
```

## Next Steps

After scaffolding, the project is ready for:
1. **Database Schema (Module 2)** - Create PostgreSQL schema for candidates and call logs
2. **Pydantic Models (Module 3)** - Define request/response data models
3. **TokenRouter Integration (Module 4)** - Implement token-based API client
4. **Database Module (Module 5)** - Build database access layer
5. **API Endpoints (Modules 6+)** - Implement /dispatch and /next-candidate endpoints

## Activation

To work in this project:
```bash
source venv/bin/activate  # Activate virtual environment
export $(cat .env | xargs)  # Load environment variables (after .env creation)
```

## Notes

- The `venv/` directory is excluded from git (should be added to `.gitignore`)
- All dependencies are pinned to available versions as of the setup date
- The test configuration allows local development without external API keys
- The `.env.example` file serves as documentation; copy it to `.env` for actual development
