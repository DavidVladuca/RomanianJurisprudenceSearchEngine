import re
import hashlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from markupsafe import Markup, escape
from flask import Flask, render_template, request, jsonify, make_response
from rejust_scraper import search_rejust
from jurisprudenta_scraper import search_jurisprudenta
from portal_just_scraper import search_portal_just
from cache import get_cached, save_results, get_recent_searches, invalidate

app = Flask(__name__)

ALL_SOURCES = ["rejust.ro", "jurisprudenta.com", "portal.just.ro"]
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


def _get_sources() -> list[str]:
    raw = request.cookies.get("sources", ",".join(ALL_SOURCES))
    selected = [s for s in raw.split(",") if s in ALL_SOURCES]
    return selected if selected else ALL_SOURCES


def _dedup(results: list[dict]) -> list[dict]:
    seen_urls = set()
    seen_content = set()
    out = []
    for doc in results:
        url = doc.get("url_sursa", "")
        if url and url in seen_urls:
            continue
        title_norm = re.sub(r"\s+", " ", doc.get("titlu", "").lower().strip())
        data = doc.get("data", "")
        content_key = hashlib.sha256(f"{title_norm}|{data}".encode()).hexdigest()
        if content_key in seen_content:
            continue
        if url:
            seen_urls.add(url)
        seen_content.add(content_key)
        out.append(doc)
    return out


def _fetch_source(source: str, query: str, max_results: int) -> list[dict]:
    if source == "rejust.ro":
        return search_rejust(query, max_results=max_results)
    elif source == "jurisprudenta.com":
        return search_jurisprudenta(query, max_results=max_results)
    elif source == "portal.just.ro":
        return search_portal_just(query, max_results=max_results)
    return []


def _search(query: str, sources: list[str], max_results: int, force: bool) -> tuple[list[dict], str | None, bool]:
    """Returns (results, oldest_cached_at, is_truncated).

    Cache hit logic:
    - Use cache if fresh AND (count >= max_results OR previously fetched with >= max_results).
    - Re-fetch only if user wants more than what was fetched before.
    """
    cached_results = {}
    to_fetch = []
    cache_info = {}

    for source in sources:
        if not force:
            results, fetched_at, fetched_max = get_cached(query, source)
            if results is not None:
                # Use cache if we have enough results, OR if we already fetched
                # with this max (fewer results = that's all the source has)
                if len(results) >= max_results or (fetched_max is not None and fetched_max >= max_results):
                    cached_results[source] = (results[:max_results], fetched_at)
                    cache_info[source] = fetched_at
                    continue
        if force:
            invalidate(query, source)
        to_fetch.append(source)

    fetched = {}
    if to_fetch:
        with ThreadPoolExecutor(max_workers=len(to_fetch)) as ex:
            future_to_source = {ex.submit(_fetch_source, s, query, max_results): s for s in to_fetch}
            for future in as_completed(future_to_source):
                source = future_to_source[future]
                try:
                    results = future.result()
                    save_results(query, source, results, requested_max=max_results)
                    fetched[source] = (results, None)
                except Exception:
                    fetched[source] = ([], None)

    all_results = []
    for source in sources:
        if source in cached_results:
            all_results.extend(cached_results[source][0])
        elif source in fetched:
            all_results.extend(fetched[source][0])

    all_results.sort(key=lambda d: d.get("data", ""), reverse=True)
    all_results = _dedup(all_results)[:max_results]

    # Truncated = served (at least partly) from cache and got fewer than requested
    served_from_cache = bool(cached_results)
    is_truncated = served_from_cache and len(all_results) < max_results

    oldest_cache = None
    for ts in cache_info.values():
        if oldest_cache is None or ts < oldest_cache:
            oldest_cache = ts

    return all_results, oldest_cache, is_truncated


@app.route("/cache-check")
def cache_check():
    query = request.args.get("q", "").strip()
    sources = _get_sources()
    if not query:
        return jsonify({"cached": False})
    all_cached = all(get_cached(query, s)[0] is not None for s in sources)
    return jsonify({"cached": all_cached})


@app.route("/")
def index():
    recent = get_recent_searches()
    max_results = _get_max_results()
    sources = _get_sources()
    return render_template("index.html", query="", results=[], total=0,
                           error=None, cached_at=None, is_truncated=False, recent=recent,
                           max_results=max_results, result_options=RESULT_OPTIONS,
                           sources=sources, all_sources=ALL_SOURCES)


@app.route("/cauta")
def cauta():
    query = request.args.get("q", "").strip()
    force = request.args.get("refresh") == "1"
    max_results = _get_max_results()
    sources = _get_sources()

    new_max = request.args.get("max_results")
    if new_max:
        try:
            v = int(new_max)
            if v in RESULT_OPTIONS:
                max_results = v
        except (ValueError, TypeError):
            pass

    new_sources = request.args.getlist("sources")
    if new_sources:
        sources = [s for s in new_sources if s in ALL_SOURCES] or ALL_SOURCES

    recent = get_recent_searches()

    if not query:
        resp = make_response(render_template(
            "index.html", query="", results=[], total=0,
            error=None, cached_at=None, is_truncated=False, recent=recent,
            max_results=max_results, result_options=RESULT_OPTIONS,
            sources=sources, all_sources=ALL_SOURCES
        ))
        resp.set_cookie("max_results", str(max_results), max_age=60*60*24*365)
        resp.set_cookie("sources", ",".join(sources), max_age=60*60*24*365)
        return resp

    try:
        results, cached_at, is_truncated = _search(query, sources, max_results, force)
        recent = get_recent_searches()
        resp = make_response(render_template(
            "index.html", query=query, results=results,
            total=len(results), error=None, cached_at=cached_at,
            is_truncated=is_truncated,
            recent=recent, max_results=max_results, result_options=RESULT_OPTIONS,
            sources=sources, all_sources=ALL_SOURCES
        ))
        resp.set_cookie("max_results", str(max_results), max_age=60*60*24*365)
        resp.set_cookie("sources", ",".join(sources), max_age=60*60*24*365)
        return resp
    except Exception as e:
        resp = make_response(render_template(
            "index.html", query=query, results=[], total=0,
            error=str(e), cached_at=None, is_truncated=False, recent=recent,
            max_results=max_results, result_options=RESULT_OPTIONS,
            sources=sources, all_sources=ALL_SOURCES
        ))
        return resp


if __name__ == "__main__":
    app.run(debug=True)
