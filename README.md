# AI Summary Generator

A Flask web app that uses Google Flan-T5 to generate bullet-point summaries from pasted text or uploaded PDFs, with PDF export support.

---

## Setup

### 1. Create Virtual Environment (Python 3.10)
```
py -3.10 -m venv venv
```

### 2. Activate
```
venv\Scripts\activate       # Windows
source venv/bin/activate    # macOS / Linux
```

### 3. Upgrade pip
```
python -m pip install --upgrade pip
```

### 4. Install dependencies
```
pip install flask
pip install numpy==1.26.4
pip install pillow==10.3.0
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install transformers==4.41.2
pip install sentencepiece
pip install pymupdf
pip install fpdf
```

### 5. Run
```
python app.py
```

### 6. Open in browser
```
http://127.0.0.1:5000
```

---

## Project Structure

```
ai_summary_generator/
├── app.py              # Flask backend
├── database.py         # DB helper (optional)
├── requirements.txt
├── README.md
├── uploads/            # Temp PDF uploads (auto-created)
├── templates/
│   └── index.html      # Main UI
└── static/
    ├── style.css        # Dark theme styles
    └── script.js        # Frontend logic
```

---

## Features
- Paste text or upload PDF for summarization
- Animated loading steps during AI processing
- Numbered bullet-point output
- Download summary as styled PDF
- Drag & drop PDF support
- Character counter on text input

---

## Security Note
Never commit real database passwords. The `database.py` file now reads from environment variables:
```
DB_HOST, DB_USER, DB_PASSWORD, DB_NAME
```
