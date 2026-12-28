# BIST Portföy Otomasyonu — SİSTEM DURUMU (tek kaynak)

> **Son güncelleme: 28.12.2026** · Bu dosya sistemin GÜNCEL hâlinin tek kaynağıdır.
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
| `araclar/koc_karnesi.py` (aynı iş akışında, agirlik-testi.yml v1.1) | **v1.1** | haftalık Cumartesi 05:41 UTC + dispatch | `koc_karnesi.json` | Koç v2: koçun kendi karnesi — git geçmişindeki adil_deger.json `one_cikanlar` (K4) ve `adaylar` (⭐) listesine GİRİŞ günleri; 20/60 iş günü sonra BIST evreni eşit ağırlıklı ortalamasına göre fazla getiri ve isabet. İlk çalışma (19.12): K4 7 gözlem, isabet %29, ort. −6,9 puan; ⭐ 15 gözlem, isabet %53, +0,2 puan |
| `araclar/tufe_cek.py` + `tufe.yml` ("TUFE Guncelle") | **v1.1** | her gün 08:23 UTC + dispatch (yalnız değişince commit) | `tufe.json`, `tufe_endeks.csv` | TCMB "Enflasyon Verileri" TÜFE tablosu (aylık/yıllık %); okunamazsa eski seri korunur. Ayrıştırma borsapy (Apache-2.0) yönteminden uyarlandı, bağımlılık yok. v1.1: `tufe_endeks.csv` — tamsayı ay başı endeks + aylık oran + 3 ay tahmin (E-Tablo IMPORTDATA için). Kullananlar: `portfoy_hesapla.py --tufe` ve "Reel Getiri" sayfası |
| `araclar/reel_getiri_apps_script.gs` | **v1.0 (yedek)** | yalnız formül sayfası bozulursa elle kurulur | portföy dosyasında "Reel Getiri" sayfası | 19.12.2026'dan asıl yol FORMÜL sayfasıdır: portföy dosyasında "Reel Getiri" + gizli "_TUFE" (IMPORTDATA `tufe_endeks.csv`); "Veri" açık alış lotları FILTER ile; Apps Script gerekmez, kendiliğinden güncellenir. Kural `portfoy_hesapla.reel()` ile aynı. Bu betik yedektir |
| `kanit_motoru.py` + `kanit.yml` ("Kanit Motoru") | **v1.6** | workflow_run (ana tarama) + dispatch | `kanit.json` | 18 teknik durumun 5 yıllık BIST sınaması (Yahoo, ~630 hisse; ertesi gün giriş, aynı gün likit evrene göre fazla getiri, aylık kümeli t; ölçütler sonuç görülmeden sabit, sonuca bakıp değiştirilmez) + hisse başına 20 günlük olağan aralık/geri çekilme, 6 ay güç, haftalık getiri. Akşam bülteni 1.6 Kanıt Masası. numpy ister. v1.3: `model_izleme` (Chronos-2 izlemesinin son kontrol noktası). v1.6: v1.4–1.5'te sınanan düşük fiyat kuralı çıkarıldı (6.2), hesap v1.3 ile aynı |
| `araclar/model_izleme.py` + `model-izleme.yml` ("Model Izleme") | **v1.0** | haftalık Cumartesi 06:23 UTC + dispatch | `model_izleme.json` | Chronos-2 (Amazon, Apache-2.0, CPU) tahminlerinin SESSİZ canlı izlemesi: likit BIST evreni, haftada bir değişmez kayıt, 20 iş günü sonra ölçüm. Karar yalnız 26/52/78 sonuçlanmış haftada (kural dosyanın başında, sonuçtan önce yazıldı). Bültene girmez; yalnız kontrol haftasında Koç Paneli'nde 🔔 kutusu. Model sürümü ve sha256 sabit |
| `araclar/depo_radari.py` + `depo_radari_ayar.json` + `depo-radari.yml` ("Depo Radari") | **v1.0** | haftalık Pazar 21:41 UTC + dispatch | `depo_radari.json` | GitHub araması (~30 sorgu, köklü + yeni) ve Hugging Face'ten borsa işine yarayabilecek araçların haftalık kısa listesi (yerel 4, yükselen 8, köklü 8, model 3). Her depo bir kez listelenir; bu belgede adı geçen (karar verilmiş) depo hiç listelenmez; çatalı olmayan şişirilmiş depolar ve uygunsuz içerik elenir. Araştırma görevi (H) okur. OmniFacts deposu aynı betiği kendi ayarıyla çalıştırır (dosya kopyalanmaz) |
| `piyasa_rejimi.py` (tarama.py içinden) | **v1.0** | tarama ile | `latest.json` → `rejim` | Koç v2: BIST genişliği — EMA50/SMA200 üstü oranı, 52H zirve/dibe yakın sayısı, RSI>70/<30 oranı, son 20 günün geçmişi; 🟢/🟡/🔴 etiketi (eşikler sınanmamış). Hata taramayı bozmaz |
| `araclar/agirlik_testi.py` + `agirlik-testi.yml` ("Faktor Agirlik Testi") | **v1.0** | haftalık Cumartesi 05:41 UTC + dispatch | `agirlik_testi.json` | 5 faktör ağırlıklarının geriye dönük testi: git geçmişindeki günlük faktör puanları + günlük kapanışlar → faktör sıra IC'leri ve 5 ağırlık setiyle sepet fazla getirisi (5 ve 10 işlem günü). Ağırlığı değiştirmez; karar kuralı ≥60 test günü, örtüşmeyen dönemlerin ≥%70'inde mevcudu yenme, IC farkı t≥2 |
| `degerleme_gecmis.py` + `degerleme-gecmis.yml` ("Adil Değer Geçmiş Bant") | **v1.1** | haftalık Pazar 06:17 UTC + dispatch; bitince "Adil Değer"i tetikler | `degerleme_gecmis.json` | BIST100 5 yıllık F/K ve PD/DD bandı: İş Yatırım MaliTablo (3Z net kâr, 2O özkaynak; XI_29 → UFRS) + HisseTekil yıl sonu PD. 2023+ TMS 29 nedeniyle eski yıllarla kıyas sınırlı; holdinglerde tarihsel PD/DD yöntemi olarak kullanılır |
| `degerleme.py` + `degerleme_ayar.json` + `degerleme.yml` ("Adil Değer") | **v2.4** | workflow_run (ana tarama) + dispatch | `adil_deger.json`, `adil_deger.csv` | BIST100 adil değer, tamamen otomatik (Alpay kararı: manuel varsayım yok). Veri: TradingView tarama API (USD temel veriler; tüm BIST ~620 hisse eş grup için). Yöntemler sınıfa göre ağırlıklı: göreli F/K–PD/DD–FD/FAVÖK (eş grup %25/%50/%75 → kötümser/baz/iyimser), USD DCF (Damodaran Ke: ABD 10Y + β×(olgun prim + 1,5×TR eurotahvil spread'i); döngüsellerde zirve FCF %40 kırpılır), DDM, banka/sigortada ROE ayarlı PD/DD, ters DCF. Güven marjı betaya göre %15–30. ABD 10Y (Yahoo ^TNX) ve TR USD 10Y (Bondscovery) otomatik; okunamazsa ayar dosyası. Uyarılar: değer tuzağı, döngüsel zirve, veri az. Holding net varlık değeri 2. aşamada. **v1.5 (18.12.2026):** kalite/zarar/veri az uyarıları ⚠️ taşır → ⭐ olamaz, en fazla 🟡 ("⚠ uyarılı"); yeni ⚠️: yöntem tavana dayandı, senaryo bandı yok; tek yöntem tavanı 2,0; eş grupta piyasa değeri en küçük %20 hariç; ALARK/BRYAT holding; sektör etiketi Holding/Gayrimenkul; finansalda sektör FD/FAVÖK boş. **v2.0 (18.12.2026, kaynak araştırması):** yöntemler ağırlıklı geometrik ortalamayla birleşir (tek yöntem fiyatın 0,5–2 katı arasında sınırlı → potansiyel −%50…+%100); yeni yöntem ileri F/K (analist ileri yıl HBK; varsa F/K ağırlığını paylaşır); zarar eden şirkette PD/DD hedefi eş grubun bir alt dilimi; yöntemler 3 kattan fazla ayrışırsa ⚠️ çelişki; `guven_puani` (0–100) ve analist ortalama hedefi yalnız çapraz kontrol (modele girmez); olgun piyasa primi 4,17 (Damodaran Temmuz 2026); ters DCF alt sınırı −%50. Yeni CSV sütunları en sonda (betik başlık adıyla eşlediği için betik değişmeden çalışır). **v2.1 (18.12.2026, Yaşar Erdinç + Türk akademik literatürü):** `kalite_puani` (0–100) ve `kalite_olcutleri` — Erdinç/Graham ölçütlerinden 6'sı (ROE eş grup ortancası üstü, son 12 ay kâr, özkaynak pozitif, borç/özkaynak < 1 (finansal hariç), temettü dağıtıyor, satış büyümesi piyasa ortancası üstü); ucuz görünen ve puanı 50'nin altındaki hissede ⚠️ "Kalite süzgeci zayıf"; öne çıkanlar puanına ±10 kalite katkısı; `data/kap.json`'da bedelli sermaye artırımı bildirimi varsa bilgi notu (⚠'siz). Değerleme yöntemleri ve ağırlıklar değişmedi. **v2.1.1:** TradingView sorgusuna `total_equity_fq` ve `total_revenue_yoy_growth_ttm` eklendi (v2.1 canlıda kalite puanını 4 ölçütle hesaplıyordu). **v2.2 (19.12.2026, Alpay seçimi):** BIST100'e ek olarak BIST100 dışından son 30 gün ortalama günlük işlem tutarı (`average_volume_30d_calc` × kapanış) ≥ `ek_likidite_esik_mn_tl` (50 mn TL) olanlar ve izleme listesindeki (`data/latest.json` → `watchlist_durum`) hisseler değerlenir (18.12 verisiyle 118 + 4 = 122 ek, toplam ~222); her satırda `evren` ("BIST100" / "BIST100 dışı · likit" / "BIST100 dışı · izleme listesi"), CSV'de en son sütun. Ek hisseler tüm piyasa sorgusundan (TL) gelir, analist hedefi kendi kuruyla çevrilir; BIST100 satırları değişmedi. **v2.2.1:** BIST100 dışında adil değeri hesaplanamayan satırlar (altın/endeks fonları, sertifikalar, verisi olmayan yeni şirketler) listeye girmez (19.12: 13 satır → toplam 209). **v2.3.1 (22.12.2026):** "Son 12 ay zarar" uyarısı ve kalite "kâr" ölçütü TTM hisse başı kâra bakar (`earnings_per_share_diluted_ttm` → F/K > 0 → mali yıl `net_income`); TradingView `net_income` son mali yıldır. Yan etkiler: `faktor_skor` model sepeti 🔴 olan BIST100 dışı hisseleri de artık eler; `degerleme_gecmis` ek hisselerin 5 yıllık bandını ilk Pazar çalışmasında çeker. Sayfa betiği `araclar/adil_deger_apps_script.gs` **v1.9** ("Endeks" sütunu, başlık; v1.8: satırları kendisi sıralar, filtre tüm sütunları kapsar, ⚠ → en fazla 🟡); tabloya elle yapıştırılır · v2.3: tavana dayanan yöntem hariç baz değer (`adil_baz_tavan_haric`) |
| `tv_tarayici.py` (TradingView tarayıcı istemcisi; tarama/degerleme/faktor_skor kullanır) | **v1.0** | — | — | stdlib `urllib`; `tradingview-screener` paketinin yerine (03.12.2026) |
| `tarama.py` + `bist-tarama.yml` ("BIST Emir Bozkurt Taraması") | — | workflow_dispatch (Cloudflare Worker, 15:20 UTC) | `latest.json`, `<tarih>.json`, `status.json` | TradingView screener birincil; yfinance/isyatirimhisse yedek. Secret: `TV_SESSIONID`. 20.11.2026: portföy listesi yok — dünkü taramada olup bugün çıkmayan kodlar (≤60) ticker ile yeniden denenir; detay analizi tüm hisselerde (100'lük Yahoo parçaları); hacim verisi yoksa tam kurulum olmaz · 19.12: `endeks.XU100` (TradingView + Yahoo karşılaştırmalı kapanış, `guncel`, `dogrulandi`) · 19.12: `rejim` (piyasa_rejimi.py) |
| `kap_tarama.py` + `kap-tarama.yml` | **v3.8** | workflow_run + dispatch | `kap.json`, `geri_alim.json` | Kümülatif geri alım: `kumulatif_kaynak` = `sirket_beyani` \| `tablo_program`. Bültene YALNIZ `sirket_beyani` yazılır; okunamayan şirkette önceki beyan `sirket_beyani_eski` etiketiyle korunur (bültene yazılmaz). Test: `testler/test_kap_tarama.py`. v3.7: PDF indirilemezse (hız sınırı) bildirim KAP'ın ekrandaki gövdesinden okunur (PDF → HTML → Word) |
| `fon_tarama.py` + `fon-tarama.yml` | v1.0 | workflow_run + dispatch | `fon.json` | tefasmak 1.0.1 (+pytefas yedek) |
| `youtube_tarama.py` | **v2.8** | workflow_run + dispatch | `youtube_emir.json` | Video listesi: kanal RSS → playlist RSS → YouTube Data API. Transkript: **yalnız Gemini** (YouTube URL, `fps=0.1`); v2.8: tam video başarısız/kısa kalırsa 10'ar dk parçalar (`startOffset/endOffset`, düz metin, en çok 6 parça) birleştirilir. Aynı video tekrar işlenmez. **v2.3 kota yedeği:** günlük kotası dolan model o çalışmada atlanır, sıradaki modelle (en sonda flash-lite) devam edilir; dakikalık sınırda 60 sn bekler. Konuk ve kanal betikleri de bunu kullanır. **v2.4 kısa yanıt yedeği:** Emir videosunda Gemini STOP ile bitip transkripti 1.000 karakterden kısa dönerse sıradaki modele (en fazla 2 ek) "tamamını yaz" vurgulu istemle geçilir, en uzunu tutulur; konuk/kanal (şemalı) çağrılar etkilenmez. **v2.5:** tercih sırası gemini-3.8-flash → 3-flash-preview → flash-latest (2.5-flash kapalı); kısa yanıttan sonraki denemeler şemasız düz metin "yalnız transkript" istemiyle, özet/hisseler ilk yanıttan korunur. **v2.6 süreye göre eşik:** video süresi Data API'den alınır; 180 sn'den kısa videoda eşik süre×8 karakter (en az 100); `en_yeni_video.sure_sn`, `kisa_video` v2.7: Gemini token kaydı (`usageMetadata` model başına → `gemini_kullanim`; modülü kullanan her betik çıkışta `GEMINI_KULLANIM` satırı basar). |
| `youtube_konuk.py` + `konuk_takip.json` | **v1.0** | aynı iş akışında 2. adım | `youtube_konuk.json` | Konuk uzmanların (şu an: Işık Ökte) son 7 gün videoları: Data API arama + Gemini; kişi başı ≤2 yeni video/çalışma, 30 gün saklama |
| `abd_fiyat.py` + `abd_semboller.json` | **v1.1** | hafta içi 07:07 ve 18:37 TR + dispatch ("ABD Fiyatlari") | `abd.json` | Twelve Data yerine: NVO, SPY, QQQ, DIA için Yahoo chart (1y günlük) → son, günlük %, 52H zirve/dip, RSI14, MACD, piyasa durumu; hatalı sembolde önceki veri `bayat` işaretiyle korunur |
| `youtube_arsiv.py` + `arsiv_takip.json` | **v1.0** | "YouTube Emir Bozkurt Takip" 4. adım | `youtube_arsiv.json` | Koç okuma programı: yeni video beklenmeyen kişilerin (şu an Yaşar Erdinç) arşiv videoları tarihten bağımsız aranır (7 günde bir, ≤50 aday, 5–240 dk), çalışma başına 1 video Gemini ile işlenir → ilkeler/özet/hisseler/konuşmacı doğrulama; işlenenler kalıcı birikir, 2 kez hata veren atlanır |
| `araclar/x_deney.py` | **v1.0** | yalnız dispatch ("X Ucretsiz Yol Deneyi") | `x_deney.json` | Hesapsız X yoklaması: oEmbed ✅ ve syndication tek tweet ✅ (URL biliniyorsa tam metin+görsel), profil akışı ❌ 429, Bluesky ❌ 403, Telegram t.me/s ✅ (15.11.2026) |
| `youtube_kanallar.py` + `kanal_takip.json` | **v1.2** | aynı iş akışında 3. adım | `youtube_kanallar.json` | 25 kanal (Finansal Özgürlük + 08.11.2026'da eklenen 26 kanaldan 24'ü; EKONOMİBİZ ve Burak Aktaş her gün yüklediği için `liste_disi`). Kanal kimliği Data API `forHandle` ile bir kez bulunur ve saklanır; liste RSS → Data API; shorts (<3 dk) ve canlı yayın elenir. **Bütçe:** çalışma başına TOPLAM ≤20 video (08.11.2026'da 10→20; gerçek kota `kota_gunlugu` ile ölçülüyor), kanallar arası sırayla (tur başına kanal başı 1, en yeni önce); işlenemeyenler `bekleyenler`'de başlık+link ile bekler. **Günlük yükleyen kuralı:** son 7 günde ≥5 uzun video yükleyen kanal `liste_disi` (işlenmez, bültene girmez); kalıcı çıkarılanlar `kanal_takip.json` → `liste_disi` dizisinde, hiç taranmaz; `zorla_takip: true` muaf. Tam transkript alınmaz (yalnız özet alanları) |
| `sosyal_nabiz.py` + `sosyal-nabiz.yml` ("Sosyal Nabız") | **v1.3** | YouTube takibi bitince (workflow_run) + dispatch | `sosyal_nabiz.json` | Ücretsiz: (1) takip edilen + son 2 günün en çok yorum alan borsa videolarının yorumlarında BIST kodu sayımı (Data API ~130 birim/gün; kelime olan kodlar yalnız #/$/"hisse" ile); (2) Gemini + Google Search ile Reddit/Ekşi/forum taraması (ücretsiz katmanda arama kotası 0 → 429 beklenir; o zaman akşam bülteni Reddit/Ekşi'yi kendi WebSearch'üyle tarar; 2.5 modelleri yeni kullanıcıya kapalı; kaynaksız sonuç atılır); (3) ipucu işareti (hacim_orani ≥2 → 🔥) ve 5/20 işlem günü getiri karnesi. Kullanıcı adı saklanmaz |
| `kripto_fiyat.py` | **v1.0** | "ABD Fiyatlari" 2. adım (07:07 ve 18:37 TR) | `kripto.json` | AVAX, XRP, FLOKI, BTC: TL ve dolar fiyatı, 24 saat ve 7 gün %; BTCTurk'ün anahtarsız servisi birincil, Paribu yedek; ikisi %3'ten fazla ayrışırsa `uyari`; hatada önceki fiyat `bayat`. Adet/maliyet içermez. Test: `testler/test_kripto_fiyat.py` |
| `x_ayna.py` + `x_takip.json` | **v1.0** | "Sosyal Nabız" 2. adım | `x_ayna.json` | Alpay'ın 21 X hesabı (24.12.2026): X akışı hesapsız okunamaz (429), yalnız herkese açık ve güncel Telegram aynası olan hesap okunur (şu an 1: @Cy_bist); son 3 günün yazıları, #KOD/$KOD eşleşmesi. Yeni ayna yalnız listeye yazılır. Test: `testler/test_x_ayna.py` |
| `youtube-tarama.yml` ("YouTube Emir Bozkurt Takip") | v2.4 | workflow_run + dispatch + hafta sonu schedule (Ct/Pz 10:17 UTC) | — | Harici paket yok (yalnız standart kütüphane) |
| `gorevler/*.md` (4 görev talimatı) + `gorevler/BASLATICILAR.md` | 1 | — | — | Zamanlanmış görevler her çalışmada `main`'den çeker |
| `araclar/gorev_kontrol.py` + `gorev-kontrol.yml` ("Görev Talimatı Kontrolü") | 1 | push/PR (gorevler/**) | — | Talimat dosyalarında zorunlu ifadeler, asgari uzunluk, EK bloğu yerinde mi |
| `bulten_hazirla.py` + `bulten-hazirla.yml` ("Bülten Girdisi Hazırla") | **v1.1** | workflow_run (ana tarama, KAP) + dispatch | `bulten_girdi.json` | Aşama 2: akşam bülteninin kurallı hesapları (Emir Bozkurt 7a/7b + yakın adaylar, 7c geçmişi, BIST30, teknik plan, retail radar, geri alım özeti). Önce testler çalışır. **Bülten henüz bu dosyayı kullanmıyor** (gözlem dönemi) |
| `araclar/portfoy_hesapla.py` | **v1.5** | yalnız görev oturumunda (yerel) | yerel `/tmp` dosyası | Portföy tablosundan açık pozisyonlar, ağırlık, maliyete göre K/Z, 7c "Portföy Kâr" (kapalı ve açık lotlar ayrı). v1.1: `KOD_ESLEME` (ALTIN.S1 → ALTIN), DashBoard "Aktif Portföy" toplamı (`toplam.aktif_portfoy`, kripto dahil), DB - VEri dışı pozisyonun güncel değeri defterden. v1.2 (Koç v2): `davranis` (davranış karnesi: kazanan/kaybeden elde tutma, PGR/PLR yaklaşığı, aynı gün al-sat, işlem temposu, bulgular), `son_islemler` (7 gün, karar günlüğü), `reel` (`--tufe` ile "Veri" sayfasındaki açık alış lotlarından, her lot kendi alım tarihinden: reel %, enflasyona göre kazanç/kayıp TL, açıklanmamış aylar son oranla tahmin, `dislanan`). **Akşam bülteni 08.12.2026'dan kullanır (T1).** **Gizlilik: çıktı repoya/data/'ya yazılamaz.**. v1.4: `deger_gunlugu` — portföy dosyasındaki "Değer Günlüğü" sayfasının o günkü tek satırı (taze fiyatla değer, birikimli net yatırılan, BIST100); akşam bülteni e-postadan sonra yazar |
| `araclar/bulten_olustur.py` | **v1.8** | yalnız görev oturumunda (yerel) | yerel `/tmp/tablolar.html` | Akşam bülteninin kurallı tabloları (3, 4, 7a/7b/7c, 7g, K4, K5) kompakt Gmail HTML'i olarak; model yalnız yorum bölümlerini yazar (T2–T4). Rutin KAP (kupon/itfa) katalizör sayılmaz. v1.1 (Koç v2): Bölüm 3'e "Reel (ilk alımdan)" sütunu + "Enflasyona göre" toplam satırı (reel verisi varsa); KP koç paneli (günün ipucu yer tutucusu, piyasa rejimi, portföy sağlık puanı 0–100, koç karnesi), KM haftalık karar masası (`--karar-masasi`), KK karar kartı mekanik puanı (`--karar-karti`), AY aylık karne (reel getiri, davranış, döngü termometresi; `--aylik`). Test: `testler/test_koc_v2.py` ve `testler/test_bulten_olustur.py` (kurgusal veri). **Gizlilik: çıktı repoya/data/'ya yazılamaz.**. v1.6: Chronos-2 kontrol noktası kutusu |
| `araclar/sabah_hazirla.py` | **v1.3** | yalnız görev oturumunda (yerel) | `/tmp/sabah_ozet.md`, `/tmp/sabah_parcalar.html` | Sabah brifinginin mekanik kısmı: eşik işaretleri (52H dip/zirve ≤%1, RSI<25/>75, \|gün%\|≥5, hacim ≥2x, rutin olmayan KAP) → izlenecek adayları; portföy KAP süzmesi; fon, 7.5(b) ve haftalık 7.5(c) hazır kısa HTML tabloları; `--pot` potansiyel hesabı. Test: `testler/test_sabah_hazirla.py` (kurgusal veri). **Gizlilik: çıktı yalnız /tmp.** |
| `araclar/saglik.py` + `saglik.yml` ("Sağlık Denetimi") | **v1.2** | hafta içi 21:17 UTC + dispatch | yok (adım özeti) | Sağlık Nöbeti'nin (A) tazelik, (B) kalite, (D) Actions, (E) yan dosya maddeleri (`bulten_girdi.json` dahil). Sorun varsa iş kırmızı → GitHub e-postası. Bilinçli istisna: alarm olduğu için exit(1) verir. v1.1: `model_izleme.json`, v1.2: `depo_radari.json` haftalık tazelik ve hata |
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
| `tedbir.json` | son 35 günün borsa tedbirleri (KAP): `kodlar{KOD:[{tarih, ozet, tur, bitis, aktif, url}]}`, `eslesen_satir`, `kodsuz_satir`, `ornek`, `hata` |
| `kural_karnesi.json` | canlı sinyal defteri (yalnız ekleme; SİLİNMEZ, elle değiştirilmez): `son_gun`, `kurallar{AD:{sinyaller[{kod, sinyal, fazla20}], kontroller[], ozet{sonuclanan, ort_fazla, guven, hukum}}}` |
| `model_izleme.json` | Chronos-2 canlı izleme defteri (yalnız ekleme; SİLİNMEZ, elle değiştirilmez): `kayitlar[{tarih, n, puan{KOD}, sonuc{ic, ust20, alt20, momentum_ic}}]`, `kontroller[{esik, tarih, hukum}]`, `ozet`, `model{ad, revizyon, sha256}`, `hata` |
| `depo_radari.json` | `tarih`, `hafta[{grup, ad, yildiz, catal, gunluk_artis, lisans, aciklama, konular, sorgular}]`, `kuyruk`, `taranan`, `sorunlu`, `hata`, `gorulen{ad:{y,t,h,g,gh}}` (g = listelendiği gün; elle değiştirilmez) |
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
- **Portföy ağırlığı (26.12.2026, H46-1):** `pay_yuzde` tüm açık varlıklar üzerinden kodda hesaplanır; tablodaki "DB - VEri" payı kullanılmaz (kod listesi formülü ilk satırı atlıyordu; Alpay onayıyla 26.12.2026'da tabloda da düzeltildi, iki hesap artık aynı).
- **KAP sorgu sınırı (26.12.2026):** KAP bir sorguda en çok 2000 satır verir ve en eskileri sessizce atar; aralık sınıra dayanınca ikiye bölünür. Öncesinde `kap.json` Cuma günleri eksikti, geri alımda 15.09, 20.10, 03–04.11 boştu.
- **Adil değer kapsamı (26.12.2026, H46-2):** günlük işlemi 5–50 mn TL hisseler de değerlenir ("düşük likidite", ⚠️); ⭐ aday/öne çıkan olamaz, CSV'ye ve değişim listesine girmez.
- **Öne çıkan 3 seçimi (25.12.2026, öneri H52-3):** DEĞİŞTİRİLMEDİ. Seçilenlerin hepsi zaten ⭐ (39/39 gün), "yalnız ⭐" kısıtı bir şey değiştirmez. Potansiyel sıralaması 12.11–26.11 başlangıçlı 12 günde ters çalıştı (IC −0,28; momentum +0,39) ama bu 0,6 bağımsız dönem ve eski model (v1.3). "Gölge" seçim (⭐ + momentum ≥ 50) yan yana ölçülür; iki tarafta da 25.12.2026 sonrası ≥20 gözlem olunca `golge_hukum` yazılır (fark ≥2 puan → Alpay'a öner).
- **Gmail aramaları (25.12.2026, H52-2):** görevlerde her arama `includeTrash=true`; Alpay okuduğu e-postayı çöpe atar.
- **Güç Kırılımı (22.12.2026, deneme):** 7h; Bozkurt kuralının yanına, yerine değil. 10 yıllık kıyasta (10 aday) mevcut kural 2017-23'te −1,0, 2024-26'da −0,1 puan; 50G teyidi beklemek de fayda etmedi; güç kırılımı +1,7 / +2,3 puan (t 2,2 / 1,8, kesin değil). Kural ve canlı karne başlangıcı (22.12.2026) sonuca bakılarak değiştirilmez; takip otomatik (`kural_karnesi.json`): kontrol 30/60/100/200 sonuçlanmış sinyalde, bültende 🔔 ile bildirilir. 30 sinyal güven için YETMEZ (yanılma ~%31): eleme en erken 30, "güvenilir" en erken 100. Stres sınaması: 6 komşu eşikte sonuç korunuyor (+1,4…+2,5), aynı gün rastgele güçlü hisse +0,6 (p 0,005); zayıf yan: en iyi %5 çıkınca −1,0, 5 gün geç giriş +0,9, en likit 100 hisse +0,8.
- **Adil değer (11.11.2026):** tamamen otomatik, manuel varsayım girilmez.
- **Kredi (08.12.2026 ölçümü):** biten görev oturumuna saatler sonra dönülmez (önbellek silinir, tek dönüş 3–7 $); gereken iş yeni oturumda yapılır.
- **Konuk takibi sınırı:** çalışma başına kişi başı en fazla 2 yeni video işler (`konuk_takip.json` →
  `calisma_basina_en_fazla_yeni_video`); kalanlar sonraki çalışmada işlenir.
- Alpay manuel/tekrarlayan bakımdan hoşlanmaz → bakım yükünü azaltan çözüm önceliklidir (ör. `PORTFOY_KODLARI` Secret'ı 20.11.2026'da bu yüzden iptal; portföy kodları elle listelenmez).
- **Koç v2 (19.12.2026, Alpay onayı):** puanlar ve hesaplar kodda (`piyasa_rejimi.py`, `koc_karnesi.py`, `portfoy_hesapla.py`, `bulten_olustur.py`); Opus görevi yalnız yer tutucuları doldurur ve yorum yazar, hesap tekrarlamaz.
- **Reel getiri (19.12.2026, Alpay):** "Veri" sayfasındaki AÇIK alış lotlarından, lot tarihinden bugüne birikimli TÜFE ile hesaplanır; hem portföy dosyasındaki "Reel Getiri" FORMÜL sayfasında (Apps Script yok; TÜFE `data/tufe_endeks.csv`'den IMPORTDATA) hem akşam bülteninde "Reel (ilk alımdan)" sütunu olarak gösterilir.
- **Karşı görüş (25.12.2026, Alpay onayı):** K4'te öne çıkan her hissede "almamak için en güçlü neden" tek cümle; yanında koddan gelen ölçülmüş zayıflıklar (Kanıt Masası, kalite süzgeci, kötümser değer, analist hedefi). Fikir TradingAgents'tan, kurulum yok.
- **Kripto fiyatı koddan (25.12.2026, Alpay onayı):** iki bülten `data/kripto.json` okur; Paribu sayfası yalnız dosya yok/bayatsa.
- **Kripto maliyeti TL (24.12.2026, Alpay teyidi):** portföy dosyasındaki kripto ortalama maliyetleri (AVAX dahil) TL'dir; K/Z = güncel TL fiyatı ÷ ortalama − 1. Yüzde çok yüksek çıksa da "dolar olabilir" uyarısı yazılmaz.
- **Borsa ve video ayrı (24.12.2026, Alpay):** bu depo yalnız borsa. Video becerileri, betikleri, testleri, kararları ve KeyfiZar görev listesi özel `keyfizar-cell/icerik-uretim` deposundadır; OmniFacts kendi deposunda.
- **Portföy değer günlüğü (25.12.2026, Alpay onayı):** portföy dosyasındaki "Değer Günlüğü" sayfası; satırı akşam bülteni e-postadan SONRA yazar, hesap `portfoy_hesapla.py`'de, endeks ve düşüş sayfadaki formüllerde. Getiri, araya giren para düşülerek bulunur. Nakit ve temettü dahil değildir. Kişisel veri: repoya yazılmaz. Birkaç ay birikince quantstats tarzı karne düşünülür (bölüm 7).
- **Chronos-2 sessiz izleme (25.12.2026, Alpay onayı):** geçmiş sınamada bir şartı kaçırdı (aşağıda 6.2), bu yüzden bültene girmez; haftada bir değişmez deftere yazar. Eşikler sonuca bakılarak değiştirilmez. "aday" çıkarsa Alpay'a sorulur, "bırak" çıkarsa iş akışı ve betik silinir.
- **Araç radarı (25.12.2026, Alpay isteği):** GitHub ve Hugging Face taramasını kod yapar, Pazartesi araştırma görevi (H) her hafta değerlendirir ve en iyi 1–3 adayı e-postalar. 14.11.2026'daki ayda bir "awesome" listesi taramasının yerine geçti: Alpay 24–25.12'de 38 depoyu kendisi bulup getirdi, görevlerden gelmediler; radarın sorguları bunların 30'unu yakalıyor, 5'i bilerek dışarıda (kripto botu, yabancı aracı kurum, Çin borsası). Aday kurulmaz, yalnız önerilir.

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
- **SINANDI, DEĞİŞTİRİLMEDİ (26.12.2026, H47-1):** model sepette sektör tavanı 2 → 1. 12.11 sonrası günlük kurulumlarda fark 5 günde +0,18, 10 günde −0,22, 20 günde −0,76 puan (0,6–5,2 bağımsız dönem); önerinin gerekçesi "0/6 sepet endeksi geçemedi" artık geçersiz (6/7 geçti, ort. +1,64 puan).
- **SEÇİLMEDİ (19.12.2026):** Koç v2 önerilerinden "stres testi" (portföyün kriz senaryolarında sınanması) — Alpay seçmedi; yeniden önerilmez.
- **SINANDI, ELENDİ (28.12.2026, Alpay kararı): düşük fiyat kuralı** (likit evrenin pay fiyatı en düşük %20'si; eşikler sonuç görülmeden yazıldı) — 5 yıl, 20 günlük fazla getiri. Geriye düzeltilmiş fiyatla +0,71 puan, t=2,26, ama bu ölçüm gelecek bilgisi taşıyor (avantajsız kurgusal veride de 8 denemenin 5'i "güçlü ↑"). O günkü nominal fiyatla 4.673 sinyal, +0,45 puan, t=1,15, dönemin iki yarısında ters işaret (+1,02 / −0,09): avantaj yok. Nominal fiyat Yahoo bölünme kayıtlarından kuruldu; kapanış denetiminde düzeltme gereken 43 kaydın 34'ü tuttu (sınır %90), yani ölçüm de kesin değil. Fikrin kaynağı Kaldırım 2017 arama özetine göre bulgu elde edememiş (doğrulanmadı). Yeniden önerilmez; pay fiyatının düzeyine bakan başka kural da önce nominal fiyat kaynağı ister.
- **SINANDI, ELENDİ (25.12.2026): Kronos (fiyat tahmin modeli, Kronos-small)** — kurallar sonuç görülmeden yazıldı; modelin görmediği 01.10.2025 sonrası 15 örtüşmesiz tarih, 5.514 tahmin (BIST likit evreni). 20 günlük tahminin sıra korelasyonu −0,033 (t=−1,3; 15 tarihin 6'sında artı), en yüksek %20 tahmin evrenin 0,55 puan ALTINDA; 5 günlükte de −0,042. Tahminleri büyük ölçüde "çok yükselen düşer" diyor (6 aylık momentumla benzerlik −0,80). Bültene girmez, yeniden önerilmez.
- **İNCELENDİ, KURULMADI (25.12.2026):** iki tweet'teki 30'a yakın "AI trader" deposu (TradingAgents, ai-hedge-fund, LangAlpha, Vibe-Trading, RD-Agent, freqtrade, hummingbot, jesse, nautilus_trader, kraken-cli, alpaca-mcp, oracle3, edgartools, claude-trading-skills, backtesting.py, optuna, Riskfolio, pyfolio vb.): BIST desteği yok, ABD/kripto/otomatik al-sat ya da bizde karşılığı var. Alınan tek fikir "karşı görüş" (6.1). Otomatik al-sat botu kurulmaz: kazandırdığı kanıtlanmış kuralımız yok.
- **SINANDI, ELENDİ (25.12.2026): arch (GARCH) ile 20 günlük aralık** — 25 tarih, 5.389 gözlem (BIST likit evreni, kurallar sonuç görülmeden yazıldı): GARCH(1,1)-t'nin tahmin kaybı mevcut üssel oynaklıktan %1,2 YÜKSEK (t=3,0), dönemin iki yarısında da; kapsaması %76,5 (mevcut %78,6). GJR-GARCH aynı. `kanit_motoru.py` hesabı değişmedi; yeniden önerilmez.
- **SINANDI, ELENDİ (25.12.2026): TimesFM 2.5 (Google fiyat tahmin modeli)** — Kronos ile aynı kurallar ve 15 tarih: sıra korelasyonu +0,021 (t=1,0), en yüksek %20 +0,47 puan (t=0,8). TimesFM 3.0 ağırlıkları ticari olmayan lisanslı. Yeniden önerilmez.
- **SINANDI, GEÇMEDİ ama İZLENİYOR (25.12.2026): Chronos-2 (Amazon)** — 13 örtüşmesiz tarih: sıra korelasyonu +0,050 (t=2,7; 11'inde artı), en düşük %20 evrenin 1,63 puan altında, ama en yüksek %20 +0,38 (şart ≥0,50). 5/10/15 gün kaydırılmış yinelemelerde de +0,056…+0,072. İşlem maliyeti yok, 13 aylık veri. Karar canlı izlemede (6.1).
- **İNCELENDİ, KURULMADI (25.12.2026):** "Goldman Sachs quant toolkit" tweet'indeki 20 depo: gs-quant (veri erişimi kurumsal müşteriye), financial-services, ArcticDB (BSL lisans), OpenBB, dexter (lisans dosyası yok), FinGPT, FinRL, QuantLib, qlib, vectorbt (Commons Clause), Lean, vnpy, ta-lib, PyPortfolioOpt, Riskfolio-Lib. Bizde karşılığı var ya da BIST'e uymuyor; miktar önerenler Koç kuralına aykırı. OpenBB'nin adresi artık `openbq-org/OpenBB` (GitHub aynı depoyu bu adreste gösteriyor, 2020'den beri, 76.900 yıldız; eski `OpenBB-finance` oraya yönlenir). quantstats'ın fikri alındı (değer günlüğü).
- **SINANDI, KİTAPLIK ALINMADI, YÖNTEMİ ALINDI (25.12.2026): pykap (MIT)** — GitHub'da çalıştırıldı, kurallar önceden yazıldı: okunabilen 40 geri alım belgesinde sonuç birebir aynı; indirilemeyen 31 belgenin 31'i geldi, işlem tablosu olan 23'ün 22'sinden lot çıktı; 12 BIST30 şirketinin 2026/9 ana ortaklık net kârı İş Yatırım ile kuruşuna aynı (İş Yatırım bozulursa KAP yedeği budur: `get_financial_statements`). Tutmayan şart: açıklama metni 40 bildirimin 21'inde geldi (≥32 gerekiyordu); kalanlar tablo formu. Gereken tek şey `attachment-detail` adresiydi, `kap_tarama.py` v3.7'ye standart kitaplıkla eklendi.
- **SEÇİLMEDİ (29.11.2026):** görevlerden gereksiz bağlantıları kaldırmak — claude.ai görev ekranında seçenek yok, araçla da değişmiyor; araçlar gerektiğinde yüklendiği için etkisi küçük. Bir daha önerilmez.

---

## 7. AÇIK KONULAR

1. Geri alım belgesi okunamayan şirketler: 24.12.2026'da 193 şirketin 48'i (31 `indirilemedi` = KAP hız sınırı; 17 `satir_yok` = belgede alım tablosu yok, program kararı ya da elden çıkarma). v3.7 yedeği ilk günlük çalışmada izlenir: `indirilemedi` 31'den 5'in altına inmeli; inmezse istek aralığı (`BELGE_BEKLE`) artırılır.
2. **X/Twitter (ücretsiz yol):** liste 24.12.2026'da geldi (`x_takip.json`, 21 hesap). Ücretsiz ve güncel kaynağı olan yalnız @Cy_bist (Telegram → `x_ayna.py`; YouTube'u zaten 7f'de) ve @emirbozkurt (YouTube, 7d). Kalanlar için araştırma görevi (E) her hafta 4 hesap arar. Ücretli X API / Grok onaysız eklenmez.

3. **Koç okuma programı — Yaşar Erdinç (14.11.2026):** `youtube_arsiv.py` günde 1 arşiv videosu (18 aday, ~3 hafta) + akşam K2.6 günde 1 yazı + Araştırma (I) ayın 3. haftası "kıyıda köşede" kaynaklar. Program bitince (kalan_aday=0) haftada bir hatırlatma moduna geçer.
4. **Portföy karnesi:** "Değer Günlüğü"nde ~60 iş günü birikince (Mart 2027 sonu) BIST100'e göre getiri, en derin düşüş ve oynaklık karnesi Alpay'a önerilir.


---

## 8. DEĞİŞİKLİK GÜNLÜĞÜ (en yeni üstte)

> Son 15 kayıt burada; daha eskileri `arsiv/DEGISIKLIK_GUNLUGU.md` (okuma maliyeti için taşındı, 28.11.2026).

| Tarih | Ne değişti | Kim |
|---|---|---|
| 28.12.2026 | **Düşük fiyat kuralı elendi** (Alpay kararı "Kuralı ele ve kaydet"): `kanit_motoru.py` v1.6 — `dusuk_nominal`, nominal fiyat kurma, `nominal_uyum` ve bunların 4 testi çıkarıldı; hesap v1.3 ile aynı. Sonuç ve gerekçe 6.2'de | Claude Code |
| 28.12.2026 | **Düşük fiyat, nominal sınama** (Alpay isteği "v1.5 nominal sınama yap"): `kanit_motoru.py` v1.5 — `dusuk_fiyat` yerine `dusuk_nominal`; fiyat bölünme kayıtlarından o günkü pay birimine çevrilir, `nominal_uyum` denetimi geçmezse karar verilmez (+3 test). Eşikler aynı, denetim oranları sonuç görülmeden yazıldı. Avantajsız kurgusal veride 6 denemenin 6'sı "kanıt yok"; v1.4'ün gerçek veri sonucu +0,71 puan, t=2,26 yanlıydı | Claude Code |
| 28.12.2026 | **Düşük fiyat sınaması** (Alpay isteği; fikir ve yama 28.12 araştırma görevinden): `kanit_motoru.py` v1.4 — 19. durum `dusuk_fiyat`, yalnız geçmiş sınaması (+1 test). Birleştirirken bulundu: sıra geriye düzeltilmiş fiyatla kurulduğu için sonradan bedelsiz yapan (çoğu yükselmiş) hisse geçmişte ucuz görünüyor; avantajsız kurgusal veride 8 denemenin 5'i "güçlü ↑", nominal fiyatla 0'ı. Hesap değişmedi, uyarı koda ve durum adına yazıldı. Kaynak makale (Kaldırım 2017) arama özetine göre bu anomali için bulgu elde edememiş (birincil sayfa açılamadı) | Claude Code |
| 26.12.2026 | **Öneri defteri tamamlandı** (Alpay isteği "diğer bekleyen önerileri de yapalım"): H46-1 ağırlık, H46-2 kapsam, H46-3 `tedbir.json`, H47-2 kâr payı tutarı/tarihi, H48-1 7c ortanca ve piyasa kıyası, H48-2 kripto fiyat yedeği, H49-2 ABD fiyatı ana taramayla tetiklenir + TradingView yedeği; H47-1 sınandı, değişmedi; H47-3, H49-1, H49-3 zaten yapılmıştı. Ek: KAP 2000 satır sınırı düzeltildi; ilk canlı çalışmada görülen iki okuma kusuru (satır sonunda bölünen tedbir tarihi, işlem görmeyen pay grubunun neti) giderildi; +13 test | Claude Code |
| 25.12.2026 | **Koç önerileri 2026-H52-1/2/3** (Alpay onayı): (1) `bulten_olustur.py` v1.7 faktör dosyası K4'ten önce yüklenir + main() uçtan uca testi; (2) Gmail aramaları boştu çünkü e-postalar çöpteydi → akşam ve Sağlık Nöbeti talimatında includeTrash=true, boş dönerse yedek sorgu ve ⚠️; (3) `koc_karnesi.py` v1.1: tekrar girişler sayılmaz, sıralama sınaması, gölge seçim; iş akışı tüm geçmişi indirir; +3 test | Claude Code |
| 25.12.2026 | **KAP belge yedeği** (Alpay "pykap'ı da sına"): `kap_tarama.py` v3.7 — PDF hız sınırına takılınca bildirimin ekrandaki gövdesi okunur (+3 test, yeni bağımlılık yok); pykap sonucu 6.2'de, açık konu 1 güncellendi | Claude Code |
| 25.12.2026 | **Araç radarı** (Alpay isteği "benim bulduklarımı yakalamadı, bu görevi geliştir"): `depo_radari.py` v1.0 + ayar + `depo-radari.yml` (+7 test); araştırma görevi (H) yeniden yazıldı (her hafta, ilk sırada); `saglik.py` v1.2; 6.2'de OpenBB adresi düzeltildi | Claude Code |
| 25.12.2026 | **Chronos-2 sessiz izleme ve portföy değer günlüğü** (Alpay "önerilerini yap"): `model_izleme.py` v1.0 + `model-izleme.yml` (+10 test); `portfoy_hesapla.py` v1.4 `deger_gunlugu` (+4 test) ve akşam bülteninde e-postadan sonra tek satır yazım; `kanit_motoru.py` v1.3 ve `bulten_olustur.py` v1.6 kontrol kutusu; `saglik.py` haftalık tazelik denetimi (+1 test); TimesFM elendi, 20 depoluk ikinci liste 6.2'de | Claude Code |
| 25.12.2026 | **Karşı görüş ve kripto fiyatı** (Alpay onayı, 20 depoluk listenin incelenmesinden): `bulten_olustur.py` v1.5 K4'e veriye dayalı karşı görüş (+1 test); `kripto_fiyat.py` v1.0 → `kripto.json` (+4 test), iki bülten Paribu sayfası yerine bunu okur; Kronos ve arch sınandı, ikisi de elendi (6.2) | Claude Code |
| 24.12.2026 | **Kripto maliyeti ve X listesi** (Alpay istekleri): iki bülten kripto ortalamasını TL sayar, "dolar olabilir" uyarısı kalktı; `portfoy_hesapla.py` v1.3 (`ortalama_birimi`, DB - VEri'de olmayan kriptonun K/Z'si, +1 test); 21 X hesabı `x_takip.json`'a yazıldı, `x_ayna.py` v1.0 (+4 test), bülten 7f sonunda en çok 3 satır, araştırma (E) her hafta 4 hesap arar | Claude Code |
| 24.12.2026 | **Adil Değer v2.3.1** (22.12'de hazırlandı, Alpay onayıyla 24.12'de birleşti) (sabah brifingi KRDMD sorusu: baz 38,44 → 52,88, fiyat aynı): sıçrama 18.12 öğleden sonra iki çalışma arasında (15:51 → 16:11) oldu; TradingView KRDMD'nin son 12 ay F/K (7,2), FD/FAVÖK (3,5) ve nakit akışı alanlarını doldurdu, DCF ve FD/FAVÖK yöntemleri devreye girdi (DCF tavana dayanıyor; tavanlı yöntem hariç 46,71, analist ortalaması 45,29). Aynı anda Demir-Çelik eş grubu değişti: AKSA yukarı, BRSAN, EREGL, ISDMR, KCAER %17–20 aşağı. 19.12 → 21.12 arasında fiyatı aynıyken değeri %15+ değişen tek hisseler HEDEF, TEHOL, USHOL (20.12 Pazar bant güncellemesiyle holding tarihsel PD/DD yöntemi). Bulunan hata: `net_income` son mali yıl olduğu için "Son 12 ay zarar" uyarısı ve kalite "kâr" ölçütü TTM ile çelişiyordu (KRDMD, ALARK, KORDS, SELEC TTM kârlı ama "zarar"; DOAS, EKGYO TTM zararda ama uyarısız; 18.12 verisiyle 25 hisse). Düzeltildi; baz değerler ve durumlar değişmedi. | Claude |
| 24.12.2026 | **Yönlendirme silindi:** Alpay Cumartesi görevinin metnini `icerik-uretim` yoluna çevirdi; `.claude/skills/keyfizar-haftalik/` kaldırıldı, depoda video dosyası kalmadı | Claude Code |
| 24.12.2026 | **Borsa ve video dosyaları ayrıldı** (Alpay isteği): 7 video becerisi, betikleri, 2 test dosyası (19 test) ve KeyfiZar/OmniFacts görev satırları `icerik-uretim`'e taşındı; eski parti yolunda yönlendirme kaldı; OmniFacts seslendirme iş akışı artık bu depoyu klonlamıyor | Claude Code |
| 24.12.2026 | **Görev düzeni** (Alpay istekleri): `veri_kaynagi_arastirma.md`'ye (I-2) — Yaşar Erdinç dışındaki tanınmış Türk ve yabancı yatırımcıların kendi yazıları (N=3 + bir kez 28.12); `keyfizar-haftalik` v1.5 haftalık analiz raporunu okur ve `stil` numarası yazar; angarya avı araç taramasına birleşti; X e-postası kendi oturumuna taşındı; parti günü Cumartesi olarak düzeltildi | Claude |
| 24.12.2026 | **KeyfiZar kadraj kuralı** (Alpay isteği "short üretirken çok kısır çözümlerin var"): `keyfizar-haftalik` skill'ine görüntünün ≤3 sn'de bir değişmesi, `kadraj_say.py` denetimi ve stil 113–114, 116–118 eklendi; sahne motoru OmniFacts deposunda `tools/sahne/` | Claude Code |
