from flask import Flask, render_template, request, jsonify, send_file
from transformers import pipeline
import fitz  # PyMuPDF
from fpdf import FPDF
import os
import re

app = Flask(__name__)

print("Loading AI model (flan-t5-base)... please wait.")
summarizer = pipeline("text2text-generation", model="google/flan-t5-base")
print("Model loaded successfully!")

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ─── PDF TEXT EXTRACTION ──────────────────────────────────────────────────────
def extract_text_from_pdf(file_path):
    text = ""
    pdf = fitz.open(file_path)
    for page in pdf:
        text += page.get_text()
    pdf.close()
    return text.strip()


# ─── TEXT CLEANING ────────────────────────────────────────────────────────────
def clean_text(text):
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'[^\x00-\x7F]+', ' ', text)
    return text.strip()


# ─── SAFE TOKENIZE LIMIT: max ~350 words per chunk to stay under 512 tokens ──
def chunk_text(text, chunk_words=300, max_chunks=5):
    words = text.split()
    chunks = []
    for i in range(0, len(words), chunk_words):
        chunk = " ".join(words[i:i + chunk_words])
        if chunk.strip():
            chunks.append(chunk)
        if len(chunks) >= max_chunks:
            break
    return chunks


# ─── SINGLE FOCUSED PROMPT PER CHUNK ─────────────────────────────────────────
def summarize_chunk(chunk, index):
    questions = [
        "What is the main topic of this text? Answer in one sentence.",
        "What equipment or tools are mentioned? Answer in one sentence.",
        "What process or steps are described? Answer in one sentence.",
        "What is the purpose or goal described? Answer in one sentence.",
        "What technical details or specifications are given? Answer in one sentence.",
    ]
    question = questions[index % len(questions)]
    # Keep prompt short to avoid token overflow
    prompt = f"{question}\n\nText: {chunk[:800]}"  # hard cap at 800 chars

    try:
        result = summarizer(
            prompt,
            max_new_tokens=80,   # use max_new_tokens instead of max_length
            do_sample=False,
            truncation=True,     # auto-truncate if still too long
        )
        answer = result[0]['generated_text'].strip()
        if len(answer.split()) < 4:
            return None
        return answer
    except Exception as e:
        print(f"Chunk error: {e}")
        return None


# ─── EXTRACT FACTUAL LINES FROM TEXT ─────────────────────────────────────────
def extract_key_facts(text):
    facts = []
    lines = text.split('\n')
    for line in lines:
        line = line.strip()
        if len(line) < 25:
            continue
        if re.search(r'\d', line) or ':' in line or re.search(r'\b[A-Z]{2,}\b', line):
            facts.append(line)
    return facts[:4]


# ─── DEDUPLICATION ───────────────────────────────────────────────────────────
def deduplicate(bullets):
    seen = []
    for b in bullets:
        b_words = set(b.lower().split())
        is_dup = any(
            len(b_words & set(s.lower().split())) / max(len(b_words), 1) > 0.6
            for s in seen
        )
        if not is_dup:
            seen.append(b)
    return seen


# ─── MASTER SUMMARY FUNCTION ──────────────────────────────────────────────────
def generate_summary(text):
    text = clean_text(text)
    bullets = []

    # Pass 1: One overall summary prompt (safe short input)
    short_text = " ".join(text.split()[:250])  # ~250 words max
    overall_prompt = f"Summarize this text in 2 sentences:\n\n{short_text}"
    try:
        result = summarizer(overall_prompt, max_new_tokens=100, do_sample=False, truncation=True)
        overall = result[0]['generated_text'].strip()
        for sent in re.split(r'(?<=[.!?])\s+', overall):
            if len(sent.split()) >= 5:
                bullets.append(sent.strip())
    except Exception as e:
        print(f"Overall summary error: {e}")

    # Pass 2: Chunk Q&A (max 4 chunks, 300 words each = safe under 512 tokens)
    chunks = chunk_text(text, chunk_words=300, max_chunks=4)
    for i, chunk in enumerate(chunks):
        point = summarize_chunk(chunk, i)
        if point and point not in bullets:
            bullets.append(point)

    # Pass 3: Extract raw factual lines (no model call, instant)
    facts = extract_key_facts(text)
    for fact in facts:
        if fact not in bullets:
            bullets.append(fact)

    # Deduplicate
    bullets = deduplicate(bullets)

    # Pad with raw sentences if under 10
    if len(bullets) < 10:
        raw_sents = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if len(s.strip()) > 40]
        for sent in raw_sents:
            if len(bullets) >= 10:
                break
            if not any(sent[:25] in b for b in bullets):
                bullets.append(sent)

    return "\n".join(bullets[:12])


# ─── PDF EXPORT ───────────────────────────────────────────────────────────────
def create_pdf(summary_text):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header
    pdf.set_fill_color(20, 20, 50)
    pdf.rect(0, 0, 210, 42, 'F')
    pdf.set_font("Arial", style="B", size=20)
    pdf.set_text_color(255, 255, 255)
    pdf.set_y(10)
    pdf.cell(0, 14, "AI GENERATED SUMMARY", ln=True, align="C")
    pdf.set_font("Arial", size=10)
    pdf.set_text_color(160, 160, 220)
    pdf.cell(0, 8, "Powered by AI Summary Generator", ln=True, align="C")

    # Divider
    pdf.set_y(50)
    pdf.set_draw_color(100, 80, 200)
    pdf.set_line_width(0.6)
    pdf.line(15, 50, 195, 50)
    pdf.ln(6)

    # Bullet points
    summary_text = summary_text.encode('latin-1', 'replace').decode('latin-1')
    lines = [l.strip() for l in summary_text.split("\n") if l.strip()]

    for i, line in enumerate(lines):
        pdf.set_font("Arial", style="B", size=11)
        pdf.set_text_color(90, 60, 170)
        pdf.cell(8, 10, f"{i+1}.", ln=False)
        pdf.set_font("Arial", size=11)
        pdf.set_text_color(25, 25, 35)
        pdf.multi_cell(0, 10, line)
        pdf.ln(1)

    # Footer
    pdf.set_y(-18)
    pdf.set_font("Arial", style="I", size=9)
    pdf.set_text_color(160, 160, 160)
    pdf.cell(0, 10, "Generated by AI Summary Generator  |  For educational use only", align="C")

    out_path = "summary.pdf"
    pdf.output(out_path)
    return out_path


# ─── ROUTES ───────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/summarize", methods=["POST"])
def summarize():
    text = request.form.get("text", "").strip()

    if "file" in request.files:
        file = request.files["file"]
        if file and file.filename != "":
            file_path = os.path.join(UPLOAD_FOLDER, file.filename)
            file.save(file_path)
            extracted = extract_text_from_pdf(file_path)
            if extracted:
                text = extracted

    if not text:
        return jsonify({"error": "No input provided. Please paste text or upload a PDF."})

    try:
        summary = generate_summary(text)
        return jsonify({"summary": summary})
    except Exception as e:
        return jsonify({"error": f"Summary generation failed: {str(e)}"})


@app.route("/download", methods=["POST"])
def download():
    summary_text = request.form.get("summary", "")
    if not summary_text:
        return jsonify({"error": "No summary to download"}), 400
    try:
        pdf_path = create_pdf(summary_text)
        return send_file(pdf_path, as_attachment=True, download_name="AI_Summary.pdf")
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True)