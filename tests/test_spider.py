import json

from scrapy.http import Request, TextResponse

from alkosto_scraper import config
from alkosto_scraper.spider import AlgoliaSpider, construir_cuerpo


def _respuesta(cuerpo, status=200):
    req = Request(config.ENDPOINT, method="POST")
    return TextResponse(url=config.ENDPOINT, status=status, request=req,
                        body=json.dumps(cuerpo).encode(), encoding="utf-8")


def test_construir_cuerpo():
    params = json.loads(construir_cuerpo("f:1", 2, 25))["params"]
    assert "page=2" in params and "hitsPerPage=25" in params


def test_peticiones_por_pagina():
    reqs = list(AlgoliaSpider(paginas=3).peticiones())
    assert len(reqs) == 3
    assert reqs[0].method == "POST"
    assert reqs[0].headers[b"X-Algolia-Application-Id"] == config.APP_ID.encode()


def test_parse_deduplica(hit):
    spider = AlgoliaSpider()
    items = list(spider.parse(_respuesta({"hits": [hit, hit]}), pagina=0))
    assert len(items) == 1 and items[0]["SKU"] == "123"


def test_parse_error_http():
    assert list(AlgoliaSpider().parse(_respuesta({}, status=403), pagina=0)) == []
