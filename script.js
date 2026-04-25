let currentSummary = "";
let stepTimer = null;

/* ─── Tab Switching ─── */
function switchTab(tab) {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
    document.querySelector(`[data-tab="${tab}"]`).classList.add('active');
    document.getElementById(`tab-${tab}`).classList.add('active');
}

/* ─── File Handling ─── */
function handleFileSelect(input) {
    const file = input.files[0];
    if (!file) return;
    document.getElementById('fileName').textContent = file.name;
    document.getElementById('fileInfo').style.display = 'flex';
}

function removeFile() {
    document.getElementById('file').value = '';
    document.getElementById('fileInfo').style.display = 'none';
    document.getElementById('fileName').textContent = 'No file selected';
}

// Drag & drop support
const dropZone = document.getElementById('dropZone');
if (dropZone) {
    dropZone.addEventListener('dragover', e => {
        e.preventDefault();
        dropZone.classList.add('drag-over');
    });
    dropZone.addEventListener('dragleave', () => dropZone.classList.remove('drag-over'));
    dropZone.addEventListener('drop', e => {
        e.preventDefault();
        dropZone.classList.remove('drag-over');
        const dt = e.dataTransfer;
        if (dt.files.length > 0) {
            document.getElementById('file').files = dt.files;
            handleFileSelect(document.getElementById('file'));
        }
    });
}

/* ─── Character Counter ─── */
document.getElementById('text').addEventListener('input', function () {
    const n = this.value.length;
    document.getElementById('charCount').textContent = n.toLocaleString() + ' character' + (n === 1 ? '' : 's');
});

/* ─── Animate Loading Steps ─── */
function startStepAnimation() {
    let step = 1;
    const steps = ['step1', 'step2', 'step3'];
    const delays = [0, 4000, 9000];

    steps.forEach(id => {
        document.getElementById(id).className = 'step';
    });
    document.getElementById('step1').classList.add('active');

    stepTimer = setTimeout(() => {
        document.getElementById('step1').classList.add('done');
        document.getElementById('step1').classList.remove('active');
        document.getElementById('step2').classList.add('active');
        document.getElementById('loadingTitle').textContent = 'AI is thinking…';

        stepTimer = setTimeout(() => {
            document.getElementById('step2').classList.add('done');
            document.getElementById('step2').classList.remove('active');
            document.getElementById('step3').classList.add('active');
            document.getElementById('loadingTitle').textContent = 'Formatting results…';
        }, 5000);
    }, 4000);
}

function stopStepAnimation() {
    clearTimeout(stepTimer);
    ['step1', 'step2', 'step3'].forEach(id => {
        document.getElementById(id).classList.add('done');
        document.getElementById(id).classList.remove('active');
    });
}

/* ─── Show / Hide UI Sections ─── */
function showLoading() {
    document.getElementById('loading').classList.add('visible');
    document.getElementById('outputBox').classList.remove('visible');
    document.getElementById('errorBox').classList.remove('visible');
}

function hideLoading() {
    document.getElementById('loading').classList.remove('visible');
}

function showError(msg) {
    document.getElementById('errorMsg').textContent = msg;
    document.getElementById('errorBox').classList.add('visible');
}

/* ─── Generate Summary ─── */
async function generateSummary() {
    const text = document.getElementById('text').value.trim();
    const file = document.getElementById('file').files[0];

    if (!text && !file) {
        showError('Please paste some text or upload a PDF before generating.');
        return;
    }

    const formData = new FormData();
    formData.append('text', text);
    if (file) formData.append('file', file);

    showLoading();
    startStepAnimation();
    document.getElementById('downloadBtn').disabled = true;
    document.getElementById('output').innerHTML = '';

    try {
        const response = await fetch('/summarize', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();
        stopStepAnimation();
        hideLoading();

        if (data.error) {
            showError(data.error);
            return;
        }

        currentSummary = data.summary;
        renderOutput(currentSummary);
        document.getElementById('downloadBtn').disabled = false;

    } catch (err) {
        stopStepAnimation();
        hideLoading();
        showError('Network error. Make sure the Flask server is running.');
    }
}

/* ─── Render Output ─── */
function renderOutput(summary) {
    const output = document.getElementById('output');
    const outputBox = document.getElementById('outputBox');
    const lines = summary.split('\n').map(l => l.trim()).filter(l => l.length > 0);

    output.innerHTML = '';
    lines.forEach((line, i) => {
        const div = document.createElement('div');
        div.className = 'point-item';
        div.style.animationDelay = `${i * 60}ms`;
        div.innerHTML = `
            <div class="point-num">${i + 1}</div>
            <div class="point-text">${escapeHtml(line)}</div>
        `;
        output.appendChild(div);
    });

    document.getElementById('outputMeta').textContent = `${lines.length} points`;
    outputBox.classList.add('visible');
}

function escapeHtml(text) {
    return text
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
}

/* ─── Download PDF ─── */
async function downloadPDF() {
    if (!currentSummary) {
        showError('Generate a summary first!');
        return;
    }

    const btn = document.getElementById('downloadBtn');
    btn.disabled = true;
    const origHTML = btn.innerHTML;
    btn.innerHTML = `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg> Preparing…`;

    try {
        const formData = new FormData();
        formData.append('summary', currentSummary);

        const response = await fetch('/download', { method: 'POST', body: formData });

        if (!response.ok) {
            showError('Download failed. Please try again.');
            return;
        }

        const blob = await response.blob();
        const url = window.URL.createObjectURL(new Blob([blob], { type: 'application/pdf' }));
        const a = document.createElement('a');
        a.href = url;
        a.download = 'AI_Summary.pdf';
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);

    } catch (err) {
        showError('Download error. Please try again.');
    } finally {
        btn.disabled = false;
        btn.innerHTML = origHTML;
    }
}
