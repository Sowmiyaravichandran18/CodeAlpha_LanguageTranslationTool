from flask import Flask, request, jsonify, render_template_string
from deep_translator import GoogleTranslator
import requests

app = Flask(__name__)
LANGUAGES = GoogleTranslator().get_supported_languages(as_dict=True)

PAGE = """
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Language Translation Tool</title>
<style>
  * { box-sizing: border-box; }
  body { margin: 0; padding: 24px; font-family: 'Segoe UI', sans-serif; background: #e8eef7; color: #17233a; }
  main { max-width: 900px; margin: auto; }
  .panes { display: flex; flex-wrap: wrap; gap: 16px; }
  .pane { flex: 1 1 300px; background: #fff; border: 2px solid #1f4e8c; border-radius: 10px; padding: 14px; }
  select, textarea { width: 100%; font: inherit; padding: 10px; border: 1px solid #b6c3d9; border-radius: 6px; }
  textarea { height: 200px; margin-top: 10px; resize: vertical; }
  button { font: inherit; margin: 12px 8px 0 0; padding: 10px 20px; border: 0; border-radius: 6px; background: #1f4e8c; color: #fff; cursor: pointer; }
  #status { min-height: 24px; }
</style>
</head>
<body>
<main>
  <h1>Language Translation Tool</h1>
  <div class="panes">
    <div class="pane">
      <select id="source" aria-label="Source language">
        <option value="auto">Detect language</option>
        {% for name, code in languages.items() %}<option value="{{ code }}">{{ name.title() }}</option>{% endfor %}
      </select>
      <textarea id="text" maxlength="500" placeholder="Enter text"></textarea>
    </div>
    <div class="pane">
      <select id="target" aria-label="Target language">
        {% for name, code in languages.items() %}<option value="{{ code }}" {% if code == 'ta' %}selected{% endif %}>{{ name.title() }}</option>{% endfor %}
      </select>
      <textarea id="result" readonly placeholder="Translation"></textarea>
    </div>
  </div>
  <button onclick="translateText()">Translate</button>
  <button onclick="copyText()">Copy</button>
  <button onclick="speakText()">Listen</button>
  <p id="status" role="status"></p>
</main>
<script>
const el = id => document.getElementById(id);

async function translateText() {
  if (!el('text').value.trim()) { el('status').textContent = 'Type some text first.'; return; }
  el('status').textContent = 'Translating...';
  el('result').value = '';
  try {
    const response = await fetch('/translate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: el('text').value, source: el('source').value, target: el('target').value })
    });
    const data = await response.json();
    if (data.error) { el('status').textContent = data.error; return; }
    el('result').value = data.translation;
    el('status').textContent = 'Done.';
  } catch (e) {
    el('status').textContent = 'Cannot reach the app. Check that app.py is still running.';
  }
}

function copyText() {
  if (!el('result').value) return;
  navigator.clipboard.writeText(el('result').value);
  el('status').textContent = 'Copied.';
}

function speakText() {
  if (!el('result').value) return;
  speechSynthesis.cancel();
  const speech = new SpeechSynthesisUtterance(el('result').value);
  speech.lang = el('target').value;
  speechSynthesis.speak(speech);
}
</script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(PAGE, languages=LANGUAGES)

@app.route("/translate", methods=["POST"])
def translate():
    data = request.get_json()
    source = "Autodetect" if data["source"] == "auto" else data["source"]
    try:
        reply = requests.get(
            "https://api.mymemory.translated.net/get",
            params={"q": data["text"], "langpair": f"{source}|{data['target']}"},
            timeout=10,
        ).json()
        if str(reply["responseStatus"]) != "200":
            raise Exception(reply["responseDetails"])
        choices = [reply["responseData"]["translatedText"]]
        choices += [match.get("translation") for match in reply.get("matches", [])]
        translation = next((c for c in choices if c and c.strip()), None)
        if not translation:
            raise Exception("MyMemory returned an empty translation")
        return jsonify(translation=translation)
    except Exception as error:
        print(error)
        return jsonify(error="Translation failed. See the terminal for details.")

if __name__ == "__main__":
    app.run(debug=True)

  