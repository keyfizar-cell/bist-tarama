#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""x_ayna.py v1.0 (24.12.2026, Alpay'ın X hesap listesi)

X'te takip edilmek istenen hesapların ÜCRETSİZ ve hesapsız okunabilen aynasından (herkese açık Telegram kanalı önizlemesi,
t.me/s/<kanal>) son yazıları okur → data/x_ayna.json. X'in kendisi okunmaz (hesapsız akış kapalı: 429; ücretli API kullanılmaz).
Liste: x_takip.json. Yeni ayna bulununca yalnız o hesabın "telegram" alanı doldurulur; kod değişmez.
Yalnız standart kütüphane. Her durumda JSON yazar, exit(0). Yatırım tavsiyesi değildir.
"""
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.request

SURUM = "1.0"
LISTE, CIKTI, LATEST = "x_takip.json", os.path.join("data", "x_ayna.json"), os.path.join("data", "latest.json")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
METIN_SINIR = 600


def temizle(h):
    h = re.sub(r"<br\s*/?>", "\n", h)
    return re.sub(r"[ \t]+", " ", html.unescape(re.sub(r"<[^>]+>", "", h))).strip()


def mesajlar(sayfa, kanal):
    """t.me/s sayfası → [{"zaman", "metin", "url"}] (metni olmayan görsel/iletim atlanır; en yeni önce)."""
    out = []
    for blok in sayfa.split("tgme_widget_message_wrap")[1:]:
        post = re.search(r'data-post="([^"]+)"', blok)
        metin = re.search(r'class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', blok, re.S)
        zaman = re.search(r'<time[^>]+datetime="([^"]+)"', blok)
        if post and metin and zaman and post.group(1).lower().startswith(kanal.lower() + "/") and temizle(metin.group(1)):
            out.append({"zaman": zaman.group(1), "metin": temizle(metin.group(1))[:METIN_SINIR], "url": "https://t.me/" + post.group(1)})
    return sorted(out, key=lambda m: m["zaman"], reverse=True)


def yeni_olanlar(ms, simdi, gun):
    return [m for m in ms if dt.datetime.fromisoformat(m["zaman"]) >= simdi - dt.timedelta(days=gun)]


def kodlari_bul(metin, kodlar):
    """Metinde #KOD ya da $KOD biçiminde geçen BIST kodları (düz kelime sayılmaz: yanlış eşleşme olmasın)."""
    return sorted({k for k in re.findall(r"[#$]([A-ZÇĞİÖŞÜ0-9]{4,6})\b", metin) if k in kodlar})


def getir(kanal):
    istek = urllib.request.Request("https://t.me/s/" + kanal, headers={"User-Agent": UA, "Accept-Language": "tr"})
    with urllib.request.urlopen(istek, timeout=25) as r:
        return r.read().decode("utf-8", "replace")


def yukle(yol, yoksa):
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return yoksa


def main():
    simdi = dt.datetime.now(dt.timezone.utc)
    cikti = {"surum": SURUM, "uretim_zamani_utc": simdi.isoformat(), "hesaplar": {}, "hata": None}
    try:
        ayar = yukle(LISTE, {})
        kodlar = {h.get("kod") for h in yukle(LATEST, {}).get("tum_hisseler") or []}
        for h in ayar.get("hesaplar", []):
            if not h.get("telegram"):
                continue
            kayit = {"ad": h.get("ad") or h["x"], "kaynak": "https://t.me/" + h["telegram"], "yazilar": [], "hata": None}
            try:
                ms = mesajlar(getir(h["telegram"]), h["telegram"])
                kayit["son_yazi"] = ms[0]["zaman"] if ms else None
                kayit["yazilar"] = [dict(m, hisseler=kodlari_bul(m["metin"], kodlar))
                                    for m in yeni_olanlar(ms, simdi, ayar.get("gun_penceresi", 3))]
                if not ms:
                    kayit["hata"] = "yazı okunamadı (kanal kapalı ya da sayfa yapısı değişti)"
            except Exception as e:  # noqa: BLE001 — bir kanal diğerlerini durdurmaz
                kayit["hata"] = "%s: %s" % (type(e).__name__, str(e)[:120])
            cikti["hesaplar"][h["x"]] = kayit
    except Exception as e:  # noqa: BLE001
        cikti["hata"] = "%s: %s" % (type(e).__name__, str(e)[:200])
    os.makedirs("data", exist_ok=True)
    with open(CIKTI, "w", encoding="utf-8") as f:
        json.dump(cikti, f, ensure_ascii=False, indent=1)
    for x, k in cikti["hesaplar"].items():
        print("@%s: %d yeni yazı, son %s%s" % (x, len(k["yazilar"]), k.get("son_yazi"), " · HATA " + k["hata"] if k["hata"] else ""))
    sys.exit(0)


if __name__ == "__main__":
    main()
