"""Spider Scrapy que consulta el índice Algolia de alkosto.com (EA1)."""
import json
from urllib.parse import urlencode

import scrapy

from . import config
from .transform import hit_a_registro


def construir_cuerpo(filtros, pagina, hits):
    params = urlencode({"query": "", "filters": filtros,
                        "hitsPerPage": hits, "page": pagina})
    return json.dumps({"params": params})


class AlgoliaSpider(scrapy.Spider):
    name = "alkosto_algolia"
    custom_settings = {
        "USER_AGENT": config.USER_AGENT,
        "ROBOTSTXT_OBEY": False,
        "HTTPERROR_ALLOW_ALL": True,
        "DOWNLOAD_DELAY": 1,
        "LOG_LEVEL": "INFO",
    }

    def __init__(self, filtros=config.FILTRO_CATEGORIA, paginas=config.PAGINAS,
                 hits=config.HITS_POR_PAGINA, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.filtros = filtros
        self.paginas = int(paginas)
        self.hits = int(hits)
        self.vistos = set()

    def peticiones(self):
        for n in range(self.paginas):
            yield scrapy.Request(
                config.ENDPOINT,
                method="POST",
                body=construir_cuerpo(self.filtros, n, self.hits),
                headers={
                    "X-Algolia-Application-Id": config.APP_ID,
                    "X-Algolia-API-Key": config.API_KEY,
                    "Content-Type": "application/json",
                    "Origin": config.BASE_URL,
                    "Referer": config.BASE_URL + "/",
                },
                callback=self.parse,
                cb_kwargs={"pagina": n},
                dont_filter=True,
            )

    async def start(self):
        for r in self.peticiones():
            yield r

    def start_requests(self):
        return self.peticiones()

    def parse(self, response, pagina):
        if response.status != 200:
            self.logger.error("Página %s: HTTP %s", pagina, response.status)
            return
        hits = response.json().get("hits", [])
        self.logger.info("Página %s: %s hits", pagina, len(hits))
        for h in hits:
            registro = hit_a_registro(h, pagina)
            if registro["SKU"] in self.vistos:
                continue
            self.vistos.add(registro["SKU"])
            yield registro
