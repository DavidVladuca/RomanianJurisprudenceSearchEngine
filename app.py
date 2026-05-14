import re
from markupsafe import Markup, escape
from flask import Flask, render_template, request
from rejust_scraper import search_rejust

app = Flask(__name__)


@app.template_filter("highlight")
def highlight_filter(text: str, query: str) -> Markup:
    if not query or not text:
        return Markup(escape(text))
    escaped_text = escape(text)
    pattern = re.compile(re.escape(query.strip()), re.IGNORECASE)
    result = pattern.sub(lambda m: f"<mark>{m.group(0)}</mark>", str(escaped_text))
    return Markup(result)


@app.route("/")
def index():
    return render_template("index.html", query="", results=[], total=0, error=None)


@app.route("/cauta")
def cauta():
    query = request.args.get("q", "").strip()
    if not query:
        return render_template("index.html", query="", results=[], total=0, error=None)

    try:
        results = search_rejust(query, max_pages=3)
        return render_template("index.html", query=query, results=results, total=len(results), error=None)
    except Exception as e:
        return render_template("index.html", query=query, results=[], total=0, error=str(e))


if __name__ == "__main__":
    app.run(debug=True)
