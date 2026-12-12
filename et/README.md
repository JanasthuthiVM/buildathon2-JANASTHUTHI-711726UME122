# Personal Expense Tracker

Python and Streamlit (which installs Pandas), with SQLite from the standard library.

## Run
    python -m venv venv
    venv\Scripts\activate          # Windows
    source venv/bin/activate       # macOS / Linux
    pip install -r requirements.txt
    streamlit run app.py

Open http://localhost:8501. Data is saved in `expenses.db` beside the app; copy that file to back it up.

## Files
- `app.py`: pages, filters, charts and forms
- `database.py`: SQLite storage
- `.streamlit/config.toml`: theme
