"""Pruebas end-to-end contra la app desplegada.

Se ejecutan en el workflow de CD con BASE_URL=<url pública>.
Localmente: BASE_URL=http://localhost:8000 pytest tests/e2e
"""
import os

import pytest
import requests

BASE_URL = os.getenv("BASE_URL")
pytestmark = [pytest.mark.e2e,
              pytest.mark.skipif(not BASE_URL, reason="BASE_URL no definido")]


def test_health():
    r = requests.get(f"{BASE_URL}/health", timeout=30)
    assert r.status_code == 200
    j = r.json()
    assert j["status"] == "ok" and j["productos"] > 0
    esperado = os.getenv("EXPECTED_SHA")
    if esperado:
        assert j["commit"] == esperado


def test_dashboard():
    r = requests.get(BASE_URL, timeout=30)
    assert r.status_code == 200 and "Monitor de precios" in r.text


def test_api_resumen():
    j = requests.get(f"{BASE_URL}/api/resumen", timeout=30).json()
    assert j["resumen"]["productos"] > 0
