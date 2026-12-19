import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from vbp.gdelt_observations import convert
from vbp.registry_reporting import encode_observation_bundle, load_observations, load_registry_manifest

STAMP = datetime(2026,12,19,4,tzinfo=timezone.utc)
URL = ("https://api.gdeltproject.org/api/v2/doc/doc?query=archaeology&mode=timelinevolraw"
       "&format=json&startdatetime=20261201000000&enddatetime=20261208235959")
ROW = {"date":"20261201T000000Z", "value":0, "norm":100}


class TestGdeltObservations(unittest.TestCase):
    def convert(self, data=None, payload=None, **kwargs):
        if payload is None:
            payload = json.dumps({"timeline":[{"series":"Article Count", "data":[ROW] if data is None else data}]}).encode()
        args = dict(request_url=URL, locale="en", collected_at=STAMP)
        args.update(kwargs)
        return convert(payload, **args)

    def test_raw_denominator_zero_and_missing_preserved(self):
        payload = json.dumps({"timeline":[{"series":"Article Count","data":[ROW,
            {"date":"20261202","value":0,"norm":0}]}]}).encode()
        doc, audit = self.convert(payload=payload)
        rows = doc["observations"]
        self.assertEqual([(r["metric"],r["value"]) for r in rows],
                         [("matching_articles",0),("monitored_articles",100),
                          ("matching_articles",0),("monitored_articles",0)])
        self.assertEqual(audit["missing_days"], 6)
        self.assertEqual(audit["zero_denominator_days"], 1)
        self.assertEqual(rows[0]["payload_sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual((rows[0]["country"],rows[0]["coverage"]), ("ZZ","unknown"))
        self.assertFalse(audit["ranking_authorized"])
        self.assertIn("GDELT Project", audit["attribution"])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "obs.json"
            path.write_bytes(encode_observation_bundle(doc))
            self.assertEqual(len(load_observations(path)[0]),4)

    def test_fail_closed_counts_dates_and_duplicates(self):
        for row in ({**ROW,"value":True},{**ROW,"value":-1},{**ROW,"value":101},
                    {**ROW,"norm":1.5},{**ROW,"date":"20261201T010000Z"},
                    {**ROW,"date":"20261209T000000Z"}):
            with self.subTest(row=row), self.assertRaises(ValueError):
                self.convert([row])
        with self.assertRaises(ValueError):
            self.convert([ROW, ROW])

    def test_request_context_rejected(self):
        for url in (URL.replace("https://","http://"), URL.replace("api.gdeltproject.org","example.com"),
                    URL+"&timelinesmooth=5", URL+"&query=other", URL+"&timespan=2w",
                    URL.replace("timelinevolraw","timelinevol"), URL.replace("20261208235959","20261202235959")):
            with self.subTest(url=url), self.assertRaises(ValueError):
                self.convert(request_url=url)

    def test_wrong_response_and_duplicate_keys(self):
        for payload in (b'{}',b'{"timeline":[],"timeline":[]}',
                        b'{"timeline":[{"series":"Volume Intensity","data":[]}]}',
                        b'{"timeline":[{"series":"Article Count","data":[{"date":"20261201","value":NaN,"norm":100}]}]}'):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                self.convert(payload=payload)

    def test_empty_response_not_zero_demand(self):
        doc,audit = self.convert(payload=b'{"timeline":[]}')
        self.assertEqual(doc["observations"],[])
        self.assertEqual(audit["missing_days"],8)

    def test_series_bound_to_payload_and_context(self):
        a,_ = self.convert()
        b,_ = self.convert(request_url=URL.replace("archaeology","history"))
        c,_ = self.convert([{**ROW,"value":10}])
        self.assertEqual(len({d["observations"][0]["series_id"] for d in (a,b,c)}),3)

    def test_unverified_catalog_and_no_market(self):
        reg = load_registry_manifest(Path(__file__).resolve().parents[1]/"config/intelligence-registry.example.json")
        source = reg.sources.get("gdelt.events")
        self.assertEqual(source.classification,"UNVERIFIED")
        self.assertEqual(source.countries,("ZZ",))
        self.assertFalse(source.scoring_eligible(as_of=STAMP.date(),country="ZZ",locale="en"))
