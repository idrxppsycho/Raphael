"""Free, key-less web lookups: weather, search and headlines."""

import gzip
import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36 Raphael/2.0"

WMO = {
    0: "clear and bright", 1: "mostly clear", 2: "partly cloudy", 3: "overcast",
    45: "foggy", 48: "icy fog", 51: "light drizzle", 53: "drizzle", 55: "heavy drizzle",
    56: "freezing drizzle", 57: "freezing drizzle", 61: "light rain", 63: "rain",
    65: "heavy rain", 66: "freezing rain", 67: "freezing rain", 71: "light snow",
    73: "snow", 75: "heavy snow", 77: "snow grains", 80: "rain showers",
    81: "rain showers", 82: "heavy rain showers", 85: "snow showers", 86: "snow showers",
    95: "a thunderstorm", 96: "a thunderstorm with hail", 99: "a thunderstorm with hail",
}


class WebError(Exception):
    pass


def fetch(url, timeout=10, max_bytes=600000):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept": "application/json, text/xml, text/html;q=0.9, */*;q=0.5",
        "Accept-Language": "en-US,en;q=0.8", "Accept-Encoding": "gzip",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            raw = res.read(max_bytes + 1)[:max_bytes]
            if (res.headers.get("Content-Encoding") or "").lower() == "gzip":
                raw = gzip.decompress(raw)
            return raw.decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        raise WebError("The service answered with an error (%s)." % e.code)
    except urllib.error.URLError as e:
        raise WebError("I couldn't reach the internet just now (%s)." % getattr(e, "reason", "network error"))
    except Exception as e:
        raise WebError("That lookup didn't finish: %s" % (str(e) or "network error"))


def get_json(url, timeout=10):
    text = fetch(url, timeout=timeout)
    try:
        return json.loads(text)
    except ValueError:
        raise WebError("The service sent back something I couldn't read.")


def _clean_html(text):
    text = re.sub(r"<[^>]+>", " ", html.unescape(str(text or "")))
    return re.sub(r"\s+", " ", text).strip()


def geocode(city):
    city = str(city or "").strip()
    if not city:
        raise WebError("Which city should I check?")
    url = "https://geocoding-api.open-meteo.com/v1/search?" + urllib.parse.urlencode(
        {"name": city, "count": 1, "language": "en", "format": "json"})
    data = get_json(url, timeout=6)
    results = data.get("results") or []
    if not results:
        raise WebError("I couldn't find a place called %s." % city)
    top = results[0]
    name = top.get("name") or city
    region = top.get("admin1") or ""
    country = top.get("country_code") or top.get("country") or ""
    label = name
    if region and region.lower() != name.lower():
        label += ", " + region
    if country:
        label += ", " + country.upper() if len(country) <= 3 else ", " + country
    return {"name": name, "label": label, "lat": top.get("latitude"), "lon": top.get("longitude")}


def get_weather(city, units="imperial"):
    place = geocode(city)
    if place.get("lat") is None or place.get("lon") is None:
        raise WebError("I couldn't pin down that location.")
    metric = units == "metric"
    params = {
        "latitude": place["lat"], "longitude": place["lon"],
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code",
        "daily": "temperature_2m_max,temperature_2m_min",
        "timezone": "auto", "forecast_days": 1,
        "temperature_unit": "celsius" if metric else "fahrenheit",
    }
    url = "https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(params)
    data = get_json(url, timeout=6)
    cur = data.get("current") or {}
    daily = data.get("daily") or {}
    temp = cur.get("temperature_2m")
    if temp is None:
        raise WebError("The weather service didn't return a temperature.")
    high = (daily.get("temperature_2m_max") or [temp])[0]
    low = (daily.get("temperature_2m_min") or [temp])[0]
    code = int(cur.get("weather_code") or 0)
    return {
        "ok": True, "city": place["label"], "temp": int(round(temp)),
        "feels": int(round(cur.get("apparent_temperature") if cur.get("apparent_temperature") is not None else temp)),
        "high": int(round(high)), "low": int(round(low)),
        "desc": WMO.get(code, "unsettled skies"),
        "humidity": cur.get("relative_humidity_2m"),
        "unit": "°C" if metric else "°F",
    }


def web_search(query, limit=5):
    query = re.sub(r"\s+", " ", str(query or "")).strip()
    if not query:
        raise WebError("What should I look up?")
    limit = max(1, min(int(limit or 5), 8))
    abstract = None
    topics = []
    wiki = []
    ddg_error = None
    wiki_error = None
    try:
        url = "https://api.duckduckgo.com/?" + urllib.parse.urlencode(
            {"q": query, "format": "json", "no_html": 1, "skip_disambig": 1})
        data = get_json(url, timeout=8)
        if isinstance(data, dict):
            if data.get("AbstractText"):
                abstract = (data.get("Heading") or query, data["AbstractText"], data.get("AbstractURL") or "")
            for topic in data.get("RelatedTopics") or []:
                if isinstance(topic, dict) and topic.get("Text"):
                    topics.append((topic.get("Text", "")[:70], topic.get("Text", ""), topic.get("FirstURL") or ""))
                elif isinstance(topic, dict):
                    for sub in (topic.get("Topics") or [])[:3]:
                        if isinstance(sub, dict) and sub.get("Text"):
                            topics.append((sub.get("Text", "")[:70], sub.get("Text", ""), sub.get("FirstURL") or ""))
    except WebError as e:
        ddg_error = e
    try:
        wurl = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
            {"action": "query", "list": "search", "srsearch": query, "format": "json", "srlimit": limit, "utf8": 1})
        wdata = get_json(wurl, timeout=8)
        hits = ((wdata.get("query") or {}).get("search") or []) if isinstance(wdata, dict) else []
        for hit in hits:
            if not isinstance(hit, dict):
                continue
            title = hit.get("title") or ""
            snippet = _clean_html(hit.get("snippet") or "")
            if title and snippet:
                wiki.append((title, snippet, "https://en.wikipedia.org/wiki/" + urllib.parse.quote(str(title).replace(" ", "_"))))
    except WebError as e:
        wiki_error = e
    results = []
    seen = set()

    def add(title, snippet, url):
        title = _clean_html(title)
        snippet = _clean_html(snippet)
        if not title or not snippet:
            return
        key = title.lower()
        if key in seen:
            return
        seen.add(key)
        results.append({"title": title, "snippet": snippet[:420], "url": url or ""})

    if abstract:
        add(*abstract)
    for item in wiki + topics:
        if len(results) >= limit:
            break
        add(*item)
    if not results:
        if ddg_error is not None and wiki_error is not None:
            raise WebError("Search services are busy right now. Try again in a moment.")
        raise WebError("I couldn't find anything solid on that. Want to try different words?")
    return results[:limit]


def get_news(topic="", limit=6):
    topic = str(topic or "").strip()
    if topic:
        url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
            {"q": topic, "hl": "en-US", "gl": "US", "ceid": "US:en"})
    else:
        url = "https://news.google.com/rss?" + urllib.parse.urlencode({"hl": "en-US", "gl": "US", "ceid": "US:en"})
    text = fetch(url, timeout=10)
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        raise WebError("The headlines feed came back unreadable.")
    items = []
    for item in root.findall(".//item")[:limit]:
        title = (item.findtext("title") or "").strip()
        source = ""
        if " - " in title:
            title, source = title.rsplit(" - ", 1)
        if not source:
            src_el = item.find("source")
            source = (src_el.text if src_el is not None else "") or ""
        items.append({"title": _clean_html(title), "source": _clean_html(source) or "News",
                      "link": (item.findtext("link") or "").strip(),
                      "published": (item.findtext("pubDate") or "").strip()})
    if not items:
        raise WebError("No fresh headlines came through for that.")
    return items
