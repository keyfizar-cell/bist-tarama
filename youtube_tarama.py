#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# youtube_tarama.py  v2.8  (2026-12-22)
# v2.8: PARCALI GEMINI YEDEGI — tam video basarisiz ya da kisa kalirsa ayni video 10'ar dk parcalarla
#       (videoMetadata startOffset/endOffset), duz metin istenir ve birlestirilir. youtube_deney.py'nin
#       'gemini_parca' yolu (21.12.2026: tam video 503 verdigi gun 17.003 karakter); deney kaldirildi.
# v2.7: GEMINI TOKEN KAYDI — her generateContent yanitinin usageMetadata'si model basina toplanir (KULLANIM);
#       youtube_emir.json'a "gemini_kullanim" yazilir, bu modulu kullanan her betik cikista tek satir
#       "GEMINI_KULLANIM ..." basar (Actions gunlugu). Davranis degismez.
# v2.6: SUREYE GORE ESIK — youtube_deney.py teshisi: 10-13.11.2026'daki "~435 karakter" sorunu model hatasi
#       DEGILDI; video (XBSj569TEyQ) Data API'ye gore 26 saniyelik bir tanitim videosuydu ve transkript tamdi.
#       Video suresi YouTube Data API'den (YOUTUBE_API_KEY) alinir; KISA_VIDEO_SN'den kisa videolarda esik
#       sure x KARAKTER_PER_SN'ye (en az 100) iner. en_yeni_video'ya sure_sn ve kisa_video eklenir.
# v2.5: (1) gemini-3.8-flash tercih listesinin basinda (Google 404 mesajinin onerdigi model; 2.5-flash yeni
#       kullanicilara kapali, listeden cikti). (2) KISA YANITTA YALNIZ TRANSKRIPT: 13.11.2026 dogrulamasinda farkli
#       modeller ayni videoda ~435 karakterde durdu (ozet+hisse+transkript tek istekte); kisa yanittan sonraki
#       denemeler semasiz, duz metin "yalniz transkript" istemiyle yapilir; ozet ve hisseler ilk yanittan korunur.
# v2.4: KISA YANIT YEDEGI — Gemini STOP ile bitirip transkripti MIN_TRANSKRIPT'ten kisa donerse
#       (10-12.11.2026: gemini-3-flash-preview 555/437 karakter; ozet dolu, transkript yok) basarili
#       sayilmaz: ayni calismada siradaki modele (en fazla KISA_YENIDEN_DENEME kez) "ozetleme, tamamini
#       yaz" vurgulu istemle gecilir; en uzun sonuc tutulur. Konuk/kanal cagrilari (sema verilen) ETKILENMEZ.
# v2.3: Gemini kota yedegi — bir model GUNLUK kotaya (429) takilinca bu calismada atlanir ve siradaki
#       modelle devam edilir (kotalar model basina); flash-lite modeller sona yedek eklenir; dakikalik
#       sinirda 60 sn bekleyip bir kez tekrar denenir. Tum modeller bitince hata metninde 'HTTP 429' olur.
# v2.2: Gemini cagrisi genellestirildi (istem/sema parametreli, videoMetadata fps=0.1 ile
#       uzun videolarda token tasarrufu); youtube_konuk.py bu fonksiyonlari kullanir.
# "Emir Bozkurt | Stratejik Yatirim" (@stratejik.yatirim) kanalinin EN YENI
# videosunu bulur, Turkce transkriptini alir ve data/youtube_emir.json yazar.
#
# v2.0 - neden: v1.2'de (1) YouTube RSS'i bilinen platform-geneli aralikli 404
# veriyor (Dec 2025'ten beri raporlu; User-Agent cozmuyor), (2) Actions IP'leri
# /api/timedtext'te RequestBlocked/429 aliyor. Cozum tek UCRETSIZ Google API
# anahtari ile:
#   VIDEO LISTESI : 1) kanal RSS  2) uploads-playlist RSS  3) YouTube Data API v3
#                   (playlistItems.list, 1 birim/cagri; 10.000 birim/gun ucretsiz)
#   TRANSKRIPT    : Gemini API'ye YouTube URL'si (videoyu Google kendi
#                   sunucusunda isler, IP engeli yok; ucretsiz katman gunde 8 saat video)
# v2.1: youtube-transcript-api + proxy yolu kaldirildi (Actions IP'lerinden her
#       seferinde RequestBlocked/429 veriyordu; 06.11 itibariyla Gemini calisiyor).
# Secret'lar (GitHub -> Settings -> Secrets -> Actions):
#   GOOGLE_API_KEY   : Google AI Studio anahtari (Gemini). Transkript icin ZORUNLU.
#   YOUTUBE_API_KEY  : (opsiyonel) Data API icin ayri anahtar; yoksa
#                      GOOGLE_API_KEY denenir.
#   GEMINI_MODEL     : (opsiyonel) zorla kullanilacak model adi.
# IZOLASYON (v1.2'den korunur): ana taramayi ASLA etkilemez; her yolda JSON
# yazar, basarisizlikta onceki iyi veriyi korur, her zaman exit(0).
import os
import re
import sys
import json
import time
import datetime
import traceback
import atexit
import urllib.error
import urllib.parse
import urllib.request

SURUM = "2.7"
CHANNEL_ID = "UChiWzAwOe7J67dd5PmmUnnA"
UPLOADS_PLAYLIST = "UU" + CHANNEL_ID[2:]
CHANNEL_ADI = "Emir Bozkurt | Stratejik Yatirim"
TRANSKRIPT_MAX_KARAKTER = 60000
SON_VIDEO_BAGLAM = 8
RSS_DENEME_BEKLEME = [0, 10, 30]  # saniye
HTTP_ZAMAN_ASIMI = 60
GEMINI_ZAMAN_ASIMI = 600
MIN_TRANSKRIPT = 1000  # bundan kisa metin "basarili" sayilmaz
KISA_VIDEO_SN = 180  # v2.6: bundan kisa videoda esik sureye gore
KARAKTER_PER_SN = 8  # v2.6: Turkce konusma ~12-15 krk/sn; temkinli alt sinir
KISA_YENIDEN_DENEME = 2  # v2.4: kisa yanitta en fazla bu kadar ek model denenir (kota korunur)
PARCA_SN = 600  # v2.8: parcali yedekte parca uzunlugu
PARCA_EN_FAZLA = 6  # shortcut: en fazla 60 dk; daha uzun video kesik isaretlenir, uzun videolar artarsa yukselt

OUT_PATH = os.path.join("data", "youtube_emir.json")
RSS_KANAL = "https://www.youtube.com/feeds/videos.xml?channel_id=" + CHANNEL_ID
RSS_PLAYLIST = "https://www.youtube.com/feeds/videos.xml?playlist_id=" + UPLOADS_PLAYLIST
TARAYICI_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
               "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36")
GEMINI_TABAN = "https://generativelanguage.googleapis.com/v1beta"
YT_DATA_TABAN = "https://www.googleapis.com/youtube/v3"
GEMINI_TERCIH = ["gemini-3.8-flash", "gemini-3-flash-preview", "gemini-flash-latest"]

GUNLUK = []  # kisa deneme gunlugu -> JSON "denemeler"
TUKENEN = set()  # bu calismada GUNLUK kotasi biten modeller (v2.3): atlanir, siradaki modelle devam edilir
_MODEL_ONBELLEK = []
KULLANIM = {}  # v2.7: model -> {istek, giris, cikti, dusunce} (Gemini usageMetadata toplami)


def log(msg):
    print(msg)
    GUNLUK.append(str(msg)[:300])


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def anahtar_gizle(s):
    # loglara/JSON'a API anahtari sizmasin
    for k in ("GOOGLE_API_KEY", "YOUTUBE_API_KEY"):
        v = os.environ.get(k, "").strip()
        if v:
            s = s.replace(v, "***")
    return re.sub(r"key=[A-Za-z0-9_\-]+", "key=***", s)


# ── HTTP (tek nokta; testte bu fonksiyon degistirilir) ──
def http_get(url, headers=None, timeout=HTTP_ZAMAN_ASIMI):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": TARAYICI_UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "replace")


def http_post_json(url, govde, timeout=GEMINI_ZAMAN_ASIMI):
    data = json.dumps(govde).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        durum, txt = r.status, r.read().decode("utf-8", "replace")
    kullanim_kaydet(url, txt)
    return durum, txt


def kullanim_kaydet(url, txt):
    """v2.7: generateContent yanitindaki usageMetadata'yi model basina topla; hata olsa da akisi bozmaz."""
    m = re.search(r"/models/([^:/?]+):generateContent", url or "")
    if not m:
        return
    try:
        u = json.loads(txt).get("usageMetadata") or {}
    except Exception:
        return
    k = KULLANIM.setdefault(m.group(1), {"istek": 0, "giris": 0, "cikti": 0, "dusunce": 0})
    k["istek"] += 1
    k["giris"] += u.get("promptTokenCount") or 0
    k["cikti"] += u.get("candidatesTokenCount") or 0
    k["dusunce"] += u.get("thoughtsTokenCount") or 0


def kullanim_ozeti():
    if not KULLANIM:
        return "GEMINI_KULLANIM yok"
    return "GEMINI_KULLANIM " + "; ".join(
        "%s: %d istek, giris %d, cikti %d, dusunce %d" % (m, k["istek"], k["giris"], k["cikti"], k["dusunce"])
        for m, k in sorted(KULLANIM.items()))


atexit.register(lambda: KULLANIM and print(kullanim_ozeti()))


def _hata_metni(e):
    if isinstance(e, urllib.error.HTTPError):
        govde = ""
        try:
            govde = e.read().decode("utf-8", "replace")[:300]
        except Exception:
            pass
        return anahtar_gizle("HTTP %s %s" % (e.code, govde))
    return anahtar_gizle("%s: %s" % (type(e).__name__, e))


def _unxml(s):
    if not s:
        return ""
    for a, b in [("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"),
                 ("&quot;", '"'), ("&#39;", "'"), ("&apos;", "'")]:
        s = s.replace(a, b)
    return s.strip()


# ── 1) VIDEO LISTESI ──
def _rss_ayristir(xml):
    girisler = []
    for m in re.finditer(r"<entry>(.*?)</entry>", xml, re.S):
        blok = m.group(1)
        vid = re.search(r"<yt:videoId>(.*?)</yt:videoId>", blok)
        if not vid:
            continue
        bas = re.search(r"<title>(.*?)</title>", blok, re.S)
        pub = re.search(r"<published>(.*?)</published>", blok)
        desc = re.search(r"<media:description>(.*?)</media:description>", blok, re.S)
        vid = vid.group(1)
        girisler.append({
            "video_id": vid,
            "baslik": _unxml(bas.group(1) if bas else ""),
            "yayin_tarihi": (pub.group(1) if pub else ""),
            "url": "https://www.youtube.com/watch?v=" + vid,
            "aciklama": _unxml(desc.group(1) if desc else ""),
        })
    return girisler


def rss_dene(url, bekleme):
    for i, bekle in enumerate(bekleme, 1):
        if bekle:
            time.sleep(bekle)
        try:
            _, xml = http_get(url)
            v = _rss_ayristir(xml)
            if v:
                return v
            log("RSS bos dondu (%s)" % url.split("?")[1])
        except Exception as e:
            log("RSS %d/%d basarisiz (%s): %s" % (i, len(bekleme), url.split("?")[1], _hata_metni(e)))
    return []


def data_api_videolar(anahtar):
    q = urllib.parse.urlencode({"part": "snippet,contentDetails", "playlistId": UPLOADS_PLAYLIST,
                                "maxResults": SON_VIDEO_BAGLAM, "key": anahtar})
    _, txt = http_get(YT_DATA_TABAN + "/playlistItems?" + q, headers={"Accept": "application/json"})
    d = json.loads(txt)
    out = []
    for it in d.get("items", []):
        sn = it.get("snippet") or {}
        cd = it.get("contentDetails") or {}
        vid = cd.get("videoId") or (sn.get("resourceId") or {}).get("videoId")
        if not vid:
            continue
        out.append({
            "video_id": vid,
            "baslik": sn.get("title", ""),
            "yayin_tarihi": cd.get("videoPublishedAt") or sn.get("publishedAt", ""),
            "url": "https://www.youtube.com/watch?v=" + vid,
            "aciklama": sn.get("description", ""),
        })
    out.sort(key=lambda x: x.get("yayin_tarihi") or "", reverse=True)
    return out


def video_listesi():
    v = rss_dene(RSS_KANAL, RSS_DENEME_BEKLEME)
    if v:
        return v, "rss_kanal"
    v = rss_dene(RSS_PLAYLIST, [0])
    if v:
        return v, "rss_playlist"
    anahtar = os.environ.get("YOUTUBE_API_KEY", "").strip() or os.environ.get("GOOGLE_API_KEY", "").strip()
    if anahtar:
        try:
            v = data_api_videolar(anahtar)
            if v:
                return v, "youtube_data_api"
            log("Data API bos liste dondu")
        except Exception as e:
            log("Data API basarisiz: %s" % _hata_metni(e))
    else:
        log("Data API atlandi: GOOGLE_API_KEY/YOUTUBE_API_KEY yok")
    return [], None


def sure_iso_sn(s):
    """v2.6: ISO 8601 sure (PT1H2M3S) -> saniye; cozulemezse None."""
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", s or "")
    if not m:
        return None
    h, dk, sn = (int(x or 0) for x in m.groups())
    return h * 3600 + dk * 60 + sn


def video_suresi(video_id):
    """v2.6: Data API'den video suresi (sn). Anahtar yoksa/hata olursa None (esik degismez)."""
    anahtar = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not anahtar or not video_id:
        return None
    try:
        q = urllib.parse.urlencode({"part": "contentDetails", "id": video_id, "key": anahtar})
        _, txt = http_get(YT_DATA_TABAN + "/videos?" + q, headers={"Accept": "application/json"})
        items = json.loads(txt).get("items") or []
        return sure_iso_sn(items[0]["contentDetails"]["duration"]) if items else None
    except Exception as e:
        log("Video suresi alinamadi: %s" % _hata_metni(e))
        return None


def transkript_esigi(sure_sn):
    """v2.6: kisa videoda (< KISA_VIDEO_SN) beklenen transkript uzunlugu sureyle orantili."""
    if sure_sn and sure_sn < KISA_VIDEO_SN:
        return min(MIN_TRANSKRIPT, max(100, int(sure_sn * KARAKTER_PER_SN)))
    return MIN_TRANSKRIPT


# ── 2) TRANSKRIPT: Gemini (YouTube URL) ──
GEMINI_ISTEM = (
    "Bu YouTube videosundaki konusmalari TURKCE olarak yaziya dok. Kurallar: "
    "(1) 'transkript' alanina konusmaciin soylediklerini OLDUGU GIBI yaz; ozetleme, "
    "yorum ekleme, uydurma. Zaman damgasi koyma. Hisse kodlarini (or. THYAO, KRDMD), "
    "fiyat seviyelerini ve rakamlari duydugun gibi aynen yaz; emin olmadigin kelimeyi [?] ile isaretle. "
    "(2) 'ozet' alanina videonun ana fikirlerini 5-10 maddede, yalniz videoda soylenenlere "
    "dayanarak yaz. (3) 'bahsedilen_hisseler' alanina videoda adi gecen her hisse/varlik icin "
    "kod ve konusmacinin o hisse hakkinda soyledigini (seviye, beklenti, risk) tek cumleyle yaz; "
    "yalniz videoda gecenleri yaz.")
GEMINI_KISA_EK = (  # v2.4: kisa yanit sonrasi ek vurgu (v2.5'te yalniz-transkript istemine eklenir)
    " ONEMLI: Onceki denemede transkript cok kisa geldi. Videonun BASINDAN "
    "SONUNA kadar TUM konusmayi yaz; ozet veya kisaltma YAPMA. Uzun videolarda metin binlerce kelime olabilir.")
GEMINI_YALNIZ_TRANSKRIPT = (  # v2.5: kisa yanittan sonra semasiz, duz metin istem
    "Bu YouTube videosundaki TUM konusmalari TURKCE olarak, videonun basindan sonuna kadar kelimesi kelimesine "
    "yaziya dok. YALNIZ konusma metnini yaz: baslik, ozet, madde, yorum, zaman damgasi veya JSON EKLEME. "
    "Hisse kodlarini ve rakamlari duydugun gibi yaz; emin olmadigin kelimeyi [?] ile isaretle.")

GEMINI_SEMA = {
    "type": "OBJECT",
    "properties": {
        "transkript": {"type": "STRING"},
        "ozet": {"type": "ARRAY", "items": {"type": "STRING"}},
        "bahsedilen_hisseler": {"type": "ARRAY", "items": {
            "type": "OBJECT",
            "properties": {"kod": {"type": "STRING"}, "ne_dedi": {"type": "STRING"}},
            "required": ["kod", "ne_dedi"]}},
    },
    "required": ["transkript", "ozet", "bahsedilen_hisseler"],
}


def gemini_modelleri(anahtar):
    """Tercih sirasi: GEMINI_MODEL > GEMINI_TERCIH > diger flash'lar > (yedek) flash-lite'lar.
    v2.3: lite modeller kota yedegi olarak sona eklenir; liste calisma boyunca onbellekte tutulur."""
    if _MODEL_ONBELLEK:
        return list(_MODEL_ONBELLEK)
    zorla = os.environ.get("GEMINI_MODEL", "").strip()
    adaylar = [zorla] if zorla else []
    mevcut, lite = [], []
    try:
        _, txt = http_get(GEMINI_TABAN + "/models?pageSize=200&key=" + anahtar,
                          headers={"Accept": "application/json"})
        for m in json.loads(txt).get("models", []):
            ad = (m.get("name") or "").replace("models/", "")
            yontem = m.get("supportedGenerationMethods") or []
            if "generateContent" not in yontem:
                continue
            kucuk = ad.lower()
            if "flash" not in kucuk:
                continue
            if any(x in kucuk for x in ("tts", "live", "image", "audio", "embedding", "transcribe")):
                continue
            (lite if "lite" in kucuk else mevcut).append(ad)
    except Exception as e:
        log("Gemini model listesi alinamadi: %s" % _hata_metni(e))
    for t in GEMINI_TERCIH:
        if t in mevcut or not mevcut:
            adaylar.append(t)
    for ad in sorted(mevcut, reverse=True):
        adaylar.append(ad)
    goruldu, sira = set(), []
    for a in adaylar:
        if a and a not in goruldu:
            goruldu.add(a)
            sira.append(a)
    sira = sira[:5]
    for ad in sorted(lite, reverse=True)[:2]:
        if ad not in sira:
            sira.append(ad)
    if mevcut or lite:
        _MODEL_ONBELLEK[:] = sira
    return sira


def _gemini_cevap_metni(txt):
    d = json.loads(txt)
    adaylar = d.get("candidates") or []
    if not adaylar:
        raise RuntimeError("Gemini aday donmedi: %s" % json.dumps(d.get("promptFeedback", {}))[:200])
    c = adaylar[0]
    parcalar = ((c.get("content") or {}).get("parts")) or []
    metin = "".join(p.get("text", "") for p in parcalar)
    return metin, c.get("finishReason")


def gemini_transkript(video_url, istem=None, sema=None, fps=0.1, min_karakter=None):
    """v2.4: min_karakter verilirse (yalniz sema=None yolu) kisa transkriptte siradaki model denenir."""
    en_iyi = None  # (uzunluk, donus) — kisa yanitlarin en uzunu
    kisa_deneme = 0
    anahtar = os.environ.get("GOOGLE_API_KEY", "").strip()
    if not anahtar:
        raise RuntimeError("GOOGLE_API_KEY yok")
    son_hata = None
    for model in gemini_modelleri(anahtar):
        if model in TUKENEN:
            continue
        duz = bool(kisa_deneme) and sema is None  # v2.5: kisa yanittan sonra yalniz transkript, duz metin
        uretim = {"temperature": 0, "maxOutputTokens": 32768, "mediaResolution": "MEDIA_RESOLUTION_LOW"}
        if duz:
            uretim["responseMimeType"] = "text/plain"
            metin_istem = GEMINI_YALNIZ_TRANSKRIPT + GEMINI_KISA_EK
        else:
            uretim.update({"responseMimeType": "application/json", "responseSchema": sema or GEMINI_SEMA})
            metin_istem = istem or GEMINI_ISTEM
        govde = {
            "contents": [{"role": "user", "parts": [
                {"fileData": {"fileUri": video_url}, "videoMetadata": {"fps": fps}},
                {"text": metin_istem}]}],
            "generationConfig": uretim,
        }
        url = "%s/models/%s:generateContent?key=%s" % (GEMINI_TABAN, model, anahtar)
        try:
            try:
                _, txt = http_post_json(url, govde)
            except urllib.error.HTTPError as e429:
                if e429.code != 429:
                    raise
                govde_metin = ""
                try:
                    govde_metin = e429.read().decode("utf-8", "replace")
                except Exception:
                    pass
                if "PerMinute" in govde_metin and "PerDay" not in govde_metin:
                    log("Gemini %s dakikalik sinir; 60 sn bekleyip tekrar" % model)
                    time.sleep(60)
                    _, txt = http_post_json(url, govde)
                else:
                    TUKENEN.add(model)
                    log("Gemini %s gunluk kota doldu; siradaki model denenecek" % model)
                    continue
            metin, bitis = _gemini_cevap_metni(txt)
            try:
                if duz:
                    raise ValueError("duz metin")
                j = json.loads(metin)
            except ValueError:
                # JSON yarim kaldiysa (MAX_TOKENS) ham metni transkript say
                j = {"transkript": metin, "ozet": [], "bahsedilen_hisseler": []}
            tr = re.sub(r"\s+", " ", j.get("transkript") or "").strip()
            log("Gemini %s: %d karakter, bitis=%s" % (model, len(tr), bitis))
            if sema is not None:
                j["transkript"] = tr
                return j, "gemini:" + model, bitis
            ozet_j, hisse_j = j.get("ozet") or [], j.get("bahsedilen_hisseler") or []
            if duz and en_iyi is not None:  # v2.5: ozet/hisseler ilk (semali) yanittan korunur
                ozet_j, hisse_j = en_iyi[1][3], en_iyi[1][4]
            donus = (tr, "tr", "gemini:" + model + (" (yalniz transkript)" if duz else ""), ozet_j, hisse_j, bitis)
            if min_karakter and len(tr) < min_karakter:
                if en_iyi is None or len(tr) > en_iyi[0]:
                    en_iyi = (len(tr), donus)
                if kisa_deneme < KISA_YENIDEN_DENEME:
                    kisa_deneme += 1
                    log("Gemini %s kisa yanit (%d < %d); siradaki model denenecek (%d/%d)"
                        % (model, len(tr), min_karakter, kisa_deneme, KISA_YENIDEN_DENEME))
                    continue
                return en_iyi[1]
            return donus
        except urllib.error.HTTPError as e:
            son_hata = _hata_metni(e)
            log("Gemini %s hata: %s" % (model, son_hata))
            if e.code == 429:
                TUKENEN.add(model)  # ikinci denemede de 429: bu calismada bu modeli birak
                son_hata = None
        except Exception as e:
            son_hata = _hata_metni(e)
            log("Gemini %s hata: %s" % (model, son_hata))
    if en_iyi is not None:
        return en_iyi[1]  # v2.4: hic yeterli yanit yok; en uzun kisa yaniti dondur (main kisa sayar)
    if TUKENEN and all(m in TUKENEN for m in gemini_modelleri(anahtar)):
        raise RuntimeError("Gemini basarisiz: HTTP 429 tum modellerin kotasi doldu (%s)" % ", ".join(sorted(TUKENEN)))
    raise RuntimeError("Gemini basarisiz: %s" % son_hata)


def parca_planla(sure_sn, adim=PARCA_SN, en_fazla=PARCA_EN_FAZLA):
    """v2.8: [(bas, bit), ...] saniye; sure bilinmiyorsa en_fazla parca."""
    if not sure_sn:
        sure_sn = adim * en_fazla
    plan, bas = [], 0
    while bas < sure_sn and len(plan) < en_fazla:
        plan.append((bas, min(bas + adim, sure_sn)))
        bas += adim
    return plan


def gemini_parcali(video_url, sure_sn):
    """v2.8: parcalar sirayla, her biri icin ilk calisan model. Donus: (metin, model, parca_sayisi, kesik).
    Bir parca hicbir modelde alinamazsa orada durur (eldeki parcalar doner)."""
    anahtar = os.environ.get("GOOGLE_API_KEY", "").strip()
    if not anahtar:
        raise RuntimeError("GOOGLE_API_KEY yok")
    parcalar, son_model, kesik = [], None, bool(sure_sn and sure_sn > PARCA_SN * PARCA_EN_FAZLA)
    for bas, bit in parca_planla(sure_sn):
        metin = None
        for model in gemini_modelleri(anahtar):
            if model in TUKENEN:
                continue
            govde = {"contents": [{"role": "user", "parts": [
                {"fileData": {"fileUri": video_url},
                 "videoMetadata": {"fps": 0.1, "startOffset": "%ds" % bas, "endOffset": "%ds" % bit}},
                {"text": GEMINI_YALNIZ_TRANSKRIPT}]}],
                "generationConfig": {"temperature": 0, "maxOutputTokens": 32768, "responseMimeType": "text/plain"}}
            url = "%s/models/%s:generateContent?key=%s" % (GEMINI_TABAN, model, anahtar)
            try:
                _, txt = http_post_json(url, govde)
                metin, bitis = _gemini_cevap_metni(txt)
                son_model, kesik = model, kesik or bitis == "MAX_TOKENS"
                break
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    TUKENEN.add(model)
                log("Gemini parca %d-%d %s hata: %s" % (bas, bit, model, _hata_metni(e)))
            except Exception as e:
                log("Gemini parca %d-%d %s hata: %s" % (bas, bit, model, _hata_metni(e)))
        if metin is None:
            kesik = kesik or bool(parcalar)
            break
        parcalar.append(re.sub(r"\s+", " ", metin or "").strip())
        log("Gemini parca %d-%d %s: %d karakter" % (bas, bit, son_model, len(parcalar[-1])))
    return " ".join(p for p in parcalar if p), son_model, len(parcalar), kesik


# ── 3) YAZMA ──
def onceki_veri():
    try:
        with open(OUT_PATH, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else None
    except Exception:
        return None


def yaz(cikti):
    cikti["surum"] = SURUM
    cikti["denemeler"] = GUNLUK[-40:]
    cikti["gemini_kullanim"] = KULLANIM
    os.makedirs("data", exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(cikti, f, ensure_ascii=False, indent=2)
    print("YAZILDI:", OUT_PATH, "| transkript_var:", cikti.get("transkript_var"),
          "| kaynak:", (cikti.get("en_yeni_video") or {}).get("transkript_kaynagi"),
          "| hata:", cikti.get("hata"))


def iskelet(hata, onceki=None):
    return {
        "uretim_zamani_utc": now_utc(), "kanal": CHANNEL_ADI, "channel_id": CHANNEL_ID,
        "en_yeni_video": None, "transkript_var": False, "son_videolar": [],
        "video_liste_kaynagi": None, "son_basarili_utc": (onceki or {}).get("son_basarili_utc"),
        "hata": hata,
    }


def onceki_ile_yaz(onceki, hata):
    if onceki and onceki.get("en_yeni_video"):
        d = dict(onceki)
        d["hata"] = hata
        d["son_deneme_utc"] = now_utc()
        d["onceki_veri_korundu"] = True
        yaz(d)
    else:
        yaz(iskelet(hata, onceki))


def main():
    onceki = onceki_veri()
    vids, liste_kaynak = video_listesi()
    if not vids:
        onceki_ile_yaz(onceki, "video listesi alinamadi (RSS kanal + RSS playlist + Data API)")
        return
    son = [{"baslik": v["baslik"], "yayin_tarihi": v["yayin_tarihi"], "url": v["url"]}
           for v in vids[:SON_VIDEO_BAGLAM]]
    en_yeni = vids[0]
    onceki_v = (onceki or {}).get("en_yeni_video") or {}
    sure_sn = video_suresi(en_yeni["video_id"])
    esik = transkript_esigi(sure_sn)
    if esik < MIN_TRANSKRIPT:
        log("Kisa video (%s sn): transkript esigi %d karakter" % (sure_sn, esik))

    transkript, dil, kaynak, ozet, hisseler, thata, bitis = "", None, None, [], [], None, None
    parca_kesik = False
    ayni_video_hazir = (onceki_v.get("video_id") == en_yeni["video_id"]
                        and len(onceki_v.get("transkript") or "") >= esik)
    if ayni_video_hazir:
        # ayni video zaten yazildi: kota/istek harcama, onceki transkripti kullan
        log("Ayni video icin transkript zaten var; yeniden cekilmedi.")
        transkript = onceki_v["transkript"]
        dil = onceki_v.get("transkript_dil")
        kaynak = onceki_v.get("transkript_kaynagi") or "onceki"
        ozet = onceki_v.get("ozet") or []
        hisseler = onceki_v.get("bahsedilen_hisseler") or []
    else:
        hatalar = []
        try:
            transkript, dil, kaynak, ozet, hisseler, bitis = gemini_transkript(en_yeni["url"], min_karakter=esik)
            if len(transkript) < esik:
                hatalar.append("gemini kisa/bos (%d)" % len(transkript))
                transkript = ""
        except Exception as e:
            hatalar.append(_hata_metni(e)[:200])
            log(hatalar[-1])
        if not transkript:  # v2.8: parcali yedek
            try:
                pmetin, pmodel, pn, pkesik = gemini_parcali(en_yeni["url"], sure_sn)
                if len(pmetin) >= esik:
                    transkript, dil, kaynak = pmetin, "tr", "gemini:%s (%d parca x %d dk)" % (pmodel, pn, PARCA_SN // 60)
                    parca_kesik = pkesik
                else:
                    hatalar.append("gemini parcali kisa/bos (%d)" % len(pmetin))
            except Exception as e:
                hatalar.append("parcali: " + _hata_metni(e)[:200])
                log(hatalar[-1])
        if not transkript:
            thata = " | ".join(hatalar) or "transkript alinamadi"

    tvar = len(transkript or "") >= esik
    kesildi = False
    if transkript and len(transkript) > TRANSKRIPT_MAX_KARAKTER:
        transkript = transkript[:TRANSKRIPT_MAX_KARAKTER]
        kesildi = True
    if bitis == "MAX_TOKENS" or parca_kesik:
        kesildi = True
    yaz({
        "uretim_zamani_utc": now_utc(),
        "kanal": CHANNEL_ADI,
        "channel_id": CHANNEL_ID,
        "video_liste_kaynagi": liste_kaynak,
        "en_yeni_video": {
            "video_id": en_yeni["video_id"],
            "baslik": en_yeni["baslik"],
            "yayin_tarihi": en_yeni["yayin_tarihi"],
            "url": en_yeni["url"],
            "aciklama": en_yeni.get("aciklama", "")[:2000],
            "transkript_dil": dil,
            "transkript_kaynagi": kaynak,
            "transkript_kesildi": kesildi,
            "sure_sn": sure_sn,
            "kisa_video": bool(sure_sn and sure_sn < KISA_VIDEO_SN),
            "transkript": transkript,
            "ozet": ozet,
            "bahsedilen_hisseler": hisseler,
        },
        "transkript_var": tvar,
        "son_basarili_utc": now_utc() if tvar else (onceki or {}).get("son_basarili_utc"),
        "son_videolar": son,
        "hata": thata,
    })


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        try:
            yaz(iskelet("beklenmeyen hata: " + anahtar_gizle(traceback.format_exc().strip().splitlines()[-1]),
                        onceki_veri()))
        except Exception:
            pass
    sys.exit(0)
