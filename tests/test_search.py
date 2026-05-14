import json
import os
import sys
import tempfile
import unittest

# Allow importing from parent directory
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from search import load_documents, search_documents

SAMPLE_DOCS = [
    {
        "id": "t-001",
        "titlu": "Condamnare pentru infracțiunea de viol",
        "instanta": "Curtea de Apel Cluj",
        "data": "2023-04-12",
        "cuvinte_cheie": ["viol", "penal"],
        "rezumat": "Inculpatul a fost condamnat pentru viol. Apelul a fost respins.",
        "url_sursa": "https://rejust.ro/dosar/999001",
    },
    {
        "id": "t-002",
        "titlu": "Furt calificat din locuință",
        "instanta": "Judecătoria Sector 1 București",
        "data": "2022-06-01",
        "cuvinte_cheie": ["furt", "efracție"],
        "rezumat": "Inculpatul a pătruns prin efracție și a sustras bunuri.",
        "url_sursa": "https://rejust.ro/dosar/999002",
    },
    {
        "id": "t-003",
        "titlu": "Trafic de droguri de mare risc",
        "instanta": "Tribunalul București",
        "data": "2024-01-10",
        "cuvinte_cheie": ["trafic de droguri", "cocaină"],
        "rezumat": "Inculpatul transporta cocaină destinată distribuției.",
        "url_sursa": "https://rejust.ro/dosar/999003",
    },
]


class TestSearchDocuments(unittest.TestCase):

    def test_search_returns_matching_document(self):
        results = search_documents(SAMPLE_DOCS, "viol")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], "t-001")

    def test_search_returns_empty_for_no_match(self):
        results = search_documents(SAMPLE_DOCS, "omor")
        self.assertEqual(results, [])

    def test_search_is_case_insensitive(self):
        lower = search_documents(SAMPLE_DOCS, "viol")
        upper = search_documents(SAMPLE_DOCS, "VIOL")
        mixed = search_documents(SAMPLE_DOCS, "Viol")
        self.assertEqual(lower, upper)
        self.assertEqual(lower, mixed)

    def test_search_returns_empty_for_empty_query(self):
        self.assertEqual(search_documents(SAMPLE_DOCS, ""), [])
        self.assertEqual(search_documents(SAMPLE_DOCS, "   "), [])


class TestLoadDocuments(unittest.TestCase):

    def _write_temp_json(self, docs):
        f = tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        )
        json.dump(docs, f, ensure_ascii=False)
        f.close()
        return f.name

    def test_dedup_by_url_sursa(self):
        docs = [
            {
                "id": "d-001",
                "titlu": "Doc A",
                "instanta": "Judecătoria X",
                "data": "2023-01-01",
                "cuvinte_cheie": [],
                "rezumat": "Rezumat A.",
                "url_sursa": "https://rejust.ro/dosar/dup001",
            },
            {
                "id": "d-002",
                "titlu": "Doc A duplicat",
                "instanta": "Judecătoria X",
                "data": "2023-01-01",
                "cuvinte_cheie": [],
                "rezumat": "Rezumat duplicat.",
                "url_sursa": "https://rejust.ro/dosar/dup001",
            },
            {
                "id": "d-003",
                "titlu": "Doc B",
                "instanta": "Judecătoria Y",
                "data": "2023-06-15",
                "cuvinte_cheie": [],
                "rezumat": "Rezumat B.",
                "url_sursa": "https://rejust.ro/dosar/dup002",
            },
        ]
        path = self._write_temp_json(docs)
        try:
            result = load_documents(path)
            self.assertEqual(len(result), 2)
            urls = [d["url_sursa"] for d in result]
            self.assertIn("https://rejust.ro/dosar/dup001", urls)
            self.assertIn("https://rejust.ro/dosar/dup002", urls)
        finally:
            os.unlink(path)

    def test_dedup_fallback_by_hash_when_no_url(self):
        docs = [
            {
                "id": "h-001",
                "titlu": "Decizie fără URL",
                "instanta": "Curtea de Apel X",
                "data": "2022-05-10",
                "cuvinte_cheie": [],
                "rezumat": "Un rezumat.",
                "url_sursa": "",
            },
            {
                "id": "h-002",
                "titlu": "Decizie fără URL",
                "instanta": "Curtea de Apel X",
                "data": "2022-05-10",
                "cuvinte_cheie": [],
                "rezumat": "Alt rezumat, aceleași titlu/instanta/data.",
                "url_sursa": "",
            },
            {
                "id": "h-003",
                "titlu": "Altă decizie fără URL",
                "instanta": "Tribunalul Z",
                "data": "2023-08-20",
                "cuvinte_cheie": [],
                "rezumat": "Rezumat diferit.",
                "url_sursa": "",
            },
        ]
        path = self._write_temp_json(docs)
        try:
            result = load_documents(path)
            self.assertEqual(len(result), 2)
            ids = [d["id"] for d in result]
            self.assertIn("h-001", ids)
            self.assertIn("h-003", ids)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
