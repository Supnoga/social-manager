"""Kľúčové slová kanálov a predvolené popisy/tagy (Oliver 28.12.2026)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import captions, channel_seo, db, languages  # noqa: E402

EN = {"id": 1, "name": "Cash Xplained", "lang": "en", "external_id": "UC1"}


def test_data_complete():
    d = channel_seo.data()
    for group in d.values():
        for name, v in group.items():
            assert v["line"] and "http" not in v["line"] and len(v["hashtags"]) == 3 and len(v["keywords"]) >= 5, name
            assert all(h.startswith("#") and " " not in h for h in v["hashtags"]), name
    for lang in d["n2n"]:
        s = channel_seo.keyword_string({"name": "N2N TECHNOLOGY X", "lang": lang})
        assert s.startswith('"N2N TECHNOLOGY X" ') and len(s) <= 500
    assert {l for ls in languages.COUNTRY_LANGS.values() for l in ls} <= set(d["n2n"])


def test_lookup():
    assert channel_seo.for_account(EN)["hashtags"][0] == "#Economy"
    assert "heat pump" in channel_seo.for_account({"name": "N2N TECHNOLOGY Ireland", "lang": "en"})["keywords"]
    assert channel_seo.for_account({"name": "Dupie France", "lang": "fr"}) != channel_seo.for_account({"name": "Dupie", "lang": "en"})
    assert channel_seo.for_account({"name": "Neznámy", "lang": "en"}) == {} == channel_seo.for_account(None)


@pytest.fixture
def base(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db")
    monkeypatch.setattr(db, "_con", None)
    monkeypatch.setattr(db._local, "con", None, raising=False)
    return {"id": 1, "project_id": 0, "lang": "en", "title": "Why prices rise", "caption": "Hook", "hashtags": "#Prices",
            "description": "Prices rise when money loses value over the years.", "file_path": str(tmp_path / "v.mp4")}


def test_short_and_long(base, monkeypatch):
    line = channel_seo.for_account(EN)["line"]
    monkeypatch.setattr(captions, "_is_long", lambda v: False)
    b = captions.build(base, "youtube", EN)
    assert line not in b["text"] and b["text"].endswith("#Prices #Economy #Money")
    assert b["tags"][0] == "Prices" and "economics explained" in b["tags"] and len(b["tags"]) <= 8
    monkeypatch.setattr(captions, "_is_long", lambda v: True)
    assert line in captions.build(base, "youtube", EN)["text"]


def test_apply_keeps_other_settings(monkeypatch):
    sent, branding = [], {"channel": {"title": "T", "description": "D", "country": "US"}, "image": {"bannerExternalUrl": "b"}}

    class Resp:
        status_code, text = 200, ""

        def json(self):
            return {"items": [{"brandingSettings": branding}]}

    class C:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def get(self, *a, **k):
            return Resp()

        def put(self, url, **k):
            sent.append(k["json"])
            return Resp()

    monkeypatch.setattr(channel_seo, "client", lambda **k: C())
    monkeypatch.setattr(channel_seo, "_channels", lambda ids=None: [EN])
    monkeypatch.setattr(channel_seo.youtube, "access_token", lambda a: "x")
    monkeypatch.setattr(channel_seo.youtube, "count_units", lambda a, n: None)
    monkeypatch.setattr(channel_seo.youtube, "spare_ok", lambda a, n: True)
    assert channel_seo.apply({})["done"] == ["Cash Xplained"]
    bs = sent[0]["brandingSettings"]
    assert bs["channel"]["description"] == "D" and bs["image"] == {"bannerExternalUrl": "b"}
    assert bs["channel"]["keywords"].startswith('"Cash Xplained" "economics explained"')
    assert bs["channel"]["defaultLanguage"] == "en" and bs["channel"]["country"] == "US"
    assert channel_seo.apply({})["same"] == ["Cash Xplained"]
    monkeypatch.setattr(channel_seo.youtube, "spare_ok", lambda a, n: False)
    branding["channel"]["keywords"] = ""
    assert channel_seo.apply({})["later"] == ["Cash Xplained"] and len(sent) == 1


def test_fill_missing():
    ch = {"title": "N2N s.r.o.", "defaultLanguage": "en"}
    a = {"name": "N2N s.r.o.", "lang": "sk"}
    assert channel_seo.fill(ch, a) and ch["defaultLanguage"] == "sk" and ch["country"] == "SK" and "čerpadlá" in ch["description"]
    assert not channel_seo.fill(ch, a)
    de = {"title": "N2N TECHNOLOGY Deutschland"}
    assert channel_seo.fill(de, {"name": "N2N TECHNOLOGY Deutschland", "lang": "de"}) and "country" not in de
    for g in channel_seo.data().values():
        assert all(v["about"] and "http" not in v["about"] for v in g.values())


def test_category(monkeypatch):
    monkeypatch.setattr(db, "get_setting", lambda k, d=None: None)
    assert [channel_seo.youtube.category({"project_id": p}) for p in (1, 2, 4, 62, 70)] == ["28", "26", "27", "20", "24"]
