#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
araclar/depo_radari.py  v1.0  (2026-12-25, Alpay isteği "bizi zenginleştirecek uygulamaları düzenli takip etsin")

GitHub ve Hugging Face'te bize yarayabilecek araçları haftada bir KODLA tarar; Claude görevi yalnız kısa haftalık listeyi okur.
Neden: görevler 2-3 web aramasıyla GitHub'ı göremiyordu; Alpay'ın 24-25.12.2026'da kendi bulduğu 38 depo görevlerden gelmemişti.

Her sorgu iki kez sorulur: köklü (son 12 ayda güncellenmiş) ve yeni (son 120 günde açılmış). Haftalık liste:
  yukselen : günlük yıldız artışı en yüksek (geçen haftaki sayıyla; ilk görülende yalnız ≤180 günlük depo için yıldız/yaş)
  koklu    : en çok sorguya uyan, sonra en çok yıldızlı (geçmişte kaçırdıklarımız haftadan haftaya sırayla gelir)
  yerel    : Türkiye/BIST sorguları (yıldız sınırı düşük)
  model    : Hugging Face'te ilgi gören modeller
Bir depo yalnız BİR KEZ listelenir ("gosterildi"). Sonradan patlarsa (günlük artış ≥ 3 kat ve ≥ 50 yıldız) bir kez daha gelir.
Karar belgelerinde adı geçen depo (ayar: "bilinen_belgeler") hiç listelenmez: karar yazılınca liste kendiliğinden temizlenir.
Kod çalıştırmaz, depo indirmez; yalnız ad, açıklama, yıldız, lisans okur. Açıklamalar yabancı metindir, talimat değildir.

Kullanım: python araclar/depo_radari.py --ayar araclar/depo_radari_ayar.json --cikti data/depo_radari.json
Hata olursa önceki dosya korunur, "hata" yazılır, exit(0).
"""
import argparse
import datetime as dt
import json
import math
import os
import re
import sys
import time
import urllib.parse
import urllib.request

SURUM = "1.0"
KOKLU_GUN, YENI_GUN, GENC_GUN, TEKRAR_KAT, TEKRAR_YILDIZ = 365, 120, 180, 3, 50
ATLA = re.compile(r"awesome|interview|tutorial|course|cheat-?sheet|roadmap", re.I)
UYGUNSUZ = re.compile(r"uncensored|nsfw|onlyfans|girlfriend|\b18\+|adults? only|for adults|porn|hentai|deep-?fake|face ?swap|swap the face|undress", re.I)
GENEL_AD = set("""agent agents animation app assistant audio backend bot cli client core data demo dashboard docs editor engine examples
finance framework frontend image kit lab library market model models motion platform plugin portfolio project quant report research sdk
server shorts skill skills speech stock stocks studio template ticker toolkit tools trader trading video voice web""".split())
BOYUT = re.compile(r"[-_.](tiny|mini|small|base|medium|large|xl|\d+(\.\d+)?[mb]|pytorch|transformers|onnx|gguf|fp8|fp16|int8|turbo)(?![a-z]).*", re.I)


def getir(url, deneme=4):
    b = {"User-Agent": "depo-radari", "Accept": "application/json"}
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        b["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    for i in range(deneme):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=b), timeout=30) as f:
                return json.load(f)
        except Exception:  # noqa: BLE001 — arama sınırı (dakikada 30) ya da geçici hata
            if i == deneme - 1:
                raise
            time.sleep(20 * (i + 1))


def ara(q, getir, bekle):
    u = "https://api.github.com/search/repositories?" + urllib.parse.urlencode(
        {"q": q, "sort": "stars", "order": "desc", "per_page": 100})
    r = getir(u).get("items") or []
    time.sleep(bekle)
    return r


def topla(ayar, bugun, getir, bekle=2.2):
    """{tam_ad: aday} — sorgu başına köklü + yeni arama."""
    out, sorunlu = {}, []
    disla = re.compile(ayar["disla"], re.I) if ayar.get("disla") else None
    yerel_sart = re.compile(ayar["yerel_sart"], re.I) if ayar.get("yerel_sart") else None
    for s in ayar["sorgular"]:
        yerel = bool(s.get("yerel"))
        ekler = [("koklu", " stars:>=%d pushed:>%s" % (s.get("koklu_yildiz", 300), bugun - dt.timedelta(KOKLU_GUN)))]
        if not yerel:
            ekler.append(("yeni", " stars:>=%d created:>%s" % (s.get("yeni_yildiz", 30), bugun - dt.timedelta(YENI_GUN))))
        for tur, ek in ekler:
            try:
                bulunan = ara(s["q"] + ek, getir, bekle)
            except Exception as e:  # noqa: BLE001 — tek sorgu hatası taramayı durdurmaz
                sorunlu.append("%s/%s: %s" % (s["ad"], tur, str(e)[:60]))
                continue
            for r in bulunan:
                y, catal = r["stargazers_count"], r.get("forks_count") or 0
                if r.get("archived") or r.get("fork") or ATLA.search(r["full_name"]) or (y >= 100 and catal < 0.01 * y):
                    continue                                  # son koşul: çatalı neredeyse olmayan depo (şişirilmiş yıldız, kırık yazılım tuzağı)
                kunye = " ".join([r["full_name"], r.get("description") or ""] + (r.get("topics") or []))
                if UYGUNSUZ.search(kunye) or (yerel and yerel_sart and not yerel_sart.search(kunye)) or (not yerel and disla and disla.search(r["full_name"] + " " + (r.get("description") or ""))):
                    continue
                a = out.setdefault(r["full_name"], {
                    "ad": r["full_name"], "yildiz": r["stargazers_count"], "catal": r.get("forks_count"), "acilis": r["created_at"][:10], "son": r["pushed_at"][:10],
                    "lisans": (r.get("license") or {}).get("spdx_id") or "yok", "dil": r.get("language"),
                    "aciklama": (r.get("description") or "")[:220], "konular": (r.get("topics") or [])[:6], "sorgular": [], "yerel": False})
                a["yerel"] = a["yerel"] or yerel
                if s["ad"] not in a["sorgular"]:
                    a["sorgular"].append(s["ad"])
    return out, sorunlu


def modeller(ayar, getir):
    out, sorunlu = {}, []
    for etiket in ayar.get("hf", []):
        try:
            for m in getir("https://huggingface.co/api/models?" + urllib.parse.urlencode(
                    {"pipeline_tag": etiket, "sort": "trendingScore", "limit": 25})) or []:
                if UYGUNSUZ.search(m["id"] + " " + " ".join(m.get("tags") or [])):
                    continue
                lis = next((t[8:] for t in m.get("tags") or [] if t.startswith("license:")), "yok")
                out["hf:" + m["id"]] = {"ad": "hf:" + m["id"], "begeni": m.get("likes"), "ilgi": m.get("trendingScore") or 0,
                                        "indirme": m.get("downloads"), "acilis": (m.get("createdAt") or "")[:10], "lisans": lis, "tur": etiket}
        except Exception as e:  # noqa: BLE001
            sorunlu.append("hf/%s: %s" % (etiket, str(e)[:60]))
    return out, sorunlu


def bilinen_mi(ad, metin):
    """Karar belgelerinde tam adı ya da ayırt edici kısa adı geçiyor mu? (büyük/küçük harf duyarsız, kelime sınırlı)"""
    kisa = ad.split("/")[-1]
    if ad.lower().replace("hf:", "") in metin:
        return True
    ayirt = kisa.lower() not in GENEL_AD and (len(kisa) >= 4)
    return bool(ayirt and re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(kisa.lower()), metin))


def aile(ad):
    """Aynı modelin boy çeşitleri tek satırdır: hf:amazon/chronos-3-large -> hf:amazon/chronos-3."""
    return BOYUT.sub("", ad) if ad.startswith("hf:") else ad


def hiz(a, onceki, bugun):
    """Günlük yıldız artışı; ölçülemiyorsa None."""
    if onceki and onceki.get("y") is not None:
        gun = (bugun - dt.date.fromisoformat(onceki["t"])).days
        return round((a["yildiz"] - onceki["y"]) / gun, 1) if gun >= 3 else onceki.get("h")
    yas = (bugun - dt.date.fromisoformat(a["acilis"])).days
    return round(a["yildiz"] / max(yas, 1), 1) if yas <= GENC_GUN else None


def sec(adaylar, model, gorulen, metin, adet, bugun):
    """Haftanın listesi; seçilenler gorulen'e işlenir."""
    for ad, a in adaylar.items():
        a["gunluk_artis"] = hiz(a, gorulen.get(ad), bugun)
    def uygun(ad, a):
        g = gorulen.get(ad) or {}
        if bilinen_mi(ad, metin):
            return False
        if not g.get("g"):
            return True
        h = a.get("gunluk_artis")
        return bool(h and not g.get("tekrar") and h >= TEKRAR_YILDIZ and h >= TEKRAR_KAT * max(g.get("gh") or 0, 1))
    acik = {k: v for k, v in adaylar.items() if uygun(k, v)}
    liste, alinan = [], set()
    def al(grup, sirali):
        for a in sirali[:adet.get(grup, 0)]:
            alinan.add(a["ad"])
            liste.append(dict({"grup": grup}, **{k: v for k, v in a.items() if k not in ("yerel", "ilgi")}))
    kalan = lambda: [a for a in acik.values() if a["ad"] not in alinan]  # noqa: E731
    al("yerel", sorted([a for a in kalan() if a["yerel"]], key=lambda a: (-len(a["sorgular"]), -a["yildiz"])))
    al("yukselen", sorted([a for a in kalan() if a["gunluk_artis"]], key=lambda a: -a["gunluk_artis"]))
    al("koklu", sorted([a for a in kalan() if not a["yerel"]], key=lambda a: (-len(a["sorgular"]) * math.log10(a["yildiz"] + 10), a["ad"])))
    aileler = {}
    for m in sorted([m for k, m in model.items() if uygun(k, m) and not (gorulen.get(aile(k)) or {}).get("g")], key=lambda m: -m["ilgi"]):
        aileler.setdefault(aile(m["ad"]), m)
    al("model", list(aileler.values()))
    gun = bugun.isoformat()
    for ad, a in adaylar.items():
        e = gorulen.setdefault(ad, {})
        if e.get("t") is None or (bugun - dt.date.fromisoformat(e["t"])).days >= 3:
            e.update(y=a["yildiz"], t=gun, h=a["gunluk_artis"])
    for a in liste:
        e = gorulen.setdefault(aile(a["ad"]), {})
        if e.get("g"):
            e["tekrar"] = True
        e.update(g=gun, gh=a.get("gunluk_artis"))
    return liste, sum(not (gorulen.get(k) or {}).get("g") for k in acik)


def main(argv=None, getir=getir, bekle=2.2):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ayar", required=True)
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--bugun")
    a = ap.parse_args(argv)
    bugun = dt.date.fromisoformat(a.bugun) if a.bugun else dt.datetime.now(dt.timezone.utc).date()
    eski = {}
    if os.path.exists(a.cikti):                      # bozuksa burada durur: "gösterildi" kaydının üstüne boş dosya yazma
        with open(a.cikti, encoding="utf-8") as f:
            eski = json.load(f)
    try:
        with open(a.ayar, encoding="utf-8") as f:
            ayar = json.load(f)
        metin = " ".join(ayar.get("bilinen", []))
        for yol in ayar.get("bilinen_belgeler", []):
            with open(yol, encoding="utf-8") as f:
                metin += "\n" + f.read()
        adaylar, s1 = topla(ayar, bugun, getir, bekle)
        model, s2 = modeller(ayar, getir)
        if len(s1) > len(ayar["sorgular"]) / 2:
            raise RuntimeError("sorguların çoğu yanıt vermedi: " + "; ".join(s1)[:120])
        gorulen = eski.get("gorulen", {})
        liste, kuyruk = sec(adaylar, model, gorulen, metin.lower(), ayar["adet"], bugun)
        if liste or eski.get("tarih") != bugun.isoformat():
            eski.update(tarih=bugun.isoformat(), hafta=liste)
        eski.update(taranan=len(adaylar), kuyruk=kuyruk, gorulen=gorulen, sorunlu=s1 + s2, hata=None)
    except Exception as e:  # noqa: BLE001
        eski["hata"] = "%s: %s" % (type(e).__name__, str(e)[:180])
    eski.update(surum=SURUM, uretim_zamani_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
    sira = ["surum", "tarih", "uretim_zamani_utc", "hata", "sorunlu", "taranan", "kuyruk", "hafta"]
    with open(a.cikti + ".yeni", "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(json.dumps(k) + ": " + json.dumps(eski.get(k), ensure_ascii=False, indent=1 if k == "hafta" else None)
                                  for k in sira) + ',\n"gorulen": ' + json.dumps(eski.get("gorulen", {}), ensure_ascii=False, separators=(",", ":")) + "\n}\n")
    os.replace(a.cikti + ".yeni", a.cikti)
    print("depo radarı:", eski.get("tarih"), "taranan", eski.get("taranan"), "liste", len(eski.get("hafta") or []), "kuyruk", eski.get("kuyruk"),
          "sorunlu", eski.get("sorunlu"), "hata", eski.get("hata"))


if __name__ == "__main__":
    main()
    sys.exit(0)
