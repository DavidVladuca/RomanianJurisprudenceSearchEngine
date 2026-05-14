import re
from markupsafe import Markup, escape
from flask import Flask, render_template, request, jsonify, make_response
from rejust_scraper import search_rejust
from cache import get_cached, save_results, get_recent_searches, invalidate

app = Flask(__name__)

DEFAULT_MAX_RESULTS = 20
RESULT_OPTIONS = [20, 40, 60, 100]


@app.template_filter("highlight")
def highlight_filter(text: str, query: str) -> Markup:
    if not query or not text:
        return Markup(escape(text))
    escaped_text = escape(text)
    pattern = re.compile(re.escape(query.strip()), re.IGNORECASE)
    result = pattern.sub(lambda m: f"<mark>{m.group(0)}</mark>", str(escaped_text))
    return Markup(result)


def _get_max_results() -> int:
    try:
        val = int(request.cookies.get("max_results", DEFAULT_MAX_RESULTS))
        return val if val in RESULT_OPTIONS else DEFAULT_MAX_RESULTS
    except (ValueError, TypeError):
        return DEFAULT_MAX_RESULTS


@app.route("/cache-check")
def cache_check():
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"cached": False})
    results, _ = get_cached(query)
    return jsonify({"cached": results is not None})


@app.route("/")
def index():
    recent = get_recent_searches()
    max_results = _get_max_results()
    return render_template("index.html", query="", results=[], total=0,
                           error=None, cached_at=None, recent=recent,
                           max_results=max_results, result_options=RESULT_OPTIONS)


@app.route("/cauta")
def cauta():
    query = request.args.get("q", "").strip()
    force = request.args.get("refresh") == "1"
    max_results = _get_max_results()
    recent = get_recent_searches()

    # Update max_results cookie if changed via form
    new_max = request.args.get("max_results")
    if new_max:
        try:
            new_max = int(new_max)
            if new_max in RESULT_OPTIONS:
                max_results = new_max
        except (ValueError, TypeError):
            pass

    if not query:
        resp = make_response(render_template(
            "index.html", query="", results=[], total=0,
            error=None, cached_at=None, recent=recent,
            max_results=max_results, result_options=RESULT_OPTIONS
        ))
        resp.set_cookie("max_results", str(max_results), max_age=60*60*24*365)
        return resp

    # Check cache (invalidate if max_results changed)
    if not force:
        results, cached_at = get_cached(query)
        if results is not None:
            # If cached result count is less than requested, re-fetch
            if len(results) < max_results:
                force = True
            else:
                results = results[:max_results]
                resp = make_response(render_template(
                    "index.html", query=query, results=results,
                    total=len(results), error=None, cached_at=cached_at,
                    recent=recent, max_results=max_results, result_options=RESULT_OPTIONS
                ))
                resp.set_cookie("max_results", str(max_results), max_age=60*60*24*365)
                return resp

    try:
        if force:
            invalidate(query)
        results = search_rejust(query, max_results=max_results)
        save_results(query, results)
        recent = get_recent_searches()
        resp = make_response(render_template(
            "index.html", query=query, results=results,
            total=len(results), error=None, cached_at=None,
            recent=recent, max_results=max_results, result_options=RESULT_OPTIONS
        ))
        resp.set_cookie("max_results", str(max_results), max_age=60*60*24*365)
        return resp
    except Exception as e:
        resp = make_response(render_template(
            "index.html", query=query, results=[], total=0,
            error=str(e), cached_at=None, recent=recent,
            max_results=max_results, result_options=RESULT_OPTIONS
        ))
        return resp


if __name__ == "__main__":
    app.run(debug=True)
