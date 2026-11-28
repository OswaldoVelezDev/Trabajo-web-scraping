import json
from pathlib import Path

import pytest

from alkosto_scraper import pipeline
from alkosto_scraper.web import create_app

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture
def registros():
    return json.loads((RAIZ / "data" / "snapshot_ea1.json").read_text(encoding="utf-8"))


@pytest.fixture
def hit():
    return {
        "code_string": "123", "objectID": "x", "name_text_es": "iPhone\xa017 Pro\xa0Max 256GB",
        "brand_string_mv": ["APPLE"], "pricevalue_cop_double": 6000000.0,
        "discountprice_double": 4800000.0, "percentagediscount_string": "-20%",
        "memoria-interna_string_mv": ["256 GB"], "color_string_mv": ["Negro"],
        "stocklevelstatus_string": "inStock", "stocklevel_int": 4,
        "visible_boolean": True, "url_es_string": "/iphone-17/p/123",
    }


@pytest.fixture
def data_dir(tmp_path):
    pipeline.ejecutar(tmp_path, offline=True)
    return tmp_path


@pytest.fixture
def client(data_dir):
    app = create_app(data_dir)
    app.config["TESTING"] = True
    return app.test_client()
