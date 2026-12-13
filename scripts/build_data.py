#!/usr/bin/env python3
"""Tarik data terbuka BMKG -> site/data.json (+ salin index.html ke site/).
Bagian yang tidak punya API (ISPU, FDRS, HTH, dasarian, maritim, SiCASMA) dibaca dari data/manual.json.
Setiap sumber gagal-aman: bila error, data lama dari manual.json tetap dipakai. Sumber data: BMKG."""
import json, shutil, sys, time, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "display-bmkg/1.0 (GitHub Pages)"}
U_CUACA = "https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4="
U_GEMPA = "https://data.bmkg.go.id/DataMKG/TEWS/autogempa.json"
U_FELT = "https://data.bmkg.go.id/DataMKG/TEWS/gempadirasakan.json"
U_NOW = "https://www.bmkg.go.id/alerts/nowcast/id"
URUT = [0, 1, 2, 4, 60, 61, 95]  # makin ke kanan makin parah


def warn(msg):
    print("::warning::" + msg)


def get(url, tries=3):
    err = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa
            err = e
            time.sleep(2 * (i + 1))
    raise err


def kode_cuaca(desc):
    d = (desc or "").lower()
    if "petir" in d: return 95
    if "hujan" in d and ("lebat" in d or "sedang" in d): return 61
    if "hujan" in d: return 60
    if "tebal" in d or "kabut" in d or "asap" in d or "kabur" in d: return 4
    if "cerah berawan" in d: return 1
    if "berawan" in d: return 2
    return 0


def parse_cuaca(js, kota):
    hari = js["data"][0]["cuaca"][0]
    t = [float(x["t"]) for x in hari]
    hu = [float(x["hu"]) for x in hari]
    ws = [float(x["ws"]) for x in hari]
    kode = max((kode_cuaca(x.get("weather_desc")) for x in hari), key=URUT.index)
    return {"kota": kota, "kode": kode, "tmin": round(min(t)), "tmax": round(max(t)),
            "rh": round(sum(hu) / len(hu)), "angin": round(sum(ws) / len(ws))}


def parse_gempa(auto, felt, n):
    a = auto["Infogempa"]["gempa"]
    detail = " · ".join(x for x in [a.get("Tanggal"), a.get("Jam"), "Kedalaman " + a.get("Kedalaman", "-"),
                                    a.get("Dirasakan")] if x)
    g = {"mag": "M " + str(a["Magnitude"]), "lokasi": a["Wilayah"], "detail": detail,
         "tsunami": a.get("Potensi") or "Informasi potensi tsunami tidak tersedia"}
    if felt:
        lst = felt["Infogempa"]["gempa"][:n]
        g["daftar"] = [{"mag": "M " + str(x["Magnitude"]), "lokasi": x["Wilayah"],
                        "jarak": x.get("Kedalaman", "-"), "waktu": x.get("Jam", "")} for x in lst]
    return g


def parse_nowcast(xml_text, kata, maks=6):
    out = []
    for it in ET.fromstring(xml_text).iter("item"):
        judul = (it.findtext("title") or "").strip()
        desk = (it.findtext("description") or "").strip()
        if any(k.lower() in (judul + " " + desk).lower() for k in kata):
            out.append({"wilayah": judul[:60], "info": desk[:110] or judul, "tingkat": "Waspada"})
        if len(out) >= maks:
            break
    return out


def main():
    cfg = json.loads((ROOT / "config.json").read_text("utf-8"))
    data = json.loads((ROOT / "data/manual.json").read_text("utf-8"))

    # --- Cuaca per kota (ganti entri manual dengan nama kota yang sama)
    by = {c["kota"]: c for c in data.get("cuaca", [])}
    for l in cfg["lokasi"]:
        if l["adm4"].startswith("ISI"):
            warn(f"adm4 {l['kota']} belum diisi di config.json")
            continue
        try:
            by[l["kota"]] = parse_cuaca(json.loads(get(U_CUACA + l["adm4"])), l["kota"])
            time.sleep(1)  # batas BMKG 60 permintaan/menit
        except Exception as e:  # noqa
            warn(f"cuaca {l['kota']} gagal: {e}")
    data["cuaca"] = list(by.values())

    # --- Gempa
    try:
        auto = json.loads(get(U_GEMPA))
        try:
            felt = json.loads(get(U_FELT))
        except Exception as e:  # noqa
            warn(f"gempa dirasakan gagal: {e}")
            felt = None
        g = parse_gempa(auto, felt, cfg.get("jumlah_gempa_dirasakan", 5))
        data["gempa"] = {**data.get("gempa", {}), **g}
    except Exception as e:  # noqa
        warn(f"gempa gagal: {e}")

    # --- Peringatan dini (RSS nowcast, disaring kata kunci wilayah)
    try:
        data["peringatan"] = parse_nowcast(get(U_NOW), cfg["kata_kunci_peringatan"])
    except Exception as e:  # noqa
        warn(f"peringatan dini gagal: {e}")

    # --- Teks berjalan
    tk = [f"⚠️ {p['wilayah']}: {p['info']}" for p in data.get("peringatan", [])[:3]]
    tk += [x for x in data.get("ticker", []) if "Sumber" not in x and "Peringatan dini (contoh)" not in x]
    data["ticker"] = tk + ["Sumber data: BMKG (bmkg.go.id)"]

    wita = datetime.now(timezone(timedelta(hours=8)))
    data["_diperbarui"] = wita.strftime("%Y-%m-%d %H:%M WITA")

    site = ROOT / "site"
    site.mkdir(exist_ok=True)
    (site / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
    shutil.copy(ROOT / "index.html", site / "index.html")
    (site / ".nojekyll").write_text("")
    print("OK ->", site / "data.json", data["_diperbarui"])


if __name__ == "__main__":
    main()
    sys.exit(0)
