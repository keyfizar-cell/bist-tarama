#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KAP bildirim toplayıcı — keyfizar-cell/bist-tarama  (v3.7)

v3.7 (2026-12-25): PDF indirilemezse (24.12'de 31 şirket: hız sınırı, "urllib 429") aynı bildirim KAP'ın ekranda gösterdiği
  gövdeden okunur (attachment-detail, JSON içinde HTML; Word'den önce). Fikir pykap'tan (MIT, cemsinano/pykap); kitaplık
  kurulmadı. Sınama 25.12: okunabilen 40 belgede lot ve tutar birebir aynı; indirilemeyen 31 belgenin 31'i geldi, işlem
  tablosu olan 23'ün 22'sinden lot çıktı. PDF çalıştığı sürece sonuç değişmez.
v3.6 (2026-12-07): geri alım OKUNABİLİRLİĞİ (07.12 ölçümü: 180 şirketin 58'i ok, 41 satir_yok,
  81 indirilemedi). (1) satır deseni: 5. sayı (önceden elde tutulan) ARTIK İSTEĞE BAĞLI ve fiyat
  tamsayı olabilir (GARAN/Ak tarzı "GARAN, TRAGARAN91N1 02.12.2026 187.500 0,00446 139,96 -"
  satırları satir_yok veriyordu); (2) şirket beyanı: "geri alınan payların toplam nominal değeri N ...
  sermayesine oranı %x" ve "toplam adedi N paya ... %x seviyesine ulaşmıştır" kalıpları eklendi,
  oran cümlesi lot cümlesinden hemen sonraki ilk orandır (günlük orana kapılmaz); (3) indirilemedi
  için bir kez yeniden deneme + 'detay_hata' (http durum/istisna) tanısı; (4) önceki çalışmada
  sirket_beyani olan ama bu çalışmada okunamayan şirketin değeri 'sirket_beyani_eski' etiketiyle
  KORUNUR (BLUME örneği; bültene YAZILMAZ — yalnız sirket_beyani yazılır).
v3.5 (2026-11-20): gizlilik — portföy listesi koddan çıktı (Secret da yok; öncelik yalnız BIST30);
kap.json piyasa geneli (bildirimi olan tüm kodlar), geri_alim.json'da portfoyde/portfoy_ozet yok,
belge detayı tüm geri alım şirketleri için (MAX_DETAY 400).

v3.4 (2026-11-06): geri alım KÜMÜLATİF düzeltmesi (gerçek KAP belgeleriyle teşhis):
  (1) Detay için yalnız "işlem" sınıfı değil, şirketin TÜM geri alım bildirimleri
      (en yeni → eski) denenir. v3.3'te CANTE'nin 01.10 belgesi (ilk işlemi de içeren
      güncelleme bildirimi) atlanıp 30.09 belgesi okunuyordu → 18.015.001 (doğrusu 25.000.000).
  (2) ŞİRKET BEYANI öncelikli: "Ek Açıklamalar"daki "toplam ... X adet olmuş / X adede
      ulaşmış" ve "toplam/bu payların ... sermayeye oranı %Y olmuştur" ifadeleri okunur
      (TRALT 22.10: 160.125.000 / %5,00 — önceki programın 75 mn payı dahil; tablo yalnız
      bu programı (85.125.000) verir). Yeni alanlar: kumulatif_kaynak
      ("sirket_beyani" | "tablo_program"), program_kumulatif_lot, detay_bildirim_tarih,
      detay_zincir_tutarli (tablonun "daha önce" sütunu satır satır tutarlı mı).
  Bülten kuralı: kümülatif rakam YALNIZ kumulatif_kaynak="sirket_beyani" ise yazılır.

v3.3: v3.2 ayrıştırıcısı 4 kapsam-içi (portföy+BIST30) geri-alım şirketinden 3'ünü
çözdü; KRDMD çözülemedi. v3.3 yalnızca TANI ekler (ayrıştırma mantığı aynı):
geri_alim.json'a "detay_ornek_basarisiz" (parse edilemeyen ilk kapsam-içi belgenin
metni) + her kapsam-içi şirkete "detay_durum" (ok/satir_yok/indirilemedi). Böylece
KRDMD'nin KAP tablo düzeni görülüp ayrıştırıcı kesinleştirilebilir.

İKİ ÇIKTI, HER İKİSİ DE BAĞIMSIZ VE AYRI DOSYA:
  (1) data/kap.json       — v3.5: piyasa geneli, bildirimi olan tüm kodlar için son N günün
                            KAP bildirimleri. Mantık/biçim DEĞİŞTİRİLMEDİ.
  (2) data/geri_alim.json — 01.09.2026'dan bugüne piyasa genelindeki TÜM
                            "Pay Geri Alım" bildirimlerini şirket bazında özetler.

v3.1 YENİLİĞİ — LOT/TUTAR İÇİN İKİNCİ YOL (Tier-2 yeniden yazıldı):
  v3.0'da Tier-2, bildirimin Angular (SPA) sayfasını get_html ile çekip regex
  deniyordu — güvenilmezdi. v3.1 bunun yerine KAP'ın KENDİ BELGE DIŞA-AKTARMA
  uçlarını kullanır (ücretsiz, giriş/anahtar yok):
     PDF :  https://www.kap.org.tr/tr/api/BildirimPdf/{index}
     Word:  https://www.kap.org.tr/tr/api/notification/export/word/{index}
  Bunlar bildirimin GERÇEK BELGESİDİR; "Pay Geri Alım İşlemleri" tablosunu
  (tarih, nominal/lot, fiyat aralığı, işlem tutarı, sermayeye oran) içerir.
  Belge indirilir, önce TABLO olarak (pdfplumber / python-docx), olmazsa düz
  METİN anahtar-kelimesiyle ayrıştırılır. Varsayılan: PDF dene, olmazsa Word.

  ⚠️ Bu uçlar binary döndürür; kap.org.tr buluttan/WebFetch'ten 403 verdiği için
  ayrıştırma YALNIZ GitHub Actions'ta (tam internet) doğrulanır. İlk çalışmada
  geri_alim.json'daki "detay_ornek" alanına ilk belgenin METNİ yazılır → gerçek
  KAP düzenini görüp (gerekirse) ayrıştırmayı kesinleştiririz.

GÜVENLİK TASARIMI:
  • ANA taramadan (tarama.py) TAMAMEN BAĞIMSIZDIR, onu ETKİLEMEZ.
  • İki faz da KENDİ try/except'inde; HER İKİ dosya HER DURUMDA yazılır; betik
    DAİMA sıfır çıkışla (sys.exit(0)) biter → bağlı iş akışını ASLA düşürmez.
  • Tier-2 kapatılabilir (DETAY_DENE=False) ve kibar/sınırlıdır (MAX_DETAY).
"""
from __future__ import annotations

import io
import json
import os
import re
import sys
import time
import traceback
import urllib.request
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser

# ───────────────────────── AYARLAR (düzenlenebilir) ─────────────────────────
# Portföy kodları repoda tutulmaz (repo herkese açık). Çıktılar piyasa genelidir; portföy süzmesi görevde.

# BIST30 — YAKLAŞIK, düzenlenebilir; güncel endeks bileşimini teyit et.
BIST30: list[str] = [
    "AKBNK", "AKSEN", "ALARK", "ASELS", "ASTOR", "BIMAS", "EKGYO", "ENKAI",
    "EREGL", "FROTO", "GARAN", "GUBRF", "HEKTS", "ISCTR", "KCHOL", "KONTR",
    "KRDMD", "OYAKC", "PETKM", "PGSUS", "SAHOL", "SASA", "SISE", "TCELL",
    "THYAO", "TOASO", "TRALT", "TUPRS", "VAKBN", "YKBNK",
]

# ── kap.json fazı (v2 ile aynı) ──
GUN_PENCERESI = 4
KOD_BASI_LIMIT = 20
CIKTI = "data/kap.json"

# ── geri_alim.json fazı ──
GERI_ALIM_BASLANGIC = "2026-09-01"
GERI_ALIM_CIKTI = "data/geri_alim.json"
CHUNK_GUN = 7
SORGU_SINIRI = 1990                # KAP bir sorguda en çok 2000 satır verir, fazlasını (en eskileri) SESSİZCE atar
TEDBIR_CIKTI = "data/tedbir.json"
OKUMA_SURUM = 2                   # belge okuma kuralı değişince artır: eski çalışmadan taşınan sonuçlar yeniden okunur
TEDBIR_GUN = 35                   # VBTS tedbirleri en çok ~1 ay sürer
TEDBIR_BELGE, KAR_PAYI_BELGE = 70, 20   # çalışma başına belge (KAP hız sınırı); kalanlar sonraki çalışmada
GA_BILDIRIM_LIMIT = 60

# ── Tier-2 (lot/tutar ikinci yol: KAP belge dışa-aktarma) ──
DETAY_DENE = True                 # kapatmak için False
DETAY_KAPSAM = "tumu"             # "tumu" | "yok"
DETAY_FORMAT = "pdf_sonra_word"   # "pdf_sonra_word" | "pdf" | "word"
MAX_DETAY = 400                   # en fazla kaç belge indirilsin (~175 şirket; kibar bekleme ile ~10 dk)
GA_DETAY_DENEME = 3               # şirket başına en güncelden kaç bildirim denensin (parse olana dek)
DETAY_ORNEK_KAYDET = True         # ilk belgenin metnini (4000 krktr) tanı için kaydet
BELGE_TIMEOUT = 25
BELGE_BEKLE = 0.3                 # belgeler arası kibar bekleme (sn)

TIMEOUT = 30.0
GERI_ALIM_ANAHTAR = ("geri al",)

BASE_KAP = "https://www.kap.org.tr"
PDF_URL = BASE_KAP + "/tr/api/BildirimPdf/{}"
WORD_URL = BASE_KAP + "/tr/api/notification/export/word/{}"
HTML_URL = BASE_KAP + "/tr/api/notification/attachment-detail/{}"   # v3.7: bildirimin ekrandaki gövdesi
BELGE_BASLIK = {
    "User-Agent": ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/123.0 Safari/537.36"),
    "Referer": BASE_KAP + "/tr/bildirim-sorgu",
    "Accept": ("application/pdf,application/vnd.openxmlformats-officedocument."
               "wordprocessingml.document,*/*"),
}
# ─────────────────────────────────────────────────────────────────────────────


def _tr_lower(s: str) -> str:
    return (s or "").replace("I", "ı").replace("İ", "i").lower()


_SAYI = r"[0-9][0-9\.]*(?:,[0-9]+)?"


def _tr_sayi(s):
    """ '1.234.567,89' → 1234567.89. Tarih/aralık/yıl gibi değerler None."""
    if s is None:
        return None
    s = str(s).strip()
    if not s:
        return None
    # tam hücre tek bir TR sayı mı? (tarih '13.10.2026' ve aralık '41,2-41,5' hariç)
    m = re.fullmatch(r"%?\s*([0-9][0-9\.]*(?:,[0-9]+)?)\s*%?", s)
    if not m:
        return None
    ham = m.group(1)
    # Yalnızca gerçek gg.aa.yyyy tarihi reddet (binlik ayraçlı 4.120.000'ı DEĞİL).
    if re.fullmatch(r"\d{1,2}\.\d{1,2}\.\d{4}", ham):
        return None
    try:
        return float(ham.replace(".", "").replace(",", "."))
    except ValueError:
        return None


def _satir_son_sayi(satir: str):
    sayilar = re.findall(_SAYI, satir)
    for s in reversed(sayilar):
        v = _tr_sayi(s)
        if v is not None and not (2020 <= v <= 2035 and "," not in s):  # yıl değilse
            return v
    return None


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  FAZ 1 — kap.json  (v2 ile BİREBİR AYNI; dokunulmadı)                      ║
# ╚══════════════════════════════════════════════════════════════════════════╝
def _kap_yaz(cikti: dict) -> None:
    os.makedirs("data", exist_ok=True)
    with open(CIKTI, "w", encoding="utf-8") as f:
        json.dump(cikti, f, ensure_ascii=False, indent=2)
    print(
        "data/kap.json yazıldı: "
        f"{cikti.get('bildirimli_kod_sayisi', '?')}/{cikti.get('hisse_sayisi', '?')} kodda bildirim "
        f"(piyasa satırı: {cikti.get('toplam_piyasa_satiri', '?')})"
    )


def _kayit(d) -> dict:
    pz = getattr(d, "publish_datetime", None)
    return {
        "no": getattr(d, "index", None),
        "zaman": pz.isoformat() if pz else None,
        "tur": getattr(d, "disclosure_type", None) or None,
        "konu": getattr(d, "subject", None) or None,
        "ozet": (getattr(d, "summary", None) or None),
        "sirket": getattr(d, "company_name", None) or None,
        "kodlar": getattr(d, "stock_codes", None) or None,
        "gecikmeli": bool(getattr(d, "is_late", False)),
        "duzeltme": bool(getattr(d, "is_corrective", False)),
        "ek_var": bool(getattr(d, "has_attachment", False)),
        "url": getattr(d, "url", None),
    }


def _kap_sorgu(post, bas: date, son: date, notlar: list) -> list:
    """[bas, son] aralığının TÜM satırları: sınıra dayanan aralık ikiye bölünür (v3.8). post(bas, son) -> satırlar."""
    rows = post(bas, son)
    if len(rows) < SORGU_SINIRI:
        return rows
    if bas >= son:
        notlar.append(f"{bas}: tek günde {len(rows)} satır — KAP sınırı, günün en eski bildirimleri eksik olabilir")
        return rows
    orta = bas + (son - bas) // 2
    return _kap_sorgu(post, bas, orta, notlar) + _kap_sorgu(post, orta + timedelta(days=1), son, notlar)


def _kar_payi_coz(metin: str) -> str | None:
    """Kâr payı bildirimi metni -> "brüt 1,25 TL/pay (net 1,06) · hak kullanım 28.12.2026" ya da None (tahmin yok)."""
    satirlar = metin.split("\n")
    odeme = r"(Peşin|\d+\s*\.?\s*Taksit)"
    ham, gun, grup, gormuyor = [], [], "", False
    for s in satirlar:                                  # grup adı ödeme satırından önceki satırlara bölünebilir
        m = re.search(odeme + r"\s+(\d[\d.]*,\d+)((?:\s+\d[\d.]*(?:,\d+)?)*)\s*$", s.strip())
        if not m:
            grup += " " + s
            continue
        grup += " " + s[:s.index(m.group(1))]
        if "Grubu" in grup or "İşlem" in grup:          # yeni pay grubu; değilse aynı grubun sonraki taksiti
            gormuyor = re.search(r"İşlem\s+Görmüyor", grup) is not None
        diger = m.group(3).split()
        ham.append((gormuyor, m.group(1), m.group(2), diger[2] if len(diger) >= 4 else None))
        grup = ""
    para = []
    for _, t, b, n in sorted(ham, key=lambda x: x[0]):  # borsada işlem gören grup önce
        if t not in [p[0] for p in para]:
            para.append((t, b, n))
    for s in satirlar:
        m = re.search(odeme + r"\s+(\d{2}\.\d{2}\.\d{4})(?:\s+(\d{2}\.\d{2}\.\d{4}))?", s)
        if m and m.group(1) not in [g[0] for g in gun]:
            gun.append((m.group(1), m.group(3) or m.group(2)))
    kisa = lambda x: x.rstrip("0").rstrip(",") if "," in x else x      # noqa: E731
    para = [p for p in para if _tr_sayi(p[1])]
    parca = []
    if para:
        metinler = [f"brüt {kisa(b)} TL/pay" + (f" (net {kisa(n)})" if n else "") for _, b, n in para]
        parca.append(f"{len(para)} taksit, her biri {metinler[0]}" if len(para) > 1 and len(set(metinler)) == 1 else " + ".join(metinler[:4]))
    if gun and para:
        parca.append("hak kullanım " + ", ".join(t for _, t in gun[:4]))
    if not parca and re.search(r"Nakit Kar Payı Ödeme Şekli\s+Ödenmeyecek", metin):   # "Pay Biçiminde Ödeme Ödenmeyecek" ayrı satırdır
        return "nakit kâr payı ödenmeyecek"
    return " · ".join(parca) or None


def _kar_payi_ekle(cikti: dict, http) -> None:
    """Kâr payı bildirimlerinin özetine tutar ve tarih ekler (öneri 2026-H47-2). Okunmuş olanlar önceki dosyadan gelir."""
    try:
        with open(CIKTI, encoding="utf-8") as f:
            j = json.load(f)
            eski = {x["no"]: x["ek_bilgi"] for v in j["kodlar"].values() for x in v if x.get("ek_bilgi")} if j.get("okuma") == OKUMA_SURUM else {}
    except Exception:
        eski = {}
    okunan: dict = {}
    cikti["okuma"] = OKUMA_SURUM
    for v in cikti["kodlar"].values():
        for x in v:
            if "Kar Payı" not in (x.get("konu") or "") or x.get("no") is None:
                continue
            no = x["no"]
            if no not in okunan:
                if no in eski:
                    okunan[no] = eski[no]
                elif len([k for k in okunan if k not in eski]) >= KAR_PAYI_BELGE:
                    continue
                else:
                    metin, _ = _detay_getir(no, http)
                    time.sleep(BELGE_BEKLE)
                    okunan[no] = _kar_payi_coz(metin) if metin else None
                    if metin and (okunan[no] is None or "kar_payi_ornek" not in cikti):   # tanı: tercihen okunamayan belge
                        cikti["kar_payi_ornek"] = {"no": no, "sonuc": okunan[no], "metin": metin[:3500]}
            if okunan.get(no):
                x["ek_bilgi"] = okunan[no]
                x["ozet"] = ((x.get("ozet") or "").rstrip() + " — " + okunan[no]).lstrip(" —")


def _kap_fazi() -> None:
    bugun = date.today()
    baslangic = bugun - timedelta(days=GUN_PENCERESI)

    cikti: dict = {
        "uretim_zamani_utc": datetime.now(timezone.utc).isoformat(),
        "tarih": bugun.isoformat(),
        "gun_penceresi_gun": GUN_PENCERESI,
        "baslangic": baslangic.isoformat(),
        "kaynak": "KAP (kap-client, piyasa-geneli sorgu; bildirimi olan TÜM kodlar)",
        "kodlar": {},
        "notlar": [],
    }

    try:
        from kap_client._client import KapHttpClient
        from kap_client._endpoints import (
            MemberDisclosureQueryBody,
            MEMBER_DISCLOSURE_QUERY_URL,
            DisclosureRow,
        )
        from kap_client import Disclosure
    except Exception as e:
        cikti["notlar"].append(f"kap-client import edilemedi: {e!r}")
        cikti["hisse_sayisi"] = 0
        cikti["bildirimli_kod_sayisi"] = 0
        cikti["toplam_piyasa_satiri"] = 0
        _kap_yaz(cikti)
        return

    toplam = 0
    try:
        with KapHttpClient(timeout=TIMEOUT) as http:
            rows = _kap_sorgu(lambda b, s: http.post(MEMBER_DISCLOSURE_QUERY_URL, MemberDisclosureQueryBody(
                fromDate=b.isoformat(), toDate=s.isoformat(), mkkMemberOidList=[])), baslangic, bugun, cikti["notlar"])
            toplam = len(rows)
            for raw in rows:
                try:
                    d = Disclosure.from_row(DisclosureRow.model_validate(raw))
                except Exception:
                    continue
                kodlar = [c.strip().upper() for c in (d.stock_codes or "").split(",") if c.strip()]
                for kod in kodlar:
                    cikti["kodlar"].setdefault(kod, []).append(_kayit(d))
            for kod, lst in cikti["kodlar"].items():
                lst.sort(key=lambda x: (x.get("zaman") or ""), reverse=True)
                cikti["kodlar"][kod] = lst[:KOD_BASI_LIMIT]
            try:
                _kar_payi_ekle(cikti, http)
            except Exception as e:  # ek bilgi ana listeyi bozmaz
                cikti["notlar"].append(f"kâr payı içeriği: {e!r}"[:200])
    except Exception as e:
        cikti["notlar"].append(
            f"KAP sorgu hatası: {e!r} :: {traceback.format_exc(limit=2)}"
        )

    cikti["toplam_piyasa_satiri"] = toplam
    if toplam == 0:
        cikti["notlar"].append(
            "Piyasa-geneli sorgu 0 satır döndü — tarih aralığı/endpoint kontrol edilmeli."
        )
    cikti["hisse_sayisi"] = len(cikti["kodlar"])
    cikti["bildirimli_kod_sayisi"] = sum(1 for v in cikti["kodlar"].values() if v)
    _kap_yaz(cikti)


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  FAZ 2 — geri_alim.json                                                   ║
# ╚══════════════════════════════════════════════════════════════════════════╝
def _ga_yaz(cikti: dict) -> None:
    os.makedirs("data", exist_ok=True)
    with open(GERI_ALIM_CIKTI, "w", encoding="utf-8") as f:
        json.dump(cikti, f, ensure_ascii=False, indent=2)
    print(
        "data/geri_alim.json yazıldı: "
        f"{cikti.get('sirket_sayisi', '?')} şirkette geri alım, "
        f"{cikti.get('geri_alim_bildirim_sayisi', '?')} bildirim "
        f"(detay: {cikti.get('detay_denendi')}, belge başarı: {cikti.get('detay_basari_sayisi', 0)})"
    )


def _gunluk_islem_mi(konu: str, ozet: str) -> bool:
    blob = f"{konu or ''} {ozet or ''}"
    return bool(re.search(r"\d{1,2}\.\d{2}\.\d{4}\s*Tarihli\s*Pay\s*Geri\s*Al", blob, re.IGNORECASE))


def _program_mi(konu: str, ozet: str) -> bool:
    b = _tr_lower(f"{konu or ''} {ozet or ''}")
    return ("program" in b) or ("geri alım karar" in b) or ("geri alim karar" in b) \
        or ("çerçevesinde" in b and "geri al" in b)


# ── belge ayrıştırma (SAF; ağ yok → gerçek KAP metniyle test edilebilir) ──
# KAP "Geri Alım İşlemlerinin Detayları" tablosu (PDF metin çıktısında) satır biçimi:
#   <işlem tarihi> <nominal/lot TL> <sermayeye oranı %> <işlem fiyatı TL/adet>
#   <program çerçevesinde DAHA ÖNCE geri alınan nominal TL> <imtiyaz>
# ör:  03.07.2026 4.120.000 0,12865 48,81 0 -
# ÖNEMLİ: Tabloda "işlem tutarı (TL)" sütunu YOKTUR → tutar = Σ(nominal × fiyat).
#   Her bildirim programın TÜM geçmişini taşır → şirket başına YALNIZ en güncel
#   bildirim ayrıştırılır (bildirimler arası TOPLAMA YAPILMAZ, çifte sayım olur).
#   Kümülatif lot = son satırın "daha önce" + son satırın nominali (kısmi tabloda
#   bile doğru). Sermaye = nominal ÷ (oran/100); kümülatif oran = 100×küm_lot/sermaye.
_SATIR_DESEN = re.compile(
    r"(\d{2}\.\d{2}\.\d{4})\s+([\d.]+(?:,\d+)?)\s+(\d+,\d+)\s+([\d.]+(?:,\d+)?)"
    r"(?:[ \t]+(?!\d{2}\.\d{2}\.\d{4})([\d.]+(?:,\d+)?)(?![\d.,]*\d))?"
)


def _buyback_detay_parse(metin: str) -> dict:
    """Tek bir geri-alım bildiriminin METNİNDEN kümülatif lot/tutar/sermaye oranı.
    -> {lot, tutar, sermaye_orani, satir, azami_pay, ayrilan_fon} ; satır yoksa lot=None."""
    out = {"lot": None, "tutar": None, "sermaye_orani": None, "satir": 0,
           "azami_pay": None, "ayrilan_fon": None}
    if not metin:
        return out
    satirlar = []  # (nominal, oran, fiyat, daha_once)
    for m in _SATIR_DESEN.finditer(metin):
        nom = _tr_sayi(m.group(2)); oran = _tr_sayi(m.group(3))
        fiyat = _tr_sayi(m.group(4)); daha = _tr_sayi(m.group(5)) if m.group(5) else None
        if nom is None:
            continue
        satirlar.append((nom, oran, fiyat, daha))
    if not satirlar:
        return out
    out["satir"] = len(satirlar)
    # tutar = Σ(nominal×fiyat) (gösterilen satırlar)
    tutar = sum(n * f for (n, o, f, d) in satirlar if f is not None)
    out["tutar"] = round(tutar, 2) if tutar else None
    # kümülatif lot = son satırın (daha_önce + nominal); yoksa Σ nominal
    son = satirlar[-1]
    if son[3] is not None:
        out["lot"] = round(son[3] + son[0], 2)
    else:
        out["lot"] = round(sum(n for (n, o, f, d) in satirlar), 2)
    # sermaye = nominal ÷ (oran/100) ilk geçerli satırdan → kümülatif oran
    sermaye = None
    for (n, o, f, d) in satirlar:
        if o and o > 0 and n:
            sermaye = n / (o / 100.0)
            break
    if sermaye and sermaye > 0:
        out["sermaye_orani"] = round(100.0 * out["lot"] / sermaye, 5)
    else:
        toplam_oran = sum(o for (n, o, f, d) in satirlar if o)
        out["sermaye_orani"] = round(toplam_oran, 5) if toplam_oran else None
    # program meta (en iyi çaba): azami pay / ayrılan fon (etiket sonrası ilk büyük sayı)
    def _meta(anahtar):
        i = _tr_lower(metin).find(anahtar)
        if i < 0:
            return None
        for s in re.findall(_SAYI, metin[i:i + 160]):
            v = _tr_sayi(s)
            if v and v >= 1000:
                return v
        return None
    out["azami_pay"] = _meta("azami pay")
    out["ayrilan_fon"] = _meta("ayrılan fon")
    # zincir: daha_once[i] == daha_once[i-1] + nominal[i-1] (satır atlanmadı mı?)
    zincir = True
    for i in range(1, len(satirlar)):
        onceki_n, _, _, onceki_d = satirlar[i - 1]
        d = satirlar[i][3]
        if d is None or onceki_d is None or abs((onceki_d + onceki_n) - d) > 0.5:
            zincir = False
            break
    out["zincir_tutarli"] = zincir
    out.update(_beyan_kumulatif(metin))
    return out


_BEYAN_LOT = [
    re.compile(r"toplam(?:ı| pay adedi)?\s+([0-9]{1,3}(?:\.[0-9]{3})+(?:,[0-9]+)?|[0-9]+)\s+(?:adet|adede|TL nominal)[^.]{0,40}?(?:olmuş|ulaş)", re.I),
]
_BEYAN_LOT2 = re.compile(
    r"geri alınan\s+(?:payların\s+)?toplam\s+(?:nominal\s+değeri|pay\s+adedi|adedi|nominal\s+tutarı)"
    r"\s+([0-9]{1,3}(?:\.[0-9]{3})+(?:,[0-9]+)?|[0-9]+)", re.I)
_ORAN2 = re.compile(r"sermaye(?:sine|ye)?\s+oranı\s*%\s*([0-9]+(?:[.,][0-9]+)?)", re.I)
_BEYAN_ORAN = re.compile(
    r"(?:toplam[^.%]{0,80}?|bu payların[^.%]{0,40}?)sermaye(?:sine|ye)?\s+oranı\s*%\s*([0-9]+(?:[.,][0-9]+)?)\s*(?:olmuş|'?[dt][ıi]r)",
    re.I)


def _oran_sayi(s):
    s = s.strip()
    if "," in s:
        return float(s.replace(".", "").replace(",", "."))
    return float(s)  # "%0.25" gibi noktalı ondalık


def _beyan_kumulatif(metin: str) -> dict:
    """Şirketin Ek Açıklamalar'da AÇIKÇA yazdığı toplam pay / sermaye oranı (yoksa None)."""
    out = {"beyan_lot": None, "beyan_oran": None}
    if not metin:
        return out
    duz = re.sub(r"\s+", " ", metin)
    for desen in _BEYAN_LOT:
        bul = desen.findall(duz)
        if bul:
            v = _tr_sayi(bul[-1])
            if v and v > 0:
                out["beyan_lot"] = v
    # v3.6: ikinci kalıp (yalnız birincil bulamadıysa); oran = lot cümlesinden SONRAKI ilk oran
    konum = None
    if out["beyan_lot"] is None:
        bul2 = list(_BEYAN_LOT2.finditer(duz))
        if bul2:
            v = _tr_sayi(bul2[-1].group(1))
            if v and v > 0:
                out["beyan_lot"] = v
                konum = bul2[-1].end()
    m = _BEYAN_ORAN.findall(duz)
    if m:
        try:
            out["beyan_oran"] = round(_oran_sayi(m[-1]), 5)
        except ValueError:
            pass
    elif konum is not None:
        o = _ORAN2.search(duz, konum, konum + 260)
        if o:
            try:
                out["beyan_oran"] = round(_oran_sayi(o.group(1)), 5)
            except ValueError:
                pass
    return out


# ── belge indirme + çıkarma (ağ; try/except'le sarılı) ──
_SON_HATA = [""]  # v3.6: son belge indirme hatası (tanı)


def _belge_indir(url: str, http=None) -> bytes | None:
    """Önce kap-client'ın CANLI httpx oturumunu (çerez/başlık hazır) dener —
    Actions'ta KAP'a erişme şansı en yüksek olan budur; olmazsa urllib'e düşer."""
    # 1) kap-client httpx oturumu (byCriteria POST'larından sonra çerezli)
    cli = getattr(http, "_client", None) if http is not None else None
    if cli is not None:
        try:
            resp = cli.get(url, headers=BELGE_BASLIK, timeout=BELGE_TIMEOUT)
            if getattr(resp, "status_code", None) == 200:
                return resp.content
            _SON_HATA[0] = f"httpx {getattr(resp, 'status_code', '?')}"
        except Exception as e:
            _SON_HATA[0] = f"httpx {type(e).__name__}"
    # 2) urllib yedeği
    try:
        req = urllib.request.Request(url, headers=BELGE_BASLIK)
        with urllib.request.urlopen(req, timeout=BELGE_TIMEOUT) as r:
            if getattr(r, "status", 200) not in (200, None):
                _SON_HATA[0] = f"urllib {getattr(r, 'status', '?')}"
                return None
            return r.read()
    except Exception as e:
        _SON_HATA[0] = f"urllib {getattr(e, 'code', type(e).__name__)}"
        return None


def _pdf_coz(data: bytes):
    """-> (tablolar, metin) ; pdfplumber yoksa (None, '')."""
    try:
        import pdfplumber
    except Exception:
        return None, ""
    tablolar = []
    metin = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for p in pdf.pages:
            try:
                for t in (p.extract_tables() or []):
                    tablolar.append(t)
            except Exception:
                pass
            try:
                metin.append(p.extract_text() or "")
            except Exception:
                pass
    return tablolar, "\n".join(metin)


def _docx_coz(data: bytes):
    """-> (tablolar, metin) ; python-docx yoksa (None, '')."""
    try:
        import docx
    except Exception:
        return None, ""
    doc = docx.Document(io.BytesIO(data))
    metin = [p.text for p in doc.paragraphs]
    tablolar = []
    for t in doc.tables:
        tbl = []
        for row in t.rows:
            hucreler = [c.text for c in row.cells]
            tbl.append(hucreler)
            metin.append(" | ".join(hucreler))
        tablolar.append(tbl)
    return tablolar, "\n".join(metin)


class _HtmlMetin(HTMLParser):
    """HTML -> düz metin: her metin bir kez; hücreler boşlukla, tablo satırları satır sonuyla ayrılır."""
    def __init__(self):
        super().__init__()
        self.parca, self.atla = [], 0

    def handle_starttag(self, tag, attrs):
        self.atla += tag in ("script", "style")
        self.parca.append("\n" if tag in ("tr", "table") else " ")

    def handle_endtag(self, tag):
        self.atla -= tag in ("script", "style") and self.atla > 0
        self.parca.append("\n" if tag in ("tr", "table") else " ")

    def handle_data(self, data):
        if not self.atla:
            self.parca.append(re.sub(r"\s+", " ", data))


def _html_coz(data: bytes):
    """attachment-detail yanıtı -> (None, metin)."""
    p = _HtmlMetin()
    p.feed("".join(x for x in (json.loads(data)[0].get("disclosureBody") or []) if isinstance(x, str)))
    p.close()
    satirlar = (re.sub(r" +", " ", s).strip() for s in "".join(p.parca).split("\n"))
    return None, "\n".join(s for s in satirlar if s)


def _detay_getir(index, http=None) -> tuple:
    """index için KAP belgesini (PDF, olmazsa HTML gövde, olmazsa Word) indirip DÜZ METNİNİ döndürür.
    Ayrıştırma çağırana aittir (_buyback_detay_parse).
    -> (metin_str, kaynak_str | None)."""
    if index is None:
        return "", None
    sira = {"pdf_sonra_word": ("pdf", "html", "word"), "pdf": ("pdf",), "word": ("word",)}.get(
        DETAY_FORMAT, ("pdf", "html", "word"))
    for fmt in sira:
        url = {"pdf": PDF_URL, "html": HTML_URL, "word": WORD_URL}[fmt].format(index)
        try:
            data = _belge_indir(url, http)
            if not data or len(data) < 200:   # v3.6: geçici hata/429 için tek yeniden deneme
                time.sleep(2.0)
                data = _belge_indir(url, http)
        except Exception:
            data = None
        if not data or len(data) < 200:
            continue
        try:
            _tbl, metin = {"pdf": _pdf_coz, "html": _html_coz, "word": _docx_coz}[fmt](data)
        except Exception:
            metin = ""
        if metin:
            return metin, fmt
    return "", None


def _piyasa_degeri_haritasi() -> dict:
    harita: dict = {}
    try:
        with open("data/latest.json", encoding="utf-8") as f:
            lt = json.load(f)
        for h in lt.get("tum_hisseler", []) or []:
            kod = (h.get("kod") or "").strip().upper()
            if kod:
                harita[kod] = (h.get("piyasa_degeri"), h.get("kapanis"))
    except Exception:
        pass
    return harita


def _ga_derle(kayitlar: list, pd_harita: dict, bist30_set: set) -> dict:
    sirketler: dict = {}
    for r in kayitlar:
        kodlar = [c.strip().upper() for c in (r.get("kodlar") or "").split(",") if c.strip()]
        if not kodlar:
            continue
        konu, ozet = r.get("konu") or "", r.get("ozet") or ""
        gunluk = _gunluk_islem_mi(konu, ozet)
        program = _program_mi(konu, ozet) and not gunluk
        for kod in kodlar:
            s = sirketler.setdefault(kod, {
                "kod": kod, "sirket": r.get("sirket"),
                "bist30": kod in bist30_set,
                "bildirimler": [], "islem_bildirim_sayisi": 0, "program_bildirim_sayisi": 0,
            })
            if not s.get("sirket"):
                s["sirket"] = r.get("sirket")
            s["bildirimler"].append({
                "no": r.get("no"), "tarih": (r.get("zaman") or "")[:10], "zaman": r.get("zaman"),
                "tur": r.get("tur"), "konu": konu, "ozet": ozet,
                "sinif": "program/karar" if program else ("işlem" if gunluk else "diğer"),
                "url": r.get("url"),
            })
            if gunluk:
                s["islem_bildirim_sayisi"] += 1
            if program:
                s["program_bildirim_sayisi"] += 1

    for kod, s in sirketler.items():
        s["bildirimler"].sort(key=lambda x: (x.get("zaman") or ""), reverse=True)
        tarihler = [b["zaman"] for b in s["bildirimler"] if b.get("zaman")]
        s["son_bildirim_tarih"] = (max(tarihler) or "")[:10] if tarihler else None
        s["ilk_bildirim_tarih"] = (min(tarihler) or "")[:10] if tarihler else None
        s["toplam_bildirim"] = len(s["bildirimler"])
        pd, kap = pd_harita.get(kod, (None, None))
        s["piyasa_degeri"] = pd
        s["kapanis"] = kap
        s["kumulatif_lot"] = "veri yok"
        s["kumulatif_tutar_tl"] = "veri yok"
        s["sermaye_orani_yuzde"] = "veri yok"
        s["piyasa_degeri_orani_yuzde"] = "veri yok"
        s["bildirimler"] = s["bildirimler"][:GA_BILDIRIM_LIMIT]
    return sirketler


# ── Tedbir (öneri 2026-H46-3): VBTS, brüt takas, açığa satış yasağı, Yakın İzleme Pazarı ──
TEDBIR_ANAHTAR = ("tedbir", "vbts", "brüt takas", "yakın izleme pazarı", "açığa satış")


def _tedbir_mi(raw: dict) -> bool:
    blob = _tr_lower(f"{raw.get('subject') or ''} {raw.get('summary') or ''}")
    return any(a in blob for a in TEDBIR_ANAHTAR) and "ihtiyati" not in blob     # mahkeme tedbiri borsa tedbiri değildir


def _tedbir_kodlari(raw: dict, gecerli: set) -> list:
    """Duyurunun ilgili payları (relatedStocks), yoksa bildirimi yapan şirket. Yalnız taramada bulunan kodlar."""
    for alan in ("relatedStocks", "stockCodes"):
        v = raw.get(alan) or ""
        v = " ".join(map(str, v)) if isinstance(v, (list, tuple)) else str(v)
        k = [x for x in dict.fromkeys(re.findall(r"\b[A-Z][A-Z0-9]{3,5}\b", v)) if x in gecerli]
        if k:
            return k
    return []


TEDBIR_TUR = ("emir paketi", "tek fiyat", "brüt takas", "açığa satış", "yakın izleme")


def _tedbir_coz(metin: str, zaman: str, kod: str) -> tuple:
    """(bitiş, tür): kodun geçtiği cümledeki, duyurudan SONRAKİ en geç tarih ve ilk anılan tedbir. Kod geçmiyorsa tüm metin.
    PDF satır sonu tarihi bölebilir ("27/\\n01/2027")."""
    m = re.sub(r"\s+", " ", metin or "")
    m = m.split("Bildirim İçeriği", 1)[-1]
    p = re.search(r"\b%s(?:\.E)?\b.*?(?=(?:kadar|itibaren)\b)(?:kadar|itibaren)[^.]*" % re.escape(kod), m)
    bolum = p.group(0) if p else m
    t = ["%s-%s-%s" % (y, a, g) for g, a, y in re.findall(r"\b(\d{2}) ?[./] ?(\d{2}) ?[./] ?(\d{4})\b", bolum)]
    ust = (date.fromisoformat(zaman[:10]) + timedelta(days=120)).isoformat() if zaman else "9999"
    t = [x for x in t if zaman[:10] < x <= ust]
    alt = _tr_lower(bolum)
    tur = sorted((alt.index(a), a) for a in TEDBIR_TUR if a in alt)
    return (max(t) if t else None), (tur[0][1] if tur else None)


def _tedbir_yaz(satirlar: list, gecerli: set, bugun: date, http=None) -> None:
    cikti: dict = {"uretim_zamani_utc": datetime.now(timezone.utc).isoformat(), "tarih": bugun.isoformat(),
                   "gun_penceresi_gun": TEDBIR_GUN, "okuma": OKUMA_SURUM, "eslesen_satir": len(satirlar), "kodsuz_satir": 0, "kodlar": {}, "hata": None,
                   "not": "bitis: duyuru metnindeki son tarih; null = okunamadı (duyurudan 30 gün aktif sayılır)."}
    try:
        try:
            with open(TEDBIR_CIKTI, encoding="utf-8") as f:
                j = json.load(f)
                eski = {(k, x["no"]): (x["bitis"], x.get("tur")) for k, v in j["kodlar"].items() for x in v if x.get("bitis")} \
                    if j.get("okuma") == OKUMA_SURUM else {}
        except Exception:
            eski = {}
        belge = 0
        for raw in sorted(satirlar, key=lambda r: r.get("disclosureIndex") or 0, reverse=True):
            kodlar = _tedbir_kodlari(raw, gecerli)
            ham = str(raw.get("publishDate") or "")
            m = re.match(r"(\d{2})\.(\d{2})\.(\d{4})", ham)
            zaman = "%s-%s-%s" % (m.group(3), m.group(2), m.group(1)) if m else ham[:10]
            if not kodlar or zaman < (bugun - timedelta(days=TEDBIR_GUN)).isoformat():
                cikti["kodsuz_satir"] += not kodlar
                if not kodlar and "kodsuz_ornek" not in cikti:
                    cikti["kodsuz_ornek"] = {k: str(v)[:200] for k, v in raw.items() if v}
                continue
            no, metin = raw.get("disclosureIndex"), ""
            if any((k, no) not in eski for k in kodlar) and belge < TEDBIR_BELGE:
                belge += 1
                metin, _ = _detay_getir(no, http)
                time.sleep(BELGE_BEKLE)
                if metin and "ornek" not in cikti:
                    cikti["ornek"] = {"no": no, "metin": metin[:2500]}
            for k in kodlar:
                bitis, tur = eski.get((k, no)) or (_tedbir_coz(metin, zaman, k) if metin else (None, None))
                aktif = bitis >= bugun.isoformat() if bitis else zaman >= (bugun - timedelta(days=30)).isoformat()
                cikti["kodlar"].setdefault(k, []).append({
                    "no": no, "tarih": zaman, "ozet": (raw.get("summary") or raw.get("subject") or "")[:160], "tur": tur,
                    "bitis": bitis, "aktif": aktif, "url": f"{BASE_KAP}/tr/Bildirim/{no}"})
    except Exception as e:
        cikti["hata"] = repr(e)[:200]
    os.makedirs("data", exist_ok=True)
    with open(TEDBIR_CIKTI, "w", encoding="utf-8") as f:
        json.dump(cikti, f, ensure_ascii=False, indent=1)
    print(f"[tedbir] satır={cikti['eslesen_satir']} kod={len(cikti['kodlar'])} hata={cikti['hata']}")


def _ga_fazi() -> None:
    bugun = date.today()
    try:
        baslangic = datetime.strptime(GERI_ALIM_BASLANGIC, "%Y-%m-%d").date()
    except Exception:
        baslangic = bugun - timedelta(days=45)

    cikti: dict = {
        "uretim_zamani_utc": datetime.now(timezone.utc).isoformat(),
        "tarih": bugun.isoformat(),
        "baslangic": baslangic.isoformat(),
        "kaynak": "KAP (kap-client liste + BildirimPdf/Word belge dışa-aktarma)",
        "aciklama": ("Tier-1 (güvenilir): bildirim listesi/sayısı/sınıfı/link. "
                     "Tier-2 (ikinci yol): her 'işlem' bildiriminin KAP PDF/Word "
                     "belgesinden lot/tutar/sermaye oranı; yalnız Actions'ta doğrulanır. "
                     "İlk belgenin metni 'detay_ornek'te (tanı/ince ayar)."),
        "detay_denendi": False, "detay_basari_sayisi": 0, "detay_kaynak_sayisi": {},
        "detay_ornek": None, "detay_ornek_basarisiz": None,
        "toplam_piyasa_satiri": 0, "geri_alim_bildirim_sayisi": 0,
        "sirket_sayisi": 0, "sirketler": {}, "notlar": [],
    }

    try:
        from kap_client._client import KapHttpClient
        from kap_client._endpoints import (
            MemberDisclosureQueryBody, MEMBER_DISCLOSURE_QUERY_URL, DisclosureRow,
        )
        from kap_client import Disclosure
    except Exception as e:
        cikti["notlar"].append(f"kap-client import edilemedi: {e!r}")
        _ga_yaz(cikti)
        return

    oncelik = {k.strip().upper() for k in BIST30}
    bist30_set = {k.strip().upper() for k in BIST30}
    pd_harita = _piyasa_degeri_haritasi()
    if not pd_harita:
        cikti["notlar"].append("latest.json okunamadı → piyasa değeri oranları 'veri yok'.")

    ga_kayitlar: list = []
    gorulen_no: set = set()
    toplam_satir = 0
    tedbir_satir: list = []

    try:
        with KapHttpClient(timeout=TIMEOUT) as http:
            p0 = baslangic
            while p0 <= bugun:
                p1 = min(p0 + timedelta(days=CHUNK_GUN - 1), bugun)
                try:
                    rows = _kap_sorgu(lambda b, s: http.post(MEMBER_DISCLOSURE_QUERY_URL, MemberDisclosureQueryBody(
                        fromDate=b.isoformat(), toDate=s.isoformat(), mkkMemberOidList=[])), p0, p1, cikti["notlar"])
                    toplam_satir += len(rows)
                    for raw in rows:
                        if p1 >= bugun - timedelta(days=TEDBIR_GUN) and _tedbir_mi(raw):
                            tedbir_satir.append(raw)
                        try:
                            d = Disclosure.from_row(DisclosureRow.model_validate(raw))
                        except Exception:
                            continue
                        blob = _tr_lower(f"{d.disclosure_type or ''} {d.subject or ''} {d.summary or ''}")
                        if not any(a in blob for a in GERI_ALIM_ANAHTAR):
                            continue
                        no = getattr(d, "index", None)
                        if no in gorulen_no:
                            continue
                        gorulen_no.add(no)
                        ga_kayitlar.append(_kayit(d))
                except Exception as e:
                    cikti["notlar"].append(f"parça {p0}..{p1} hatası: {e!r}")
                p0 = p1 + timedelta(days=1)
            _tedbir_yaz(tedbir_satir, set(pd_harita), bugun, http)
    except Exception as e:
        cikti["notlar"].append(f"geri alım sorgu hatası: {e!r} :: {traceback.format_exc(limit=2)}")

    cikti["toplam_piyasa_satiri"] = toplam_satir
    cikti["geri_alim_bildirim_sayisi"] = len(ga_kayitlar)
    sirketler = _ga_derle(ga_kayitlar, pd_harita, bist30_set)

    # ── Tier-2: KAP belge dışa-aktarma (ikinci yol) ──
    # Belge GET'leri için CANLI bir KAP oturumu (hdoc) açılır: önce bildirim-sorgu
    # sayfası ısıtılıp çerez alınır (KAP bot kontrolü), sonra PDF/Word indirilir.
    # Her şey try/except'le sarılı → bu faz patlasa bile dosya yine yazılır.
    if DETAY_DENE and DETAY_KAPSAM != "yok":
        cikti["detay_denendi"] = True
        basari = 0
        cekilen = 0
        kaynak_say: dict = {"pdf": 0, "html": 0, "word": 0}
        ornek_kaydedildi = False
        basarisiz_kaydedildi = [False]  # ilk başarısız kapsam-içi belge tanısı
        try:
            with KapHttpClient(timeout=TIMEOUT) as hdoc:
                try:   # oturum/çerez ısıtma
                    hdoc.get_html(BASE_KAP + "/tr/bildirim-sorgu")
                except Exception:
                    pass
                # TÜM geri alım şirketleri denenir (yalnız bir alt kümenin detayı olsaydı portföy
                # dışarıdan çıkarılabilirdi); BIST30 önce gelir ki MAX_DETAY dolarsa onlar kaçmasın.
                for kod, s in sorted(sirketler.items(), key=lambda x: (x[0] not in oncelik, x[0])):
                    # İşlem bildirimleri (en yeni → eski; _ga_derle zaten sıraladı).
                    # Her bildirim programın TÜM geçmişini taşıdığından YALNIZ en güncel
                    # (parse edilebilen ilk) bildirim kullanılır — TOPLAMA YOK.
                    # v3.4: tüm geri alım bildirimleri (işlem tablosu güncelleme/program
                    # bildirimlerinde de olabilir); tablosuz belge lot=None döner → sıradaki.
                    islemler = [b for b in s["bildirimler"] if b.get("no") is not None]
                    parse = None
                    indi = False  # en az bir belge metni geldi mi
                    for b in islemler[:GA_DETAY_DENEME]:
                        if cekilen >= MAX_DETAY:
                            break
                        cekilen += 1
                        _SON_HATA[0] = ""
                        try:
                            metin, kaynak = _detay_getir(b["no"], hdoc)
                        except Exception:
                            metin, kaynak = "", None
                        if BELGE_BEKLE:
                            time.sleep(BELGE_BEKLE)
                        if metin:
                            indi = True
                        if DETAY_ORNEK_KAYDET and not ornek_kaydedildi and metin:
                            cikti["detay_ornek"] = {"kod": kod, "no": b["no"],
                                                    "kaynak": kaynak, "metin": metin[:4000]}
                            ornek_kaydedildi = True
                        p = _buyback_detay_parse(metin)
                        # TANI: indi ama satır çıkmadı → ilk başarısız kapsam-içi belgenin
                        # metnini ayrı kaydet (farklı KAP tablo düzenini görüp düzeltmek için)
                        if (DETAY_ORNEK_KAYDET and not basarisiz_kaydedildi[0]
                                and metin and p.get("lot") is None):
                            cikti["detay_ornek_basarisiz"] = {"kod": kod, "no": b["no"],
                                                              "kaynak": kaynak, "metin": metin[:4000]}
                            basarisiz_kaydedildi[0] = True
                        if p.get("lot") is not None:
                            if kaynak in kaynak_say:
                                kaynak_say[kaynak] += 1
                            p["kaynak"] = kaynak
                            p["bildirim_no"] = b["no"]
                            p["bildirim_tarih"] = b["tarih"]
                            b["detay"] = p
                            parse = p
                            break
                    s["detay_durum"] = ("ok" if parse else ("satir_yok" if indi else "indirilemedi"))
                    if not parse and not indi and _SON_HATA[0]:
                        s["detay_hata"] = _SON_HATA[0]   # v3.6 tanı
                    if parse:
                        basari += 1
                        s["program_kumulatif_lot"] = parse["lot"]
                        s["detay_bildirim_tarih"] = parse.get("bildirim_tarih")
                        s["detay_zincir_tutarli"] = parse.get("zincir_tutarli")
                        if parse.get("beyan_lot"):
                            s["kumulatif_lot"] = parse["beyan_lot"]
                            s["kumulatif_kaynak"] = "sirket_beyani"
                        else:
                            s["kumulatif_lot"] = parse["lot"]
                            s["kumulatif_kaynak"] = "tablo_program"
                        if parse.get("tutar") is not None:
                            s["kumulatif_tutar_tl"] = parse["tutar"]
                            pd = s.get("piyasa_degeri")
                            if isinstance(pd, (int, float)) and pd:
                                s["piyasa_degeri_orani_yuzde"] = round(100.0 * parse["tutar"] / pd, 4)
                        if parse.get("beyan_oran") is not None:
                            s["sermaye_orani_yuzde"] = parse["beyan_oran"]
                        elif parse.get("sermaye_orani") is not None:
                            s["sermaye_orani_yuzde"] = parse["sermaye_orani"]
        except Exception as e:
            cikti["notlar"].append(f"Tier-2 belge fazı hatası: {e!r}")
        # v3.6: önceki çalışmadaki şirket beyanını koru (okunamayan şirket için, 'eski' etiketiyle)
        try:
            with open(GERI_ALIM_CIKTI, encoding="utf-8") as f:
                onceki = json.load(f).get("sirketler", {})
        except Exception:
            onceki = {}
        for kod, s in sirketler.items():
            o = onceki.get(kod) or {}
            if (s.get("detay_durum") != "ok" and o.get("kumulatif_kaynak") == "sirket_beyani"
                    and o.get("kumulatif_lot") not in (None, "veri yok")):
                s["kumulatif_lot"] = o.get("kumulatif_lot")
                s["sermaye_orani_yuzde"] = o.get("sermaye_orani_yuzde")
                s["detay_bildirim_tarih"] = o.get("detay_bildirim_tarih")
                s["kumulatif_kaynak"] = "sirket_beyani_eski"
        cikti["detay_basari_sayisi"] = basari
        cikti["detay_kaynak_sayisi"] = kaynak_say
        if basari == 0:
            cikti["notlar"].append(
                "Tier-2 hiçbir belgeden lot/tutar ayıklayamadı. 'detay_ornek' alanına "
                "bakıp (varsa) ayrıştırma kesinleştirilebilir; ya da DETAY_DENE=False "
                "yapılıp Tier-1 (liste/sayı/link) ile devam edilebilir.")

    cikti["sirketler"] = sirketler
    cikti["sirket_sayisi"] = len(sirketler)
    if toplam_satir == 0:
        cikti["notlar"].append("Piyasa-geneli sorgu 0 satır — tarih aralığı/endpoint kontrol et.")
    _ga_yaz(cikti)


def main() -> None:
    try:
        _kap_fazi()
    except Exception as e:
        try:
            _kap_yaz({"uretim_zamani_utc": datetime.now(timezone.utc).isoformat(),
                      "hata": repr(e), "kodlar": {}, "hisse_sayisi": 0,
                      "bildirimli_kod_sayisi": 0, "toplam_piyasa_satiri": 0})
        except Exception:
            pass
        print("kap fazı beklenmedik hata:", e, file=sys.stderr)
    try:
        _ga_fazi()
    except Exception as e:
        try:
            _ga_yaz({"uretim_zamani_utc": datetime.now(timezone.utc).isoformat(),
                     "hata": repr(e), "sirketler": {}, "sirket_sayisi": 0,
                     "geri_alim_bildirim_sayisi": 0, "toplam_piyasa_satiri": 0,
                     "detay_denendi": False, "detay_basari_sayisi": 0})
        except Exception:
            pass
        print("geri alım fazı beklenmedik hata:", e, file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("kap_tarama beklenmedik hata:", e, file=sys.stderr)
    sys.exit(0)
