# BIST Portföy Otomasyonu — SİSTEM DURUMU (tek kaynak)

> **Son güncelleme: 22.12.2026** · Bu dosya sistemin GÜNCEL hâlinin tek kaynağıdır.
> Claude Code oturumları ve zamanlanmış görevler işe başlamadan önce bunu okur.
> Ham adres: `https://raw.githubusercontent.com/keyfizar-cell/bist-tarama/main/SISTEM_DURUMU.md`
> Buradaki bilgi bir görev talimatındaki veya başka bir sohbetten gelen dosyadaki
> bilgiyle çelişirse **bu dosya geçerlidir** (daha yenidir).

---

## 1. DEĞİŞİKLİK KURALLARI (birinin yaptığını diğeri bozmasın)

1. **Repo kodunu yalnız Claude Code oturumu değiştirir** (Alpay'ın isteğiyle). Zamanlanmış
   görevler repoya yazmaz; kod önerisini e-postayla yama olarak verir.
2. **Yama her zaman repodaki GÜNCEL dosyanın üzerine yapılır.** Önce dosyayı
   `raw.githubusercontent.com/.../main/<dosya>` adresinden çek, sürüm numarasını bu
   dosyadaki tabloyla karşılaştır. Yeni sürüm numarası buradakinden BÜYÜK olmalı.
3. **Başka bir sohbetten gelen dosya eski bir sürüme dayanıyorsa birebir kopyalanmaz**;
   yalnız yeni işlevi güncel dosyaya eklenir. Bölüm 6.2'deki kullanılmayacaklar geri getirilmez.
4. **Her değişiklikten sonra bu dosya aynı commit'te güncellenir**: Bölüm 3 sürüm tablosu
   ve Bölüm 8 değişiklik günlüğü (en yeni üstte).
5. **Zamanlanmış görev talimatları repodadır: `gorevler/*.md`** (Aşama 1, 07.11.2026). Görevin
   davranışı bu dosyalarda değiştirilir; her değişiklik commit'lenir ve `araclar/gorev_kontrol.py`
   (iş akışı "Görev Talimatı Kontrolü") geçmelidir. Görevin kendisinde yalnız kısa **İNCE BAŞLATICI**
   (metinleri: `gorevler/BASLATICILAR.md`) ve bültenlerde sondaki EK bloğu durur. Başlatıcı veya EK
   bloğu değiştirilecekse görev hemen önce `get_trigger` ile YENİDEN okunur; okunduktan sonra
   değiştiyse değişiklik iptal edilip yeni hâl üzerinden yapılır.
6. Araştırma görevi bültenlerin yalnız "═══ EK ÜCRETSİZ KAYNAK ENTEGRASYONU" bloğunu
   otomatik değiştirebilir (Alpay yetkisi, 29.09.2026). O bloktan önceki metne,
   Sağlık Nöbeti'ne ve kendi talimatına dokunmaz.
7. Tüm betiklerin ortak güvenlik ilkesi korunur: **ana taramayı asla bozmaz, her durumda
   kendi JSON dosyasını yazar, `exit(0)` ile biter.**

---

## 2. GÜNLÜK AKIŞ (hafta içi, TR saati)

```
08:00  Sabah Portföy Brifingi  ── latest.json (dünkü kapanış), kap.json, fon.json, geri_alim.json,
                                   Google Drive portföy dosyası, web → e-posta
09:30  BIST Tarama Sağlık Nöbeti (SABAH MODU) ── brifing gitti mi; gitmediyse yeniden başlatır (en çok 2 deneme, 11:30 sınırı) → push
09:37  (yalnız Pazartesi) Veri Kaynağı Alternatif Araştırması ── kaynak araştırma → (gerekirse) e-posta
18:20  Cloudflare Worker "bist-tetik" → GitHub App ile workflow_dispatch
        └─ "BIST Emir Bozkurt Taraması" (tarama.py) → data/latest.json, data/<tarih>.json, data/status.json  (~18:45 iner)
             └─ bitince (workflow_run) paralel:
                 ├─ "BIST KAP Bildirim Taraması"  (kap_tarama.py)  → data/kap.json, data/geri_alim.json
                 ├─ "BIST Fon Taraması"           (fon_tarama.py)  → data/fon.json
                 ├─ "YouTube Emir Bozkurt Takip"  (youtube_tarama.py + youtube_konuk.py + youtube_kanallar.py)
                 │                                 → data/youtube_emir.json, data/youtube_konuk.json,
                 │                                   data/youtube_kanallar.json
                 │    └─ bitince: "Sosyal Nabız" (sosyal_nabiz.py) → data/sosyal_nabiz.json
                 ├─ "Adil Değer"                  (degerleme.py) → data/adil_deger.json, data/adil_deger.csv
                 └─ "Bülten Girdisi Hazırla"      (bulten_hazirla.py; ana tarama VE KAP taraması sonrası)
                                                   → data/bulten_girdi.json
19:05  Günlük Portföy Bülteni ── tarama inene kadar 15 dk'da bir bekler (son 23:45) → e-posta
00:30  BIST Tarama Sağlık Nöbeti (AKŞAM MODU) ── akşam bülteni gitti mi; gitmediyse yeniden başlatır (en çok 2 deneme) → push
```

BIST tam gün tatillerinde görevler çalışmaz (listeler görev talimatlarında).

**Hafta sonu (08.11.2026):** "YouTube Emir Bozkurt Takip" Cumartesi ve Pazar 13:17 TR'de (10:17 UTC, `schedule`)
kendiliğinden çalışır — Gemini kotası 7 güne yayılır, Pazartesi bülteni hafta sonu videolarını özetli alır.
Ardından "Sosyal Nabız" ÇALIŞMAZ (borsa kapalı; cuma verisinin üzerine yazmasın).

---

## 3. REPO BİLEŞENLERİ — GÜNCEL SÜRÜMLER

| Bileşen | Sürüm | Tetik | Çıktı | Not |
|---|---|---|---|---|
| `tms29_duzeltme.py` ("Adil Değer Geçmiş Bant" iş akışında 2. adım) | **v1.0** | haftalık Pazar + dispatch | `tms29.json` | İş Yatırım MaliTablo (XI_29): son 12 ay net kâr (3Z) ve ertelenmiş vergi (3IC) → düzeltilmiş kâr = net kâr − ertelenmiş vergi; bir yıl önceki aynı büyüklük; düzeltilmiş ROE; brüt ve FAVÖK (3DF+4B) marjının yıllık değişimi. Net parasal pozisyon şablonda ayrı satır olmadığı için çıkarılmaz. 7 günden eski kayıtlar yenilenir, 70 dk süre bütçesi; ~3 sn/şirket |
| `faktor_skor.py` ("Adil Değer" iş akışında 2. adım) | **v1.2** | workflow_run (ana tarama) + dispatch | `faktor_skor.json`, `model_sepet.json` | Emir Bozkurt 5 faktör yönteminden uyarlama (Alpay 12.11.2026): Büyüme %40, Nakit %20, Değerleme %20, Borç %10, Momentum %10; metrikler yüzdelik (0–100), eksik = 0; banka/sigorta/aracı/GYO/gayrimenkul hariç (~506 şirket); ana liste PD ≥ 5 mlr TL. v1.1: `tms29.json` varsa düzeltilmiş (ertelenmiş vergiden arındırılmış) son 12 ay kârıyla F/K, ROE, net kâr büyümesi, nakit/kâr; büyümeye brüt ve FAVÖK marj değişimi eklendi. Net parasal pozisyon çıkarılamıyor (kısmi arındırma). Haftalık anlık görüntü → ~90 gün önceye göre sıra değişimi. Örnek model sepet: haftada bir, ana listeden 5 hisse, sektör başı ≤2, adil değerde 🔴 hariç, eşit ağırlık; tüm sepetlerin BIST100'e göre karnesi (XU100: Yahoo) |
| `araclar/koc_karnesi.py` (aynı iş akışında, agirlik-testi.yml v1.1) | **v1.0** | haftalık Cumartesi 05:41 UTC + dispatch | `koc_karnesi.json` | Koç v2: koçun kendi karnesi — git geçmişindeki adil_deger.json `one_cikanlar` (K4) ve `adaylar` (⭐) listesine GİRİŞ günleri; 20/60 iş günü sonra BIST evreni eşit ağırlıklı ortalamasına göre fazla getiri ve isabet. İlk çalışma (19.12): K4 7 gözlem, isabet %29, ort. −6,9 puan; ⭐ 15 gözlem, isabet %53, +0,2 puan |
| `araclar/tufe_cek.py` + `tufe.yml` ("TUFE Guncelle") | **v1.1** | her gün 08:23 UTC + dispatch (yalnız değişince commit) | `tufe.json`, `tufe_endeks.csv` | TCMB "Enflasyon Verileri" TÜFE tablosu (aylık/yıllık %); okunamazsa eski seri korunur. Ayrıştırma borsapy (Apache-2.0) yönteminden uyarlandı, bağımlılık yok. v1.1: `tufe_endeks.csv` — tamsayı ay başı endeks + aylık oran + 3 ay tahmin (E-Tablo IMPORTDATA için). Kullananlar: `portfoy_hesapla.py --tufe` ve "Reel Getiri" sayfası |
| `araclar/reel_getiri_apps_script.gs` | **v1.0 (yedek)** | yalnız formül sayfası bozulursa elle kurulur | portföy dosyasında "Reel Getiri" sayfası | 19.12.2026'dan asıl yol FORMÜL sayfasıdır: portföy dosyasında "Reel Getiri" + gizli "_TUFE" (IMPORTDATA `tufe_endeks.csv`); "Veri" açık alış lotları FILTER ile; Apps Script gerekmez, kendiliğinden güncellenir. Kural `portfoy_hesapla.reel()` ile aynı. Bu betik yedektir |
| `kanit_motoru.py` + `kanit.yml` ("Kanit Motoru") | **v1.2** | workflow_run (ana tarama) + dispatch | `kanit.json` | 18 teknik durumun 5 yıllık BIST sınaması (Yahoo, ~630 hisse; ertesi gün giriş, aynı gün likit evrene göre fazla getiri, aylık kümeli t; ölçütler sonuç görülmeden sabit, sonuca bakıp değiştirilmez) + hisse başına 20 günlük olağan aralık/geri çekilme, 6 ay güç, haftalık getiri. Akşam bülteni 1.6 Kanıt Masası. numpy ister |
| `piyasa_rejimi.py` (tarama.py içinden) | **v1.0** | tarama ile | `latest.json` → `rejim` | Koç v2: BIST genişliği — EMA50/SMA200 üstü oranı, 52H zirve/dibe yakın sayısı, RSI>70/<30 oranı, son 20 günün geçmişi; 🟢/🟡/🔴 etiketi (eşikler sınanmamış). Hata taramayı bozmaz |
| `araclar/agirlik_testi.py` + `agirlik-testi.yml` ("Faktor Agirlik Testi") | **v1.0** | haftalık Cumartesi 05:41 UTC + dispatch | `agirlik_testi.json` | 5 faktör ağırlıklarının geriye dönük testi: git geçmişindeki günlük faktör puanları + günlük kapanışlar → faktör sıra IC'leri ve 5 ağırlık setiyle sepet fazla getirisi (5 ve 10 işlem günü). Ağırlığı değiştirmez; karar kuralı ≥60 test günü, örtüşmeyen dönemlerin ≥%70'inde mevcudu yenme, IC farkı t≥2 |
| `degerleme_gecmis.py` + `degerleme-gecmis.yml` ("Adil Değer Geçmiş Bant") | **v1.1** | haftalık Pazar 06:17 UTC + dispatch; bitince "Adil Değer"i tetikler | `degerleme_gecmis.json` | BIST100 5 yıllık F/K ve PD/DD bandı: İş Yatırım MaliTablo (3Z net kâr, 2O özkaynak; XI_29 → UFRS) + HisseTekil yıl sonu PD. 2023+ TMS 29 nedeniyle eski yıllarla kıyas sınırlı; holdinglerde tarihsel PD/DD yöntemi olarak kullanılır |
| `degerleme.py` + `degerleme_ayar.json` + `degerleme.yml` ("Adil Değer") | **v2.3** | workflow_run (ana tarama) + dispatch | `adil_deger.json`, `adil_deger.csv` | BIST100 adil değer, tamamen otomatik (Alpay kararı: manuel varsayım yok). Veri: TradingView tarama API (USD temel veriler; tüm BIST ~620 hisse eş grup için). Yöntemler sınıfa göre ağırlıklı: göreli F/K–PD/DD–FD/FAVÖK (eş grup %25/%50/%75 → kötümser/baz/iyimser), USD DCF (Damodaran Ke: ABD 10Y + β×(olgun prim + 1,5×TR eurotahvil spread'i); döngüsellerde zirve FCF %40 kırpılır), DDM, banka/sigortada ROE ayarlı PD/DD, ters DCF. Güven marjı betaya göre %15–30. ABD 10Y (Yahoo ^TNX) ve TR USD 10Y (Bondscovery) otomatik; okunamazsa ayar dosyası. Uyarılar: değer tuzağı, döngüsel zirve, veri az. Holding net varlık değeri 2. aşamada. **v1.5 (18.12.2026):** kalite/zarar/veri az uyarıları ⚠️ taşır → ⭐ olamaz, en fazla 🟡 ("⚠ uyarılı"); yeni ⚠️: yöntem tavana dayandı, senaryo bandı yok; tek yöntem tavanı 2,0; eş grupta piyasa değeri en küçük %20 hariç; ALARK/BRYAT holding; sektör etiketi Holding/Gayrimenkul; finansalda sektör FD/FAVÖK boş. **v2.0 (18.12.2026, kaynak araştırması):** yöntemler ağırlıklı geometrik ortalamayla birleşir (tek yöntem fiyatın 0,5–2 katı arasında sınırlı → potansiyel −%50…+%100); yeni yöntem ileri F/K (analist ileri yıl HBK; varsa F/K ağırlığını paylaşır); zarar eden şirkette PD/DD hedefi eş grubun bir alt dilimi; yöntemler 3 kattan fazla ayrışırsa ⚠️ çelişki; `guven_puani` (0–100) ve analist ortalama hedefi yalnız çapraz kontrol (modele girmez); olgun piyasa primi 4,17 (Damodaran Temmuz 2026); ters DCF alt sınırı −%50. Yeni CSV sütunları en sonda (betik başlık adıyla eşlediği için betik değişmeden çalışır). **v2.1 (18.12.2026, Yaşar Erdinç + Türk akademik literatürü):** `kalite_puani` (0–100) ve `kalite_olcutleri` — Erdinç/Graham ölçütlerinden 6'sı (ROE eş grup ortancası üstü, son 12 ay kâr, özkaynak pozitif, borç/özkaynak < 1 (finansal hariç), temettü dağıtıyor, satış büyümesi piyasa ortancası üstü); ucuz görünen ve puanı 50'nin altındaki hissede ⚠️ "Kalite süzgeci zayıf"; öne çıkanlar puanına ±10 kalite katkısı; `data/kap.json`'da bedelli sermaye artırımı bildirimi varsa bilgi notu (⚠'siz). Değerleme yöntemleri ve ağırlıklar değişmedi. **v2.1.1:** TradingView sorgusuna `total_equity_fq` ve `total_revenue_yoy_growth_ttm` eklendi (v2.1 canlıda kalite puanını 4 ölçütle hesaplıyordu). **v2.2 (19.12.2026, Alpay seçimi):** BIST100'e ek olarak BIST100 dışından son 30 gün ortalama günlük işlem tutarı (`average_volume_30d_calc` × kapanış) ≥ `ek_likidite_esik_mn_tl` (50 mn TL) olanlar ve izleme listesindeki (`data/latest.json` → `watchlist_durum`) hisseler değerlenir (18.12 verisiyle 118 + 4 = 122 ek, toplam ~222); her satırda `evren` ("BIST100" / "BIST100 dışı · likit" / "BIST100 dışı · izleme listesi"), CSV'de en son sütun. Ek hisseler tüm piyasa sorgusundan (TL) gelir, analist hedefi kendi kuruyla çevrilir; BIST100 satırları değişmedi. **v2.2.1:** BIST100 dışında adil değeri hesaplanamayan satırlar (altın/endeks fonları, sertifikalar, verisi olmayan yeni şirketler) listeye girmez (19.12: 13 satır → toplam 209). Yan etkiler: `faktor_skor` model sepeti 🔴 olan BIST100 dışı hisseleri de artık eler; `degerleme_gecmis` ek hisselerin 5 yıllık bandını ilk Pazar çalışmasında çeker. Sayfa betiği `araclar/adil_deger_apps_script.gs` **v1.9** ("Endeks" sütunu, başlık; v1.8: satırları kendisi sıralar, filtre tüm sütunları kapsar, ⚠ → en fazla 🟡); tabloya elle yapıştırılır · v2.3: tavana dayanan yöntem hariç baz değer (`adil_baz_tavan_haric`) |
| `tv_tarayici.py` (TradingView tarayıcı istemcisi; tarama/degerleme/faktor_skor kullanır) | **v1.0** | — | — | stdlib `urllib`; `tradingview-screener` paketinin yerine (03.12.2026) |
| `tarama.py` + `bist-tarama.yml` ("BIST Emir Bozkurt Taraması") | — | workflow_dispatch (Cloudflare Worker, 15:20 UTC) | `latest.json`, `<tarih>.json`, `status.json` | TradingView screener birincil; yfinance/isyatirimhisse yedek. Secret: `TV_SESSIONID`. 20.11.2026: portföy listesi yok — dünkü taramada olup bugün çıkmayan kodlar (≤60) ticker ile yeniden denenir; detay analizi tüm hisselerde (100'lük Yahoo parçaları); hacim verisi yoksa tam kurulum olmaz · 19.12: `endeks.XU100` (TradingView + Yahoo karşılaştırmalı kapanış, `guncel`, `dogrulandi`) · 19.12: `rejim` (piyasa_rejimi.py) |
| `kap_tarama.py` + `kap-tarama.yml` | **v3.6** | workflow_run + dispatch | `kap.json`, `geri_alim.json` | Kümülatif geri alım: `kumulatif_kaynak` = `sirket_beyani` \| `tablo_program`. Bültene YALNIZ `sirket_beyani` yazılır; okunamayan şirkette önceki beyan `sirket_beyani_eski` etiketiyle korunur (bültene yazılmaz). Test: `testler/test_kap_tarama.py` |
| `fon_tarama.py` + `fon-tarama.yml` | v1.0 | workflow_run + dispatch | `fon.json` | tefasmak 1.0.1 (+pytefas yedek) |
| `youtube_tarama.py` | **v2.8** | workflow_run + dispatch | `youtube_emir.json` | Video listesi: kanal RSS → playlist RSS → YouTube Data API. Transkript: **yalnız Gemini** (YouTube URL, `fps=0.1`); v2.8: tam video başarısız/kısa kalırsa 10'ar dk parçalar (`startOffset/endOffset`, düz metin, en çok 6 parça) birleştirilir. Aynı video tekrar işlenmez. **v2.3 kota yedeği:** günlük kotası dolan model o çalışmada atlanır, sıradaki modelle (en sonda flash-lite) devam edilir; dakikalık sınırda 60 sn bekler. Konuk ve kanal betikleri de bunu kullanır. **v2.4 kısa yanıt yedeği:** Emir videosunda Gemini STOP ile bitip transkripti 1.000 karakterden kısa dönerse sıradaki modele (en fazla 2 ek) "tamamını yaz" vurgulu istemle geçilir, en uzunu tutulur; konuk/kanal (şemalı) çağrılar etkilenmez. **v2.5:** tercih sırası gemini-3.8-flash → 3-flash-preview → flash-latest (2.5-flash kapalı); kısa yanıttan sonraki denemeler şemasız düz metin "yalnız transkript" istemiyle, özet/hisseler ilk yanıttan korunur. **v2.6 süreye göre eşik:** video süresi Data API'den alınır; 180 sn'den kısa videoda eşik süre×8 karakter (en az 100); `en_yeni_video.sure_sn`, `kisa_video` v2.7: Gemini token kaydı (`usageMetadata` model başına → `gemini_kullanim`; modülü kullanan her betik çıkışta `GEMINI_KULLANIM` satırı basar). |
| `youtube_konuk.py` + `konuk_takip.json` | **v1.0** | aynı iş akışında 2. adım | `youtube_konuk.json` | Konuk uzmanların (şu an: Işık Ökte) son 7 gün videoları: Data API arama + Gemini; kişi başı ≤2 yeni video/çalışma, 30 gün saklama |
| `abd_fiyat.py` + `abd_semboller.json` | **v1.0** | hafta içi 07:07 ve 18:37 TR + dispatch ("ABD Fiyatlari") | `abd.json` | Twelve Data yerine: NVO, SPY, QQQ, DIA için Yahoo chart (1y günlük) → son, günlük %, 52H zirve/dip, RSI14, MACD, piyasa durumu; hatalı sembolde önceki veri `bayat` işaretiyle korunur |
| `youtube_arsiv.py` + `arsiv_takip.json` | **v1.0** | "YouTube Emir Bozkurt Takip" 4. adım | `youtube_arsiv.json` | Koç okuma programı: yeni video beklenmeyen kişilerin (şu an Yaşar Erdinç) arşiv videoları tarihten bağımsız aranır (7 günde bir, ≤50 aday, 5–240 dk), çalışma başına 1 video Gemini ile işlenir → ilkeler/özet/hisseler/konuşmacı doğrulama; işlenenler kalıcı birikir, 2 kez hata veren atlanır |
| `araclar/x_deney.py` | **v1.0** | yalnız dispatch ("X Ucretsiz Yol Deneyi") | `x_deney.json` | Hesapsız X yoklaması: oEmbed ✅ ve syndication tek tweet ✅ (URL biliniyorsa tam metin+görsel), profil akışı ❌ 429, Bluesky ❌ 403, Telegram t.me/s ✅ (15.11.2026) |
| `youtube_kanallar.py` + `kanal_takip.json` | **v1.2** | aynı iş akışında 3. adım | `youtube_kanallar.json` | 25 kanal (Finansal Özgürlük + 08.11.2026'da eklenen 26 kanaldan 24'ü; EKONOMİBİZ ve Burak Aktaş her gün yüklediği için `liste_disi`). Kanal kimliği Data API `forHandle` ile bir kez bulunur ve saklanır; liste RSS → Data API; shorts (<3 dk) ve canlı yayın elenir. **Bütçe:** çalışma başına TOPLAM ≤20 video (08.11.2026'da 10→20; gerçek kota `kota_gunlugu` ile ölçülüyor), kanallar arası sırayla (tur başına kanal başı 1, en yeni önce); işlenemeyenler `bekleyenler`'de başlık+link ile bekler. **Günlük yükleyen kuralı:** son 7 günde ≥5 uzun video yükleyen kanal `liste_disi` (işlenmez, bültene girmez); kalıcı çıkarılanlar `kanal_takip.json` → `liste_disi` dizisinde, hiç taranmaz; `zorla_takip: true` muaf. Tam transkript alınmaz (yalnız özet alanları) |
| `sosyal_nabiz.py` + `sosyal-nabiz.yml` ("Sosyal Nabız") | **v1.3** | YouTube takibi bitince (workflow_run) + dispatch | `sosyal_nabiz.json` | Ücretsiz: (1) takip edilen + son 2 günün en çok yorum alan borsa videolarının yorumlarında BIST kodu sayımı (Data API ~130 birim/gün; kelime olan kodlar yalnız #/$/"hisse" ile); (2) Gemini + Google Search ile Reddit/Ekşi/forum taraması (ücretsiz katmanda arama kotası 0 → 429 beklenir; o zaman akşam bülteni Reddit/Ekşi'yi kendi WebSearch'üyle tarar; 2.5 modelleri yeni kullanıcıya kapalı; kaynaksız sonuç atılır); (3) ipucu işareti (hacim_orani ≥2 → 🔥) ve 5/20 işlem günü getiri karnesi. Kullanıcı adı saklanmaz |
| `youtube-tarama.yml` ("YouTube Emir Bozkurt Takip") | v2.4 | workflow_run + dispatch + hafta sonu schedule (Ct/Pz 10:17 UTC) | — | Harici paket yok (yalnız standart kütüphane) |
| `gorevler/*.md` (4 görev talimatı) + `gorevler/BASLATICILAR.md` | 1 | — | — | Zamanlanmış görevler her çalışmada `main`'den çeker |
| `araclar/gorev_kontrol.py` + `gorev-kontrol.yml` ("Görev Talimatı Kontrolü") | 1 | push/PR (gorevler/**) | — | Talimat dosyalarında zorunlu ifadeler, asgari uzunluk, EK bloğu yerinde mi |
| `bulten_hazirla.py` + `bulten-hazirla.yml` ("Bülten Girdisi Hazırla") | **v1.0** | workflow_run (ana tarama, KAP) + dispatch | `bulten_girdi.json` | Aşama 2: akşam bülteninin kurallı hesapları (Emir Bozkurt 7a/7b + yakın adaylar, 7c geçmişi, BIST30, teknik plan, retail radar, geri alım özeti). Önce testler çalışır. **Bülten henüz bu dosyayı kullanmıyor** (gözlem dönemi) |
| `araclar/portfoy_hesapla.py` | **v1.2** | yalnız görev oturumunda (yerel) | yerel `/tmp` dosyası | Portföy tablosundan açık pozisyonlar, ağırlık, maliyete göre K/Z, 7c "Portföy Kâr" (kapalı ve açık lotlar ayrı). v1.1: `KOD_ESLEME` (ALTIN.S1 → ALTIN), DashBoard "Aktif Portföy" toplamı (`toplam.aktif_portfoy`, kripto dahil), DB - VEri dışı pozisyonun güncel değeri defterden. v1.2 (Koç v2): `davranis` (davranış karnesi: kazanan/kaybeden elde tutma, PGR/PLR yaklaşığı, aynı gün al-sat, işlem temposu, bulgular), `son_islemler` (7 gün, karar günlüğü), `reel` (`--tufe` ile "Veri" sayfasındaki açık alış lotlarından, her lot kendi alım tarihinden: reel %, enflasyona göre kazanç/kayıp TL, açıklanmamış aylar son oranla tahmin, `dislanan`). **Akşam bülteni 08.12.2026'dan kullanır (T1).** **Gizlilik: çıktı repoya/data/'ya yazılamaz.** |
| `araclar/bulten_olustur.py` | **v1.4** | yalnız görev oturumunda (yerel) | yerel `/tmp/tablolar.html` | Akşam bülteninin kurallı tabloları (3, 4, 7a/7b/7c, 7g, K4, K5) kompakt Gmail HTML'i olarak; model yalnız yorum bölümlerini yazar (T2–T4). Rutin KAP (kupon/itfa) katalizör sayılmaz. v1.1 (Koç v2): Bölüm 3'e "Reel (ilk alımdan)" sütunu + "Enflasyona göre" toplam satırı (reel verisi varsa); KP koç paneli (günün ipucu yer tutucusu, piyasa rejimi, portföy sağlık puanı 0–100, koç karnesi), KM haftalık karar masası (`--karar-masasi`), KK karar kartı mekanik puanı (`--karar-karti`), AY aylık karne (reel getiri, davranış, döngü termometresi; `--aylik`). Test: `testler/test_koc_v2.py` ve `testler/test_bulten_olustur.py` (kurgusal veri). **Gizlilik: çıktı repoya/data/'ya yazılamaz.** |
| `araclar/sabah_hazirla.py` | **v1.2** | yalnız görev oturumunda (yerel) | `/tmp/sabah_ozet.md`, `/tmp/sabah_parcalar.html` | Sabah brifinginin mekanik kısmı: eşik işaretleri (52H dip/zirve ≤%1, RSI<25/>75, \|gün%\|≥5, hacim ≥2x, rutin olmayan KAP) → izlenecek adayları; portföy KAP süzmesi; fon, 7.5(b) ve haftalık 7.5(c) hazır kısa HTML tabloları; `--pot` potansiyel hesabı. Test: `testler/test_sabah_hazirla.py` (kurgusal veri). **Gizlilik: çıktı yalnız /tmp.** |
| `araclar/saglik.py` + `saglik.yml` ("Sağlık Denetimi") | **v1.0** | hafta içi 21:17 UTC + dispatch | yok (adım özeti) | Sağlık Nöbeti'nin (A) tazelik, (B) kalite, (D) Actions, (E) yan dosya maddeleri (`bulten_girdi.json` dahil). Sorun varsa iş kırmızı → GitHub e-postası. Bilinçli istisna: alarm olduğu için exit(1) verir |
| `.claude/skills/keyfizar-haftalik/SKILL.md` (KeyfiZar haftalık short partisi) | **v1.4** | bulut görevi, her Pazar (Alpay onayı 19.11.2026) | özel `icerik-uretim` deposuna 7 short (4 deyim + 3 Dergi Anketi; `videolar/<no>-<ad>/`) | Kanal ayrımı (17.12): yalnız KeyfiZar stil havuzu (1–8, Lemo 9–43/60–65/70–74, 108–112), anketler Türkiye'ye özgü ve stil 112 Optik Form Testi (Revideo şablonu `sablonlar/revideo-anket/`, telemetri kapalı); Dergi Anketi seçimi (3 farklı yaş grubu Z/Y/X/57+, haftalık dönüşüm, "90'lar 2000'ler Türkiyesi" + güncel konu, uydurma istatistik yok, özet sonunda 6 anket önerisi), deyim/atasözü seçimi (yüklenenlerle çakışmaz), senaryo (uydurma köken yok), Drive'dan referans ses (depoya girmez), XTTS + Whisper, cinematic-film/HyperFrames dikey 1080x1920, 3 marka katmanı, kalite kontrolü (önce `kalite_kontrol.py`; kareye yalnız ✗ olursa, videoda en çok 1 temas kartı), `meta.json` (`yayin_zamani` ertesi günden her gün 19:00, dolu günler atlanır), `stiller.md` ✅, push, Türkçe özet. Stili Claude seçer (CLAUDE.md haftalık parti istisnası); ücretli araç ve ✦ stil yok |
| `.claude/skills/cinematic-film/scripts/xtts_say.py` + `ses_duzen.py` (XTTS seslendirme) | **v1.1** | elle / haftalık parti (e) adımı | `audio/takes/<take>.wav` | XTTS v2 + Whisper denetimi, satır başına en çok 5 tohum. v1.1: okunan metinde `KeyfiZar`/`Keyfi Zar` → tek kelime "Keyfizar" (ekleriyle, kesme işaretsiz; yalnız TTS metni, ekran/altyazı/meta değişmez); sabit "son kelime + 0,25 sn" kesimi yerine son kelimenin başından itibaren ilk ≥ 0,10 sn sessizlikte (tepeye göre −35 dB) kesim + 25 ms sönüm; kesimden sonra ses kalan (uydurma kuyruklu) tohum elenir; kesim Whisper'ın duyduğu uydurma ek kelimeye değil metnin son kelimesine bağlanır. `ses_duzen.py` yalnız numpy. Test: `testler/test_ses_duzen.py` |
| `.claude/skills/cinematic-film/scripts/kalite_kontrol.py` (short kalite kontrolü) | **v1.0** | elle / haftalık parti (f) adımı | stdout ✓/✗ + `--json` dosyası | Bir `video.mp4` + `meta.json` için: 1080x1920, 20–45 sn, −16…−12 LUFS, true peak ≤ −1 dBTP, baş/son sessizlik, siyah/donmuş kare (ffmpeg blackdetect/freezedetect), kenar 8 px bantlarında ekranda kalan kesik yazı (saniyede ~1 kare; enine iz sayımı, çerçeve çizgisi ve kamera geçişi sayılmaz), son 2 sn imza, meta alan/uzunluk/marka yazımı, sansürsüz küfür (yerleşik kök listesi + istisnalar). Yalnız ffmpeg + standart kitaplık. **Doğrulama aracıdır: sorun bulunca bilinçli olarak 1 (girdi hatasında 2) ile çıkar**; veri hattı betiklerindeki `exit(0)` kuralı buna uygulanmaz. Test: `testler/test_kalite_kontrol.py` (sentetik ffmpeg videoları; ffmpeg yoksa video testleri atlanır) |
| `testler/` + `testler.yml` ("Testler") | — | push/PR (*.py, testler/**) | — | `python -m unittest discover -s testler` |

### Secret'lar (GitHub → Settings → Secrets → Actions)
| Secret | Durum | Kullanan |
|---|---|---|
| `TV_SESSIONID` | tanımlı | tarama.py |
| `GOOGLE_API_KEY` | tanımlı (AI Studio `AQ.` anahtarı) | Gemini (her iki YouTube betiği) |
| `YOUTUBE_API_KEY` | tanımlı (07.11.2026; Google Cloud "My First Project", yalnız YouTube Data API v3 ile kısıtlı) | YouTube Data API (konuk araması + Emir RSS yedeği) |
| `GEMINI_MODEL` | opsiyonel | model zorlamak için |

---

## 4. VERİ DOSYALARI (hepsi `data/`, bot üretir, elle değiştirilmez)

| Dosya | Önemli alanlar |
|---|---|
| `latest.json`, `<tarih>.json` | `tarih`, `uretim_zamani_utc` (≥15:15 UTC = kapanış verisi), `tum_hisseler[]` (20.11.2026'dan her hissede `detay`), `hala_eksik`, `aktif_mod`, `rsi_mevcut`, `detay_sayisi`. `portfoy_bozkurt` ve `detay_kapsami` KALDIRILDI (gizlilik), `rejim{ema50_ustu_yuzde, sma200_ustu_yuzde, zirveye_yakin, dibe_yakin, rsi70_ustu_yuzde, rsi30_alti_yuzde, etiket, aciklama, ema50_degisim_5g, egilim, gecmis[]}` (19.12), `endeks.XU100{kapanis, gunluk_yuzde, onceki_kapanis, kaynak, veri_tarihi, guncel, dogrulandi, kaynak_farki_yuzde}` (19.12.2026) |
| `status.json` | son tarama: `sonuc`, `zaman_utc`, `tetik`, `url` |
| `kap.json` | son ~4 gün KAP bildirimleri, **piyasa geneli** (bildirimi olan tüm kodlar, kod başı ≤20; 20.11.2026'dan). Portföy süzmesi görevde |
| `geri_alim.json` | 01.09.2026'dan piyasa geneli geri alım; `sirketler[KOD]` (tüm şirketlerde belge detayı; `portfoyde`/`portfoy_ozet` 20.11.2026'da KALDIRILDI): `bist30`, `kumulatif_kaynak`, `kumulatif_lot`, `sermaye_orani_yuzde`, `detay_bildirim_tarih`. `kumulatif_tutar_tl` bültene YAZILMAZ |
| `fon.json` | `fonlar{KOD:{son_fiyat, fiyat_tarih, getiriler, icerik}}`, `basari_sayisi`, `hata_sayisi` |
| `youtube_emir.json` | `surum`, `transkript_var`, `son_basarili_utc`, `video_liste_kaynagi`, `en_yeni_video{baslik, yayin_tarihi, url, transkript, transkript_kaynagi, ozet, bahsedilen_hisseler}`, `hata`, `denemeler` |
| `bulten_girdi.json` | `kaynak{tarih, kapanis_verisi}`, `emir_bozkurt{7a_watchlist, 7b_diger, yakin_adaylar}`, `sinyal_gecmisi{satirlar, ozet}`, `bist30`, `teknik_plan{KOD:{giris, stop, tp1, tp2, h52_konum_yuzde, rsi, macd, tv_sinyal}}`, `retail_radar`, `geri_alim{satirlar}` (kümülatif yalnız şirket beyanıysa dolu), `hata` |
| `youtube_kanallar.json` | `kanallar{AD:{handle, channel_id, kanal_adi, not, aday_sayisi, son7_uzun_video, liste_disi, videolar[{baslik, yayin_tarihi, sure_dk, atlandi, ana_mesaj, ozet, bahsedilen_hisseler, konusmacinin_riskleri, icerik_turu, islendi_utc}], bekleyenler[], son_basarili_utc, hata}}`, `liste_disi[]`, `butce{toplam_sinir, islenen, bekleyen, kota_bitti}` |
| `youtube_konuk.json` | `kisiler{AD:{not, aday_sayisi, videolar[{baslik, kanal, kisi_konusuyor, atlandi, ozet, bahsedilen_hisseler}], son_basarili_utc, hata}}` |
| `tufe.json` | `surum`, `kaynak`, `url`, `aylik{"YYYY-AA": aylık %}`, `yillik{"YYYY-AA": yıllık %}`, `son_ay`, `ilk_ay`, `guncelleme_utc`, `hata` |
| `tufe_endeks.csv` | `yil, ay, endeks_x1e6, aylik_x10000, tahmin` (tamsayı; ilk ay endeksi 1.000.000; son açıklanan aydan sonra 3 tahmin ayı) |
| `koc_karnesi.json` | `surum`, `tarih`, `hata`, `ufuklar_is_gunu`, `anlik_gun`, `one_cikanlar`/`adaylar`{giris_sayisi, "20"/"60"{gozlem, isabet_yuzde, ort_fazla_puan, ortanca_fazla_puan, ort_getiri_yuzde}, son_girisler[{tarih, kod, fazla_20, fazla_60}]} |
| `kural_karnesi.json` | canlı sinyal defteri (yalnız ekleme; SİLİNMEZ, elle değiştirilmez): `son_gun`, `kurallar{AD:{sinyaller[{kod, sinyal, fazla20}], kontroller[], ozet{sonuclanan, ort_fazla, guven, hukum}}}` |
| `kanit.json` | `durumlar{AD:{ad, karar, "5"/"20"/"60"{gozlem, ay, ort_fazla, gecti_yuzde, t, yari1, yari2}}}`, `taban`, `aralik_carpan`, `izleme{bozkurt/guc_kirilimi:{liste, son60}}`, `canli{AD: defter özeti}`, `genislik50_yuzde`, `hisseler{KOD:{durum, aralik1, aralik20, gurultu20, guc6ay, likit, haftalik}}` |
| `degerleme_gecmis.json` | `hisseler{KOD:{grup, yillar{YYYY:{fk, pddd}}, fk_bant, pddd_bant{min, ortanca, max, n}}}` |
| `tms29.json` | `hisseler{KOD:{donem, net_kar_ttm, ertelenmis_vergi_ttm, duz_net_kar_ttm, duz_net_kar_buyume_yuzde, duz_roe_yuzde, brut_marj(_degisim_puan), favok_marj(_degisim_puan), guncelleme}}`, `kapsam`, `evren` |
| `faktor_skor.json` | `tarih`, `ana_ilk20`, `kucuk_ilk10`, `faktor_liderleri`, `en_cok_yukselen/gerileyen`, `tum{KOD:{sira, toplam, buyume, nakit, degerleme, borc, momentum, ana_liste, sira_degisim}}`, `anliklar{tarih:{KOD:sıra}}` |
| `model_sepet.json` | `sepetler[{hafta, tarih, xu100_giris, hisseler[{kod, giris, guncel, getiri_yuzde}], sepet_getiri_yuzde, xu100_getiri_yuzde, fark_puan}]`, `karne{sepet_sayisi, endeksi_gecen, ort_fark_puan}` |
| `adil_deger.json` / `adil_deger.csv` | `hisseler[{kod, sektor, sinif, kapanis, adil_kotumser/baz/iyimser, inceleme_seviyesi, guven_marji_yuzde, potansiyel_yuzde, guven_puani, kalite_puani, kalite_olcutleri, analist_hedef, analist_fark_yuzde, analist_sayisi, fk_ileri, yontem_celiski_kat, duyarlilik_ke_±2, ters_dcf_buyume_yuzde, fk/pddd/fd_favok (+ _sektor), roe, borc_ozk, fcf_kar_donusum, temettu_verimi, beta, yontemler, sonraki_bilanco, durum, uyarilar}]`, `ayar`. CSV: sayılar ×100 TAMSAYI (`_x100` sütunları); Google Sheets "Adil Değer" sayfası IMPORTDATA ile okur — sütun sırası DEĞİŞTİRİLMEZ; JSON'da `tavanli_yontemler`, `adil_baz_tavan_haric`, `potansiyel_tavan_haric_yuzde` (v2.3; CSV değişmedi) |
| `agirlik_testi.json` | `tarih`, `hata`, `setler`, `sonuc{"5","10": {test_gunu, ortusmeyen_donem, faktor_ic{f: ort_ic, isabet, t_ortusmeyen}, setler{ad: ort_ic, sepet_ort_fazla_getiri_puan, farkli_sepet_sayisi, mevcudu_yenme_orani_ortusmeyen, ic_farki_t_ortusmeyen}, karar}}` |

---

## 5. ZAMANLANMIŞ GÖREVLER

Talimat dosyaları: `gorevler/sabah_brifingi.md`, `gorevler/aksam_bulteni.md`, `gorevler/saglik_nobeti.md`,
`gorevler/veri_kaynagi_arastirma.md`. Görevlerde yalnız İNCE BAŞLATICI (+ bültenlerde EK bloğu) var.

| Görev | ID | Zaman | Okur | Yazar / yapar |
|---|---|---|---|---|
| Sabah Portföy Brifingi | `trig_01DaVTFUontesJ7gXp78zAqV` | hafta içi 08:00 TR | latest/kap/fon/geri_alim.json, Drive portföy, web, abd.json (NVO, SPY/QQQ/DIA) | e-posta |
| Günlük Portföy Bülteni | `trig_01UjjJQe3p9x4D5SZc484Ryt` | hafta içi 19:05 TR | latest/<tarih>/kap/geri_alim.json, youtube_emir.json (7d), youtube_konuk.json (7e), youtube_kanallar.json (7f), adil_deger.json (7g), Drive, web, abd.json (NVO) | e-posta (konu satırı sabit: "📊 Günlük Portföy Bülteni — GG.AA.YYYY") |
| BIST Tarama Sağlık Nöbeti | `trig_01KGyiz4sASMZ3jUXM67gce8` | hafta içi 09:30 TR (SABAH MODU) + 00:30 TR (AKŞAM MODU) (Sonnet) | yalnız Gmail gönderilmiş kutusu (24.11.2026'dan; veri denetimleri `saglik.yml`'de) | brifing/bülten gitmediyse yedek çalıştırma (en çok 2 deneme) + push |
| BIST Veri Kaynağı Alternatif Araştırması | `trig_01ViuA5ZKASerVpJMqYkoeoz` | Pazartesi 09:37 TR (Sonnet; 24.11.2026'ya kadar hafta içi her gün) | tüm data dosyaları, web, pypi/github | bültenlerin EK bloğu (otomatik), e-posta, hafıza `/areas/bist-veri-hatti-alternatifleri.md` |

**Bu repoyu kullanmayan diğer görevler** (bilgi için; talimatları görevin kendisinde, 29.11.2026):
| Görev | ID | Zaman | Model |
|---|---|---|---|
| KeyfiZar haftalık short partisi | `trig_01W6zgp7TjRtdsmWUVH5NiQ6` | Pazar 11:00 TR | Sonnet (`keyfizar-haftalik` skill'i) |
| OmniFacts haftalık bölüm partisi | `trig_01EjdqJHDrEq7bcctVtWG58k` | Pazar 10:00 TR | Sonnet |
| Haftalık angarya avı | `trig_01PzYGRLyqPJj4nevd9mKdZ1` | Pazartesi 09:00 TR | Sonnet (yalnız rapor) |
| Kişisel mevzuat takibi | `trig_01ViftHgWGMhvyaibYSmEcW2` | Pazartesi 20:47 TR | Sonnet (repoya yazmaz) |
| Sağlık Denetimi (GitHub Actions, görev değil) | `saglik.yml` | hafta içi 00:17 TR | — |

**Bağlantılar (connector):** Gerekli olanlar Gmail (hepsi), Google Drive (iki bülten), Claude Code Remote
(akşam bülteni, Sağlık Nöbeti, Araştırma). Bağlantılar yalnız claude.ai arayüzünden
düzenlenebilir (araçla değil). Twelve Data, Descript, Splice, Canva, Superhuman Docs hâlâ bülten görevlerine bağlı ama kullanılmıyor (22.12.2026); kaldırma önerilmez (6.2).

---

## 6. KARARLAR — geçerli olanlar ve kullanılmayacaklar

> Bu bölümdeki bir kararı değiştirmek Alpay'ın açık kararını ister. 6.2'dekiler geri getirilmez, yeniden önerilmez.

### 6.1 Geçerli kararlar

- **Tetik:** GitHub schedule cron yerine Cloudflare Worker + GitHub App (PAT emekli). Yeni tetik
  mimarisi önerilmez.
- **Geri alım:** kümülatif lot/oran bültene yalnız `kumulatif_kaynak == "sirket_beyani"` ise
  yazılır; `kumulatif_tutar_tl` hiç yazılmaz.
- **Sadeleştirme (24.10.2026):** fon tablosu, aracı kurum listeleri, temettü/bedelsiz/halka arz ve
  ekonomik takvim yalnız SABAH; geri alım detayı ve kapanış tablosu yalnız AKŞAM.
- **GİZLİLİK (07.11.2026):** Repo HERKESE AÇIK (görevler veriyi şifresiz raw adresinden çeker). Portföy
  verisi (pozisyon, maliyet, K/Z, hesap sahipleri) ASLA repoya, `data/` klasörüne, Actions'a, Actions
  günlüğüne, testlere veya bu belgeye yazılmaz; portföy hesabı yalnız zamanlanmış görevin kendi oturumunda
  `araclar/portfoy_hesapla.py` ile yapılır. Testler yalnız kurgusal veri kullanır. (Bu nedenle Actions için
  kurulan Google servis hesabı `GDRIVE_SA_JSON` iptal edildi.)
- **Kişisel değerler (07.11.2026):** e-posta adresi, portföy tablosu Drive kimliği ve yedek pozisyon listesi
  talimat dosyalarında `{E_POSTA}`, `{PORTFOY_DOSYA_ID}`, `{YEDEK_LISTE}` yer tutucularıyla geçer; gerçek
  değerler yalnız görevlerin GİZLİ PARAMETRELER bloğundadır (`gorevler/BASLATICILAR.md`).
  `araclar/gorev_kontrol.py` e-posta / Drive kimliği / pozisyon listesi görürse hata verir. Not: bu değerler
  07.11.2026 öğleden sonra birkaç saat talimat dosyalarında açık kaldı; git geçmişinde duruyor (geçmiş
  yeniden yazılmadı — Alpay kararı).
- **Yatırım koçu (07.11.2026):** Akşam bülteninde "🧑‍🏫 KOÇ NOTLARI" (Piyasa Pusulası'ndan sonra). Profil Alpay'ın
  Drive'ındaki **"Yatırımcı Profili (Koç)"** Google Docs belgesindedir; repo açık olduğu için içeriği repoya, `data/`'ya,
  SISTEM_DURUMU'na YAZILMAZ. Görev belgeyi başlığıyla bulur. Öğrenme: Alpay bülten/brifing e-postasına "KOÇ: …" (veya "koç …") diye yanıt verir; SORU ise ertesi akşam "❓ Sorunun yanıtı" ile cevaplanır →
  görev Gmail'de bulur → Drive aracı belge gövdesini düzenleyemediği için profili YENİ belge olarak yazar, eskisini çöpe atar.
  Koç ayrıca haftanın son iş günü videolardaki ve tanınmış yatırımcıların (son 3 ay, kaynaklı) YÖNTEMLERİNDEN en fazla 2'sini
  profilin Bölüm 7'sine [deneme] olarak ekler; Alpay'ın "KOÇ: benimse/bırak" yanıtına göre [benimsendi]/[bırakıldı] olur
  (Alpay'ın tercihi her zaman önce gelir). Notlarda bu yöntemler düşünme merceği olarak kullanılır.
  Koç ayrıca haftanın son iş günü kanıtlı en fazla 3 SİSTEM geliştirme önerisi yazar (K6, profil belgesi "8. ÖNERİ DEFTERİ"); Alpay onaylarsa Claude Code oturumunda uygulanır.
  Koç al/sat/miktar önerisi vermez; uyum, portföy bağlantısı, kör nokta, "kendine sor" türünde ≤4 kısa madde yazar.
- **Sabah brifingi tasarruf yapısı (08.12.2026, Alpay):** mekanik kısım `araclar/sabah_hazirla.py`'de; e-posta doğrudan send_message çağrısında yazılır (ara HTML dosyası yok), öznitelik tabanlı kısa tablolar, ≤30 KB; WebSearch ≤10 / WebFetch ≤12; ayrı hisse araması yalnız tetikleyicili ilk 6; 7.5(c) ve 8(D) yalnız haftanın ilk iş günü, takvim ≤7 satır. Çalışmayan kaynaklar (deneme): kap.org.tr WebFetch, fintables akış, ekonomist KAP akışı, coingecko, Trading Economics takvim.
- **Bültenlerden çıkarılan bölümler (Alpay kararları; numaralar korunur, geri getirilmez):** AKŞAM 6 (BIST 30 Günlük Görünüm), 8 (Radar Dışı Gündem), 8.5 (Sosyal & Yatırımcı Nabzı) — 12.11.2026; AKŞAM 9 (Genel Piyasa Notu) — 07.12.2026; SABAH 2 (Gece Ne Oldu) — 07.12.2026, gece verisi yalnız portföye dokunan somut hareketse "Bugün 3 Şey"de tek cümle. "Sosyal Nabız" iş akışı veri toplamaya devam eder (ipucu karnesi birikir); daha doyurucu bir kaynak/yöntem bulunursa bölüm yeniden değerlendirilir. `bulten_hazirla.py`'nin `bist30`/`retail_radar` alanları da şimdilik kullanılmıyor.
- **Sabah Bölüm 8 · Aracı kurum listeleri (07.12.2026):** en çok 3 tablo + 1 durum satırı — (A) bugün değişenler (giren/çıkan/hedef/tavsiye, son 3 iş günü, ≤12 satır), (B) portföy hissesi başına tek satır kurum görüşü, (C) tek satır kaynak durumu, (D) yalnız yeni liste yayımlanınca en iyi 10 AL. Bir hisse iki tabloda tekrar etmez.
- **Video değerlendirme (07.12.2026):** akşam 7f(B) her videoya "🧑‍🏫 Koç: ✅/➖/⚠️/❌ — gerekçe" yazar; anlamsız/saçma olan açıkça ❌ işaretlenir. Hafıza Koç profilinde: "8. KANAL KARNESİ" (kanal başına 1 satır, ≤40) ve "8.1 SINANACAK İDDİALAR" (≤20; [açık]/[tuttu]/[tutmadı]/[belirsiz]).
- **Kanıt Masası (22.12.2026):** Koç, 5 yıllık sınamada 🔴 çıkan durumu (aşırı satım, sert düşüş, yeni dip, hacimli gün) tek başına ekleme gerekçesi yapmaz; Bozkurt kurulumu "kanıt yok" (154 sinyal) — 7a/7b bilgi olarak kalır, altında sınama sonucu yazar.
- **Güç Kırılımı (22.12.2026, deneme):** 7h; Bozkurt kuralının yanına, yerine değil. 10 yıllık kıyasta (10 aday) mevcut kural 2017-23'te −1,0, 2024-26'da −0,1 puan; 50G teyidi beklemek de fayda etmedi; güç kırılımı +1,7 / +2,3 puan (t 2,2 / 1,8, kesin değil). Kural ve canlı karne başlangıcı (22.12.2026) sonuca bakılarak değiştirilmez; takip otomatik (`kural_karnesi.json`): kontrol 30/60/100/200 sonuçlanmış sinyalde, bültende 🔔 ile bildirilir. 30 sinyal güven için YETMEZ (yanılma ~%31): eleme en erken 30, "güvenilir" en erken 100. Stres sınaması: 6 komşu eşikte sonuç korunuyor (+1,4…+2,5), aynı gün rastgele güçlü hisse +0,6 (p 0,005); zayıf yan: en iyi %5 çıkınca −1,0, 5 gün geç giriş +0,9, en likit 100 hisse +0,8.
- **Adil değer (11.11.2026):** tamamen otomatik, manuel varsayım girilmez.
- **Kredi (08.12.2026 ölçümü):** biten görev oturumuna saatler sonra dönülmez (önbellek silinir, tek dönüş 3–7 $); gereken iş yeni oturumda yapılır.
- **Konuk takibi sınırı:** çalışma başına kişi başı en fazla 2 yeni video işler (`konuk_takip.json` →
  `calisma_basina_en_fazla_yeni_video`); kalanlar sonraki çalışmada işlenir.
- Alpay manuel/tekrarlayan bakımdan hoşlanmaz → bakım yükünü azaltan çözüm önceliklidir (ör. `PORTFOY_KODLARI` Secret'ı 20.11.2026'da bu yüzden iptal; portföy kodları elle listelenmez).
- **Koç v2 (19.12.2026, Alpay onayı):** puanlar ve hesaplar kodda (`piyasa_rejimi.py`, `koc_karnesi.py`, `portfoy_hesapla.py`, `bulten_olustur.py`); Opus görevi yalnız yer tutucuları doldurur ve yorum yazar, hesap tekrarlamaz.
- **Reel getiri (19.12.2026, Alpay):** "Veri" sayfasındaki AÇIK alış lotlarından, lot tarihinden bugüne birikimli TÜFE ile hesaplanır; hem portföy dosyasındaki "Reel Getiri" FORMÜL sayfasında (Apps Script yok; TÜFE `data/tufe_endeks.csv`'den IMPORTDATA) hem akşam bülteninde "Reel (ilk alımdan)" sütunu olarak gösterilir.
- **KeyfiZar / içerik kararları** (yayın düzeni, stil, ses, telif, X paylaşımı) özel `keyfizar-cell/icerik-uretim` deposunda `KARARLAR.md`'dedir; araç ret listesi orada `arac_kutuphanesi.md` Bölüm 2.

### 6.2 Kullanılmayacaklar (KALDIRILDI / SEÇİLMEDİ)

- **KALDIRILDI (22.12.2026):** "YouTube Transkript Deneyi" (`youtube_deney.py`, `youtube-deney.yml`, testleri) — amacına ulaştı: Gemini 10 dk parça yolu `youtube_tarama.py` v2.8'de yedek. Denenip çalışmayan yollar geri getirilmez: yt-dlp altyazı/ses (bulut IP engeli), Qwen DashScope, SiliconFlow, Kimi (anahtar yok), GLM Z.ai (429), DeepSeek (video/ses almıyor). `DASHSCOPE_API_KEY`, `ZAI_API_KEY`, `SILICONFLOW_API_KEY`, `MOONSHOT_API_KEY`, `DEEPSEEK_API_KEY` secret'ları artık kullanılmıyor. `data/youtube_deney.json` bot çıktısı olarak donmuş durur, okunmaz.
- **KALDIRILDI (22.12.2026):** Borsa MCP (saidsurucu) — barındırılan sunucu 18.12'den beri 503/zaman aşımı (`borsa.surucu.dev/mcp` → `503 no available server`). Yerine: XU100 `latest.json` endeks, takvim WebSearch, kripto/USDTTRY Paribu, fon `fon.json`, TL tahvil Trading Economics/BloombergHT; sabahki TL borçlanma "ilk 5" satırı kaldırıldı. Görev talimatlarına ve başlatıcılara geri ekleme.
- **KALDIRILDI (03.12.2026):** `tradingview-screener` pip paketi — PyPI'dan ve GitHub'dan silindi (02.12 tarama kurulumda düştü). Yerine repodaki `tv_tarayici.py`; paketi iş akışlarına geri ekleme.
- **KALDIRILDI (13.11.2026):** Twelve Data bağlayıcısı (bültenlerde bağlı değildi). NVO ve SPY/QQQ/DIA `abd_fiyat.py` (Yahoo) → `data/abd.json`; geri getirme.
- **KALDIRILDI (06.11.2026):** `youtube-transcript-api` ve Webshare/genel proxy ile transkript
  yolu. GitHub Actions IP'lerinden her seferinde RequestBlocked/429 veriyordu. Transkript yalnız
  Gemini ile alınır. `pip install youtube-transcript-api` ve `WEBSHARE_*`/`YT_PROXY_URL` env
  satırları iş akışına geri eklenmez.
- **Kullanılmayan secret'lar:** `WEBSHARE_PROXY_USERNAME/PASSWORD`, `PORTFOY_KODLARI`, `GDRIVE_SA_JSON` ve deney anahtarları (yukarıda) — GitHub'dan silinebilir, iş akışına geri eklenmez.
- **ÇALIŞMIYOR (12.11.2026):** TEFAS ve fonlarca Google Apps Script'ten okunamaz; tablo fon fiyatını GitHub `fon.json`'dan, altını Mynet'ten alır.
- **SEÇİLMEDİ:** ücretli Residential proxy, YouTube çerezi (hesap ban riski).
- **SEÇİLMEDİ (15.11.2026):** Panniantong/Agent-Reach (X/Reddit için kullanıcının Chrome oturum çerezlerini kopyalayan yerel tarayıcı sarmalayıcısı; X kanalı "deneysel"; GitHub Actions/bulut oturumunda çalışmaz; YouTube altyazısı yt-dlp → bulut IP engeli). Çerez yolu zaten SEÇİLMEDİ.
- **SEÇİLMEDİ (14.11.2026):** Apify MCP (kullanıma göre ücretli; kurulmadı). Genel kural: ücretli araçlar Alpay onayı olmadan kurulmaz (CLAUDE.md).
- **Sosyal medya (07.11.2026):** X/Twitter kazınamaz; resmî X API ücretli (okunan gönderi başı ~$0,005), Grok `x_search`
  ücretli (~$5/1.000 arama) → Alpay kararıyla ŞİMDİLİK YOK (istenirse `XAI_API_KEY` ile eklenebilir). Reddit girişsiz okuma
  403, API onay istiyor → KULLANILMAZ; Reddit/Ekşi/forumlar Gemini + Google Search ile dolaylı taranır.
- **SEÇİLMEDİ (19.12.2026):** Koç v2 önerilerinden "stres testi" (portföyün kriz senaryolarında sınanması) — Alpay seçmedi; yeniden önerilmez.
- **SEÇİLMEDİ (29.11.2026):** görevlerden gereksiz bağlantıları kaldırmak — claude.ai görev ekranında seçenek yok, araçla da değişmiyor; araçlar gerektiğinde yüklendiği için etkisi küçük. Bir daha önerilmez.

---

## 7. AÇIK KONULAR

1. Geri alım belgesi okunamayan kodlar: VAKBN, GARAN, GUBRF, SAHOL (`detay_durum: satir_yok`).
2. **X/Twitter (ücretsiz yol, 15.11.2026):** Alpay'dan takip edilecek X hesap listesi BEKLENİYOR (şu an yalnız @borsacoo → borsacoo.com aynası EK'te). Liste gelince her hesap için Telegram/web aynası aranır; bulunanlar için Actions'ta günlük okuma adımı kurulur. Ücretli X API / Grok onaysız eklenmez.

3. **Koç okuma programı — Yaşar Erdinç (14.11.2026):** `youtube_arsiv.py` günde 1 arşiv videosu (18 aday, ~3 hafta) + akşam K2.6 günde 1 yazı + Araştırma (I) ayın 3. haftası "kıyıda köşede" kaynaklar. Program bitince (kalan_aday=0) haftada bir hatırlatma moduna geçer.


---

## 8. DEĞİŞİKLİK GÜNLÜĞÜ (en yeni üstte)

> Son 15 kayıt burada; daha eskileri `arsiv/DEGISIKLIK_GUNLUGU.md` (okuma maliyeti için taşındı, 28.11.2026).

| Tarih | Ne değişti | Kim |
|---|---|---|
| 22.12.2026 | **Güç Kırılımı güvenilirlik takibi** (Alpay isteği "geçmişe dönük güvenilirliği sen sorgula, takip et, sonucu bildir"): stres sınaması; `kanit_motoru.py` v1.2 canlı defter `kural_karnesi.json` (önceki canlı karne 60 günden eski sinyali unutuyordu), güven yüzdesi, hüküm ve kontrol noktaları; `bulten_olustur.py` v1.4 🔔 bildirim ve zayıf yanlar satırı; +3 test | Claude Code |
| 22.12.2026 | **Bozkurt kuralı karnesi + Güç Kırılımı** (Alpay isteği "borsa görevlerini geliştir, Emir Bozkurt sistemindeki eksikleri gider"): `kanit_motoru.py` v1.1 (canlı izleme, günlük bant), `bulten_olustur.py` v1.3 (kural karnesi, 7h), `sabah_hazirla.py` v1.2 (`<!--BANT-->` bugünün olağan bandı), Araştırma (J) Kural Laboratuvarı (ayda bir sınanabilir fikir); +3 test | Claude Code |
| 22.12.2026 | **Kanıt Masası** (Alpay isteği "daha yaratıcı geliştirmeler, daha çok ipucu, alım satım kararıma yardımcı ol"): `kanit_motoru.py` v1.0 + `kanit.yml` + 6 test; `bulten_olustur.py` v1.2 `--kanit` (BOLUM:KN terazi, bağımsız bahis sayısı, portföy dışı inceleme listesi; 7a/7b altına ve karar kartına geçmiş sınama) + 4 test; akşam talimatı 1.6, K3.5 ve K7; `saglik.py` kanit bayatlık denetimi | Claude Code |
| 22.12.2026 | **Karar hafızası eki:** 6.1'e Koç v2 (hesap kodda) ve Reel getiri (açık lotlar, formül sayfası + bülten sütunu); 6.2'ye stres testi SEÇİLMEDİ. İçerik kararları icerik-uretim `KARARLAR.md`'ye eklendi (Rhubarb, Shorts güvenli bölge, stdlib test, video numarası). | Claude |
| 22.12.2026 | **Karar hafızası tamamlandı** (Alpay isteği "kararları sakla, kullanmayacaklarımızı da sakla, gereksizden kurtul"): 6.1'e günlükte kalmış kararlar eklendi (07.12 sabah 2 ve akşam 9 kaldırması tek "çıkarılan bölümler" maddesinde, sabah 8 aracı kurum yapısı, video değerlendirme hafızası, adil değer manuel varsayım yok, kredi/oturuma dönme, PORTFOY_KODLARI iptali); 6.2'ye kullanılmayan secret'lar ve TEFAS/Apps Script engeli; Bölüm 3'ten WEBSHARE satırı, §7'den kapanan deney maddesi, §5'ten yinelenen bağlantı notu çıktı | Claude Code |
| 22.12.2026 | **Transkript deneyi kaldırıldı, parçalı Gemini ana hatta** (Alpay kararı "deneyi kaldır ve taşı"): `youtube_tarama.py` v2.8 — `gemini_transkript` hata verir ya da eşik altında kalırsa `gemini_parcali` (10 dk parçalar, her parça için ilk çalışan model, 503 kota sayılmaz, 429'da model bırakılır, parça alınamazsa durur + `transkript_kesildi`). Kaynak etiketi `gemini:<model> (N parca x 10 dk)`. `youtube_deney.py`, `youtube-deney.yml`, `test_youtube_deney.py` (8 test, kaldırılan koda ait; parça planı testi taşındı) silindi; 4 yeni test (ofset/503, parça durması, ana hat bağlantısı). `veri_kaynagi_arastirma.md` 3b kapatıldı | Claude Code |
| 22.12.2026 | **Borsa MCP kaldırıldı** (Alpay isteği "çalışmıyorsa kaldıralım"): `sabah_brifingi.md` madde 8/1/5/7.5(a,c)/11, `aksam_bulteni.md` T6 ve kripto satırı, `BASLATICILAR.md` sabah madde 5, iki görevin başlatıcısı (`update_trigger`: TASARRUF 5 ve EK bloğunda fon/takvim/kripto satırları) ve `sabah_hazirla.py` v1.1 (TL_ILK5 satırı ve MCP metinleri). CoinGecko akşam talimatından da çıkarıldı (sabahta zaten "çalışmayan"). Tarama: Actions'ta 2 haftada kalıcı hata yok (22.12 Sağlık Denetimi, Gemini 503 geçici); kullanılmayan bağlayıcılar (Twelve Data vb.) görevlerde bağlı → arayüzden çıkarılmalı | Claude Code |
| 22.12.2026 | **Doğrulama (önceki kaydın açıkları)** (Alpay isteği "bunları dene"): (1) 18.12 akşam bülteni (16:14 UTC gönderim, Gmail'de Çöp'te) KRDMD'yi 36,41 / 38,44 / 58,15 TL, inceleme 32,67 verdi = v2.0 ara dosyası (76f463b) birebir → kök neden doğrulandı. (2) Borsa MCP: 18.12 bülteninde 503, 21–22.12 `CONNECT_TIMEOUT`, 22.12 bu oturumda `get_quote` 60 sn zaman aşımı; saidsurucu/borsa-mcp son commit 24.09.2026, Aralık'ta kesinti issue'su yok (tek güncellenen #16 spec uyumluluğu) ama barındırılan uç doğrudan yoklandı (ortama `borsa.surucu.dev` izni eklendi, Alpay onayı): `POST /mcp initialize` → 1. deneme 40 sn zaman aşımı, 2. deneme `503 no available server` → **sunucu tarafında kesinti** (yük dengeleyicinin arkasında çalışan sunucu yok); bizim yapılandırmamızla ilgili değil, yedekler devrede. (3) Paribu yedeği çalışıyor: 18.12 bülteni MCP yokken kripto ve USD/TRY'yi Paribu (AVAX için Paratic) sayfalarından aldı | Claude Code |
| 22.12.2026 | **KRDMD adil değer "sıçraması" + Borsa MCP yedek yolu** (Alpay isteği): KRDMD baz adil değeri 18.12 son çalışmada (v2.1, 16:11 UTC) zaten 52,75 TL; 21.12'de 52,88 (+%0,2, fiyat 35,04→35,32). Bültendeki 38,44 TL, 18.12'deki geliştirme ara çalışmasından (v2.0, 15:51 UTC; KRDMD ve AKSA'da DCF/FD-FAVÖK/F/K düşmüştü, v2.1'de düzeldi) geliyor — 18.12 akşam bülteni ~16:05 UTC'de o ara dosyayı okumuş olmalı (e-postadan doğrulanmadı). Girdi değişmedi, veri hatası değil → `degerleme.py`'ye kod eklenmedi ("önceki değeri koru" koruması 18.12'deki düzeltmeyi ve 20.12 v2.3 `tarihsel_pddd` eklemesini de dondururdu). Tarama: 18.12 son → 21.12 arası 208 ortak hissede |Δbaz| ≥ %25 yok; 20.12'de HEDEF/TEHOL/USHOL +%30–40 v2.3 yöntem eklemesi (kasıtlı). Borsa MCP bu oturumda da zaman aşımı verdi; `sabah_brifingi.md` madde 8 ve `aksam_bulteni.md` T6'ya MCP yok/hata durumunda 1 yeniden deneme + açık yedekler (XU100 `latest.json` endeks, takvim WebSearch, kripto Paribu, fon `fon.json`, TL ilk 5 "veri yok") eklendi. GitHub'daki saidsurucu/borsa-mcp deposu bu oturumun erişim kapsamı dışında, genel kesinti doğrulanmadı | Claude Code |
| 22.12.2026 | **Açık konu doğrulaması** (Alpay isteği "doğrula"): Yatırım koçu çalışıyor — 21.12 akşam bülteni çalışmasında profil Drive'da okunup yeni belge olarak yazıldı, iddialar sonuçlandırıldı (GESAN tutmadı, NVO belirsiz), karar günlüğü açıldı → §7'den çıktı. Sağlık Nöbeti SABAH MODU 22.12 06:33 UTC'de doğru modu seçti, brifingi buldu ve bitti → §7'den çıktı | Claude Code |
| 22.12.2026 | **Karar düzeni** (Alpay isteği "kararları sakla, kullanmayacaklarımızı da sakla, gereksizden kurtul"): Bölüm 6 → 6.1 Geçerli kararlar / 6.2 Kullanılmayacaklar; §7'deki kapanan maddeler (1, 4) silindi, karar olanlar (akşam bülteninden çıkarılanlar, konuk sınırı, bağlantı kaldırma) 6'ya taşındı; Twelve Data üç yerde tekrarlanıyordu → tek madde. Bölüm 3 tablosuna birleştirmede karışan satırlar onarıldı (koc_karnesi/agirlik_testi/youtube_kanallar çıktı sütunları kaymıştı; veri dosyası satırları Bölüm 4'e taşındı, eski yinelenen youtube_kanallar satırı silindi). İçerik kararları özel `icerik-uretim/KARARLAR.md`'ye | Claude Code |
| 21.12.2026 | **İçerik araç kütüphanesi** (Alpay isteği): `keyfizar-icerik` skill'ine "Araç seçimi" maddesi; özel `icerik-uretim`'de `arac_kutuphanesi.md` (iş → en uygun ücretsiz araç, alınmayanlar, sürüm takibi), `sablonlar/konusan-karakter` (rough.js + sesten ağız şekli, test), stil 113–115 (konuşan karakter, elle çizim, Manim). Yeni haftalık görev "İçerik araç kütüphanesi – haftalık tarama" (Perşembe 14:23, Sonnet): sürüm takibi + yeni ücretsiz araç taraması, lisans kontrolü. | Claude |
| 19.12.2026 | **Reel Getiri formül sayfası** (Alpay isteği "kurulumu sen yap"): `tufe_cek.py` v1.1 → `data/tufe_endeks.csv`; portföy dosyasına "Reel Getiri" + gizli "_TUFE" sayfası E-Tablolar bağlayıcısıyla formül olarak kuruldu (Apps Script yapıştırmaya gerek yok) | Claude (Alpay isteği) |
| 19.12.2026 | **Koç v2 — puanlayan koç** (Alpay onayı; 10 öğe): `piyasa_rejimi.py` v1.0 (latest.json `rejim`; bugün hisselerin %10'u 50G üstünde → 🔴), `araclar/koc_karnesi.py` v1.0 (agirlik-testi.yml v1.1'de haftalık; K4 seçimlerinin 20 günlük isabeti %29), `portfoy_hesapla.py` v1.2 (davranış karnesi, son işlemler, reel getiri), `bulten_olustur.py` v1.1 (Koç Paneli: günün ipucu + rejim + sağlık puanı + koç karnesi; Cuma karar masası; karar kartı; aylık karne + döngü termometresi). `aksam_bulteni.md` T8 + 1.5 + K7–K11 (karar günlüğü süreç/sonuç 2×2 puanı, koç öneri karnesi, aylık karne günü). Stres testi seçilmedi. **Reel getiri (Alpay isteği):** `araclar/tufe_cek.py` + `tufe.yml` (data/tufe.json), "Veri" açık lotlarından ilk alımdan bu yana reel getiri/kayıp — bülten 3. bölüm ve kripto tablosunda sütun, portföy dosyasında "Reel Getiri" sayfası (`reel_getiri_apps_script.gs`). Testler 204/204 | Claude (Alpay isteği) |
| 19.12.2026 | Koç önerileri H51-1/2/3 (Alpay isteği): (1) `tarama.py` latest.json'a `endeks.XU100` — iki kaynak karşılaştırmalı BIST100 kapanışı, akşam bülteni başlık/Pusula önce bunu kullanır; (2) `araclar/agirlik_testi.py` + haftalık iş akışı: 5 faktör ağırlıklarının geriye dönük testi (ilk çalışma: 21 test günü, momentum IC 0,17, mevcut sepet evren ortalamasını 5 günde +1,2 puan geçti; veri yetersiz → ağırlık değişmedi), bülten K6 ağırlık önerisini yalnız test "değişiklik önerilir" derse yapar; (3) `degerleme.py` v2.3: tavanlı yöntem hariç baz değer (JSON + uyarı metni + bülten 7g) | Claude (Alpay isteği) |
