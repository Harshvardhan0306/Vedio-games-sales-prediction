import unittest
from datetime import date
from app import app

GAME = dict(Name="Test Drive", Platform="Wii", Genre="Racing", Publisher="Nintendo", Year=2010)


class AppTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_pages(self):
        for path in ("/", "/analytics", "/explorer", "/predict", "/performance", "/dataset", "/studio", "/api/game-detail?rank=1"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_navigation_and_diagnostics(self):
        import json
        for path in ("/", "/analytics", "/explorer", "/predict", "/performance", "/dataset", "/studio"):
            html = self.client.get(path).get_data(as_text=True)
            dock = html.split('<nav class="pulse-dock"', 1)[1].split("</nav>", 1)[0]
            self.assertEqual(dock.count("<a "), 7)
            self.assertEqual(dock.count('aria-current="page"'), 1)
        self.assertIn(b'id="missing-values"', self.client.get("/dataset").data)
        page = self.client.get("/performance").get_data(as_text=True)
        points = json.loads(page.split('id="curve-data">', 1)[1].split("</script>", 1)[0])
        self.assertEqual([p["percent"] for p in points], [10, 25, 50, 75, 100])
        self.assertTrue(all(p["validation"] >= 0 and p["training"] >= 0 for p in points))
        self.assertTrue(all(a["rows"] < b["rows"] for a, b in zip(points, points[1:])))

    def test_chart_inputs(self):
        import json
        page = self.client.get("/performance").get_data(as_text=True)
        models = json.loads(page.split('id="model-data">', 1)[1].split("</script>", 1)[0])
        self.assertEqual(len(models), 5)
        for model in models:
            points = model["actual_vs_predicted"]
            self.assertEqual(len(points["actual"]), 3287)
            self.assertEqual(len(points["predicted"]), 3287)
            self.assertTrue(model["feature_importance"])
            mse = sum(e**2 for e in model["residuals"]) / len(points["actual"])
            self.assertAlmostEqual(mse, model["holdout_metrics"]["rmse"]**2, places=5)
        self.assertIn(b'id="correlations"', self.client.get("/dataset").data)
        self.assertIn(b'id="split-plot"', self.client.get("/analytics").data)
        self.assertIn(b'id="forecast-bars"', self.client.get("/predict").data)

    def test_chart_explanation_totals(self):
        catalog = self.client.get("/api/catalog").get_json()
        for query in ("", "mario"):
            rows = [r for r in catalog if query in r[1].lower()]
            for page in (1, 2):
                data = self.client.get("/api/games", query_string={"q": query, "page": page, "page_size": 5}).get_json()
                summary = data["sales_summary"]
                self.assertEqual(data["total"], len(rows))
                self.assertEqual(summary["titles"], len({r[1] for r in rows}))
                self.assertAlmostEqual(summary["global"], sum(r[10] for r in rows))
                for i, value in enumerate(summary["regions"]):
                    self.assertAlmostEqual(value, sum(r[6+i] for r in rows))

    def test_first_visit(self):
        from html.parser import HTMLParser

        class Defaults(HTMLParser):
            def __init__(self):
                super().__init__()
                self.values = {}
                self.select = None

            def handle_starttag(self, tag, attrs):
                fields = dict(attrs)
                if tag == "input" and fields.get("name") in GAME:
                    self.values[fields["name"]] = fields.get("value")
                if tag == "select":
                    self.select = fields.get("name")
                if tag == "option" and self.select and "disabled" not in fields:
                    if "selected" in fields or self.select not in self.values:
                        self.values[self.select] = fields.get("value")

            def handle_endtag(self, tag):
                if tag == "select":
                    self.select = None

        for path in ("/", "/analytics", "/explorer", "/predict", "/performance", "/dataset", "/studio"):
            self.assertIn(b"How to use this page", self.client.get(path).data)
        parser = Defaults()
        parser.feed(self.client.get("/predict").get_data(as_text=True))
        self.assertEqual(parser.values["model"], "Best model")
        self.assertTrue(all(parser.values.get(field) for field in GAME))
        self.assertNotIn(parser.values["Name"], {row[1] for row in self.client.get("/api/catalog").get_json()})
        response = self.client.post("/api/predict", json=parser.values)
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(response.get_json()["prediction"], 0)

    def test_deployed_models(self):
        from unittest.mock import patch
        from src.pipeline.predict_pipeline import PredictPipeline
        from src.pipeline import portable
        if PredictPipeline.local_ready() and not portable.available():
            self.skipTest("Local models changed since the last portable export")
        sample = dict(Name="Petz: Crazy Monkeyz", Platform="Wii", Year=2008,
                      Genre="Simulation", Publisher="Ubisoft")
        with patch.object(PredictPipeline, "local_ready", return_value=False):
            self.assertTrue(self.client.get("/health").get_json()["artifacts_ready"])
            r = self.client.post("/api/predict", json=sample)
            self.assertEqual(r.status_code, 200)
            self.assertGreaterEqual(r.get_json()["prediction"], 0)
            with patch.object(portable, "available", return_value=False):
                self.assertEqual(self.client.get("/health").get_json()["status"], "degraded")
                self.assertEqual(self.client.post("/api/predict", json=sample).status_code, 503)

    def test_comparison(self):
        result = self.client.post("/api/predict", json=dict(GAME, model="Compare all models")).get_json()
        self.assertEqual(len(result["comparisons"]), 5)
        self.assertGreaterEqual(result["prediction"], 0)
        self.assertTrue(result["contributions"])
        context = result["context"]
        self.assertEqual(len(context["options"]), 3)
        self.assertTrue(0 <= context["probability"] <= 1)

    def test_brand(self):
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn("<title>Game Pulse", page)
        self.assertIn("Game <em>Pulse</em>", page)

    def test_year(self):
        for year, status in [(date.today().year, 200), (date.today().year + 1, 400), ("bad", 400)]:
            self.assertEqual(self.client.post("/api/predict", json=dict(GAME, Year=year)).status_code, status)

    def test_platforms(self):
        rows = self.client.get("/api/whatif", query_string={k.lower(): v for k,v in GAME.items()}).get_json()["results"]
        self.assertEqual({r["platform"] for r in rows}, {g[2] for g in self.client.get("/api/catalog").get_json()})
        first = rows[0]
        single = self.client.post("/api/predict", json=dict(GAME, Platform=first["platform"]))
        self.assertEqual(first["prediction"], single.get_json()["prediction"])

    def test_full_coverage(self):
        import csv
        import io
        rows = self.client.get("/api/catalog").get_json()
        with self.client.get("/catalog.csv") as download:
            raw = list(csv.reader(io.StringIO(download.data.decode("utf-8-sig"))))
        self.assertEqual(len(rows), 16598)
        self.assertEqual([r[0] for r in rows], [int(r[0]) for r in raw[1:]])
        info = self.client.get("/api/analytics").get_json()
        self.assertEqual(sum(info["distribution_binned"]["counts"]),len(rows))
        self.assertEqual(len(info["distribution"]),len(rows))
        self.assertEqual(sum(g["games"] for g in info["landscape"]),len(rows))
        self.assertEqual(self.client.get("/arcade").status_code, 404)
        self.assertNotIn(b"Pulse Arcade", self.client.get("/").data)
        self.assertEqual(self.client.get("/api/games?q=%5B").status_code,200)
        metrics = self.client.get("/api/metrics").get_json()
        for item in metrics["models"].values():
            self.assertEqual(len(item["residuals"]),3287)

    def test_explanation(self):
        result = self.client.post("/api/predict", json=GAME).get_json()
        total = sum(v["effect"] for v in result["contributions"])
        self.assertAlmostEqual(total + result["reference"]["prediction"],result["prediction"],delta=.00051)
