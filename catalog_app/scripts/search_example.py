#!/usr/bin/env python3
"""Example: query the running catalog_app `/search` endpoint.

Requires `requests` (pip install requests).

Usage:
  python scripts/search_example.py
"""
import requests
import json

BASE = "http://127.0.0.1:8000"

def search(category=None, description=None, tags=None):
    params = {}
    if category:
        params['category'] = category
    if description:
        params['description'] = description
    if tags:
        params['tags'] = tags

    resp = requests.get(f"{BASE}/search", params=params)
    resp.raise_for_status()
    data = resp.json()
    print(json.dumps(data, indent=2))


if __name__ == '__main__':
    # Adjust parameters as needed. Example values the catalog contains:
    # category: MDE
    # description: "Radar Wind Profiler"
    # tags: "RWP, wind"
    search(category='MDE', description='Radar Wind Profiler', tags='RWP, wind')
