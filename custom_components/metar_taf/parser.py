"""Wrappers around python-metar with safe access and TAF + flight category helpers."""
from __future__ import annotations

import logging
import re
from typing import Any

from metar.Metar import Metar

_LOGGER = logging.getLogger(__name__)

CLOUD_COVER_TO_OKTAS = {"FEW": 2, "SCT": 4, "BKN": 6, "OVC": 8, "VV": 8}


def _safe(getter):
    try:
        return getter()
    except Exception:  # noqa: BLE001
        return None


def parse_metar(raw: str) -> dict[str, Any]:
    """Parse a raw METAR string into a structured dict. Tolerant of partial data."""
    raw = raw.strip()
    out: dict[str, Any] = {"raw": raw}
    try:
        m = Metar(raw, strict=False)
    except Exception as exc:  # noqa: BLE001
        _LOGGER.warning("METAR parse failed for %.30s…: %s", raw, exc)
        return out

    out["station"] = m.station_id
    out["observed_at"] = m.time.isoformat() if m.time else None

    if m.wind_dir is not None:
        try:
            wd = int(m.wind_dir.value())
        except Exception:  # noqa: BLE001
            wd = None
    else:
        wd = None
    ws = _safe(lambda: int(m.wind_speed.value("KT"))) if m.wind_speed else None
    wg = _safe(lambda: int(m.wind_gust.value("KT"))) if m.wind_gust else None
    vfrom = _safe(lambda: int(m.wind_dir_from.value())) if m.wind_dir_from else None
    vto = _safe(lambda: int(m.wind_dir_to.value())) if m.wind_dir_to else None
    out["wind"] = {
        "direction": wd,
        "speed_kt": ws,
        "gust_kt": wg,
        "variable_from": vfrom,
        "variable_to": vto,
    }

    visi_m = None
    visi_p6sm = False
    if m.vis is not None:
        try:
            visi_m = int(m.vis.value("M"))
        except Exception:  # noqa: BLE001
            visi_m = None
        if "P6SM" in raw or visi_m and visi_m >= 9999:
            visi_p6sm = True
    out["visibility_m"] = visi_m
    out["visibility_p6sm"] = visi_p6sm

    out["temperature_c"] = _safe(lambda: round(m.temp.value("C"), 1)) if m.temp else None
    out["dewpoint_c"] = _safe(lambda: round(m.dewpt.value("C"), 1)) if m.dewpt else None
    out["qnh_hpa"] = _safe(lambda: int(round(m.press.value("HPA")))) if m.press else None

    clouds = []
    ceiling_ft = None
    for layer in m.sky:
        cover = layer[0]
        height = layer[1]
        base_ft = None
        if height is not None:
            try:
                base_ft = int(height.value("FT"))
            except Exception:  # noqa: BLE001
                base_ft = None
        clouds.append({"cover": cover, "base_ft": base_ft})
        if cover in ("BKN", "OVC", "VV") and base_ft is not None:
            if ceiling_ft is None or base_ft < ceiling_ft:
                ceiling_ft = base_ft
    out["clouds"] = clouds
    out["ceiling_ft"] = ceiling_ft

    out["weather"] = [
        " ".join(filter(None, [g for g in (w[0], w[1], w[2], w[3], w[4]) if g])).strip()
        for w in m.weather
    ] if m.weather else []

    out["flight_category"] = flight_category(out["visibility_m"], visi_p6sm, ceiling_ft)
    return out


def flight_category(visi_m: int | None, p6sm: bool, ceiling_ft: int | None) -> str:
    """Compute FAA-style flight category from visibility (meters) and ceiling (feet)."""
    sm = None
    if p6sm:
        sm = 7
    elif visi_m is not None:
        sm = visi_m / 1609.34
    c = ceiling_ft

    if (c is not None and c < 500) or (sm is not None and sm < 1):
        return "LIFR"
    if (c is not None and c < 1000) or (sm is not None and sm < 3):
        return "IFR"
    if (c is not None and c < 3000) or (sm is not None and sm < 5):
        return "MVFR"
    return "VFR"


_TAF_PERIOD_RE = re.compile(
    r"\b(?:FM\d{6}|BECMG\s+\d{4}/\d{4}|TEMPO\s+\d{4}/\d{4}|PROB\d{2}\s+(?:TEMPO\s+)?\d{4}/\d{4})\b"
)


def parse_taf(raw: str) -> dict[str, Any]:
    """Light TAF parser — splits on change groups, keeps the raw periods.

    A full TAF parser is out of scope; the card just displays the periods
    line-by-line, so we only need to break the string at change indicators.
    """
    raw = raw.strip()
    if not raw:
        return {"raw": "", "periods": []}
    matches = list(_TAF_PERIOD_RE.finditer(raw))
    periods: list[str] = []
    if not matches:
        periods.append(raw)
    else:
        prefix_end = matches[0].start()
        periods.append(raw[:prefix_end].strip())
        for i, m in enumerate(matches):
            end = matches[i + 1].start() if i + 1 < len(matches) else len(raw)
            periods.append(raw[m.start():end].strip())
    return {"raw": raw, "periods": [p for p in periods if p]}
