import re
import requests
import xml.etree.ElementTree as ET
from urllib.parse import quote

SOAP_URL = "http://portalquery.just.ro/query.asmx"
PORTAL_SEARCH = "https://portal.just.ro/SitePages/cautare.aspx?k={}"
NS = "portalquery.just.ro"

SOAP_TEMPLATE = """<?xml version="1.0" encoding="utf-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"
               xmlns:tns="portalquery.just.ro"
               xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <soap:Body>
    <tns:CautareDosare>
      <tns:numarDosar></tns:numarDosar>
      <tns:obiectDosar>{query}</tns:obiectDosar>
      <tns:numeParte></tns:numeParte>
      <tns:institutie xsi:nil="true"/>
      <tns:dataStart xsi:nil="true"/>
      <tns:dataStop xsi:nil="true"/>
    </tns:CautareDosare>
  </soap:Body>
</soap:Envelope>"""

_INST_RE = re.compile(r"([A-Z][a-z]+|[A-Z]+(?=[A-Z][a-z])|[A-Z]+$|[A-Z]+(?=[A-Z]))")


def _format_institution(raw: str) -> str:
    """'JudecatoriaRADUCANENI' → 'Judecatoria RADUCANENI'"""
    m = re.match(r"^(CurteadeApel|Tribunalul|Judecatoria|CurteaMilitaradeApel)(.*)", raw)
    if m:
        prefix_map = {
            "CurteadeApel": "Curtea de Apel",
            "Tribunalul": "Tribunalul",
            "Judecatoria": "Judecătoria",
            "CurteaMilitaradeApel": "Curtea Militară de Apel",
        }
        prefix = prefix_map.get(m.group(1), m.group(1))
        return f"{prefix} {m.group(2)}"
    return raw


def _parse_date(raw: str) -> str:
    """'2017-10-31T00:00:00' → '2017-10-31'"""
    return raw[:10] if raw else ""


def _tag(name: str) -> str:
    return f"{{{NS}}}{name}"


def search_portal_just(query: str, max_results: int = 20) -> list[dict]:
    body = SOAP_TEMPLATE.format(query=query.replace("&", "&amp;").replace("<", "&lt;"))
    try:
        r = requests.post(
            SOAP_URL,
            data=body.encode("utf-8"),
            headers={
                "Content-Type": "text/xml; charset=utf-8",
                "SOAPAction": '"portalquery.just.ro/CautareDosare"',
            },
            timeout=20,
        )
        r.raise_for_status()
    except Exception as e:
        raise RuntimeError(f"portal.just.ro API error: {e}")

    root = ET.fromstring(r.content)
    dosare = root.findall(f".//{{{NS}}}Dosar")

    results = []
    seen = set()

    for dosar in dosare[:max_results]:
        def txt(tag):
            el = dosar.find(f"{{{NS}}}{tag}")
            return (el.text or "").strip() if el is not None else ""

        numar = txt("numar")
        if not numar or numar in seen:
            continue
        seen.add(numar)

        institutie_raw = txt("institutie")
        institutie = _format_institution(institutie_raw)
        data = _parse_date(txt("data"))
        obiect = txt("obiect")
        stadiu = txt("stadiuProcesualNume") or txt("stadiuProcesual")
        categorie = txt("categorieCazNume") or txt("categorieCaz")
        departament = txt("departament")

        parti = dosar.findall(f".//{{{NS}}}DosarParte")
        parti_str = ", ".join(
            f"{p.findtext(f'{{{NS}}}nume', '')} ({p.findtext(f'{{{NS}}}calitateParte', '')})"
            for p in parti[:4]
        )

        url_sursa = PORTAL_SEARCH.format(quote(numar))
        titlu = f"Dosar {numar} — {obiect}" if obiect else f"Dosar {numar}"

        results.append({
            "id": numar.replace("/", "-"),
            "titlu": titlu,
            "instanta": institutie,
            "data": data,
            "obiect": obiect,
            "stadiu": stadiu,
            "solutie": categorie,
            "rezumat": parti_str,
            "tip_document": departament,
            "cuvinte_cheie": [],
            "url_sursa": url_sursa,
            "sursa": "portal.just.ro",
        })

    return results
