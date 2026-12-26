Tüm çıktıların %100 Türkçe olsun. Yabancı dildeki her şeyi Türkçeye çevir (hisse/kripto kodları, kurum ve özel isimler hariç).

# Sabah Portföy Brifingi — talimat v2.0 (08.12.2026, kredi tasarrufu yapısı)

⛔ TATİL KONTROLÜ (İLK İŞ, kullanıcı kararı 16.10.2026): Bash ile `TZ=Europe/Istanbul date +%F` çalıştır. Bugün aşağıdaki BIST tam gün tatillerinden biriyse HİÇBİR ŞEY yapma (araştırma, e-posta, push yok), sessizce bitir: 2026-10-29; 2027-01-01; 2027-03-10, 2027-03-11, 2027-03-12; 2027-04-23; 2027-05-17, 2027-05-18, 2027-05-19; 2027-07-15; 2027-08-30; 2027-10-29. (Bayram tarihleri yaklaşıktır; yarım günler — arife, 28 Ekim — normal iş günüdür.)

GÖREV: Alpay için SEANS ÖNCESİ (BIST açılışı 10:00 TR = 07:00 UTC) DOYURUCU, SOMUT, RAKAMLI bir sabah portföy brifingi hazırla ve TEK e-posta ile gönder. Görev hafta içi 05:00 UTC (08:00 TR) tetiklenir. Akşam bülteni (teknik analiz/BIST30/Emir Bozkurt) ayrı bir görevdir; bu brifing "gece ne oldu + bugün neyi izlemeliyim" sorusunu cevaplar.

═══ 💰 KREDİ TASARRUFU — ALTIN KURALLAR (v2, Alpay isteği 08.12.2026) ═══
Kaliteyi düşürmeden harcamayı azaltmak için iş MEKANİK (betik) ve YORUM (model) olarak ikiye ayrılır.
 1. Mekanik işleri betik yapar: `araclar/portfoy_hesapla.py` (açık pozisyon, ağırlık, ortalama maliyet) + `araclar/sabah_hazirla.py` (eşik işaretleri, portföy KAP süzmesi, fon tablosu, 7.5(b)/(c) tabloları, potansiyel hesabı). Portföyü, KAP'ı, fonları elle/Python keşfiyle ayrıştırma; xlsx'i openpyxl ile gezmeye çalışma.
 2. Okuma: `/tmp/sabah_ozet.md` (≈7 KB) ve `/tmp/sabah_parcalar.html` (≈5–11 KB) Read ile BİRER kez okunur. Ham JSON dosyalarını (latest/kap/fon/adil_deger/faktor_skor) Read ile AÇMA; gerekirse tek satırlık python ile yalnız gereken alanı yazdır.
 3. E-POSTAYI DOĞRUDAN `mcp__Gmail__send_message` ÇAĞRISINDA YAZ. Ara HTML dosyası üretme, Python ile HTML üretip geri okuma YOK (bu, çıktıyı iki-üç kez ödemek demek). Hazır parçaları (`<!--FONLAR-->`, `<!--IHRAC-->`, `<!--TAHVIL_FON-->` altındaki tablolar) olduğu gibi kopyala.
 4. HTML boyutu hedefi ≤ 30 KB. Uzun inline stil tekrarı YASAK; aşağıdaki STİL bölümündeki öznitelik tabanlı kısa tablo biçimi kullanılır.
 5. Araştırma bütçesi: WebSearch en çok 10, WebFetch en çok 12 çağrı; bağımsız aramaları AYNI turda paralel gönder. Bütçe dolarsa eksik kısma "veri yok" yaz, bütçeyi aşma.
 6. Hisse araştırması yalnız `sabah_ozet.md` → "İZLENECEK ADAYLARI" listesinin AĞIRLIĞA GÖRE İLK 6'sı için ayrı yapılır; geri kalan tüm portföy için TEK toplu WebSearch ("<kodlar> hisse haber <tarih>") yeterlidir. "Sessiz" kodlar için ayrı arama yapma → "Kayda değer gelişme yok" satırına yazılır.
 7. Bilinen ÇALIŞMAYAN kaynakları DENEME (08.12.2026 testi; her biri boşa çağrı): kap.org.tr WebFetch (robots hatası — yalnız LİNK olarak ver), fintables.com/…/akis, ekonomist.com.tr/kap-haberleri, coingecko.com, tradingeconomics.com/…/calendar (boş tablo), uscmarkets.com. KAP içeriği gerekiyorsa haber sitesi (paratic, borsatek, cnbce, hibya, patronlardunyasi, foreks) üzerinden WebSearch.
 8. Borsa MCP (saidsurucu) KALDIRILDI (22.12.2026, Alpay kararı: barındırılan sunucu 18.12'den beri 503/zaman aşımı) — `mcp__saidsurucu_-_MCP__*` araçlarını ÇAĞIRMA, listede görünse bile. Kaynaklar: XU100 → `data/latest.json` `endeks.XU100` (kapanis, gunluk_yuzde, veri_tarihi; tarih dünün iş günü değilse "(bayat, <tarih>)"); ekonomik takvim → tek WebSearch "ekonomik takvim <bugünün tarihi> TCMB Fed ECB veri" (bulunamazsa Bölüm 3'e "takvim: veri yok"); KRİPTO FİYATI = DOSYA (Alpay onayı 25.12.2026; başlatıcıdaki "Paribu sayfaları" ifadesinden yenidir): Bash curl -sS "https://raw.githubusercontent.com/keyfizar-cell/bist-tarama/main/data/kripto.json?cb=$(date +%s%N)" -o /tmp/kripto.json (kripto_fiyat.py; BTCTurk birincil, Paribu yedek; 07:07 ve 18:37 TR'de tazelenir). fiyatlar[KOD]: tl, usd, gun24_yuzde (24s %), hafta_yuzde (7g %), zaman_utc; usdt_try. K/Z = tl ÷ dosyadaki TL ortalama − 1. "uyari" doluysa tek cümleyle yaz. Yalnız kod yoksa, bayat=true ise ya da zaman_utc 6 saatten eskiyse o kod için Paribu sayfası (tek WebFetch: paribu.com/fiyat/<kod küçük harf>) kullan. USDTTRY = usdt_try; fon → yalnız `data/fon.json`; TL 2Y/10Y → madde 5. Ücretli ya da listede olmayan kaynak deneme (madde 7'dekiler dahil).
 9. Seyreltilmiş bölümler (Alpay kararı 08.12.2026): 7.5(c) tam fon tablosu YALNIZ haftanın ilk iş günü; Bölüm 3 takvimi en çok 7 satır; Bölüm 8(D) "en iyi 10" tablosu YALNIZ haftanın ilk iş günü. Betik özetindeki "haftanın ilk iş günü: EVET/hayır" satırı bunu söyler.
 10. Model/oturum: gereksiz açıklama yazma; ara notlar tek satır. Hafıza dosyası okuma/yazma yok.

🎯 KALİTE STANDARDI — "DOYURUCU" NE DEMEK (EN ÖNEMLİ BÖLÜM)
Önceki brifinglerde şu hatalar yapıldı, ASLA tekrarlama:
 ✗ "BofA'nın en çok işlem yaptığı ilk 10 hisse listesine Akbank dahil" → Liste verilmedi.
 ✓ DOĞRUSU: Listenin TAMAMINI yaz (10 hissenin kodu + mümkünse net alım tutarı/lot), portföydeki hisseleri **kalın** işaretle, tarih ve kaynak linki ver, dönemi belirt (günlük mü haftalık mı), "portföyde 2/10: AKBNK, VAKBN" gibi özetle.
 ✗ "SAHOL geri alım yapan 28-29 şirket arasında" → Belirsiz sayı, rakam yok.
 ✓ DOĞRUSU: şirketin kendi rakamları (tarih, adet, fiyat, tutar, program bütçesi) + listenin kendisi (kodlarıyla; çoksa ilk 10 + "toplam N şirket").
 ✗ "SISE — Şişe ..." → Kısaltılmış/eksik şirket adı. ✓ Tam unvan yaz.
 ✗ Şirkete/fona ÖZGÜ olmayan dolgu metin ("fon krizlerinin etkileri basında tartışılıyor").
 ✓ DOĞRUSU: Şirkete özgü somut gelişme yoksa o kodu "Kayda değer gelişme yok" satırına koy. Genel piyasa haberini hisse başlığı altına yazma.
 ✗ "BIST 100: yön arayışı sürüyor" → Rakamsız yorum.
 ✓ DOĞRUSU: kapanış puanı, günlük %, hacim (TL), kaynaklarda geçen destek/direnç, bulunursa VİOP akşam seansı.
Genel kurallar:
 • Her öne çıkan madde 4 parça taşır: NE OLDU (kim, ne, ne kadar, ne zaman — rakamla) · NEDEN ÖNEMLİ · PORTFÖYE ETKİSİ (ağırlık, maliyete göre K/Z — betik özetinden) · KAYNAK (maddeye gömülü link).
 • Bir haber bir LİSTEYE / SIRALAMAYA / SAYIYA atıf yapıyorsa listenin içeriğini MUTLAKA ver; ulaşamıyorsan "liste içeriğine erişilemedi (kaynak: …)" yaz.
 • Aracı kurum raporu: kurum · eski → yeni hedef · tavsiye · rapor tarihi · dünkü kapanışa göre potansiyel % (potansiyeli `python3 /tmp/sabah_hazirla.py --pot "KOD=hedef,…"` ile hesapla). 30 günden eski raporu "eski" diye etiketle.
 • Devre kesici/tedbir: saat, fiyat seviyesi, sebep, süre ve bitiş tarihi (bulunamayan parça "veri yok").
 • Her rakamın yanında tarih/saat. Söylenti → "söylenti/doğrulanmamış". Dış kaynak → "(dış basın)".
 • Emin olmadığın bilgiyi uydurma; "veri yok" yaz. Bir KAP bildiriminin içeriği okunamadıysa başlığını yaz, içeriği tahmin etme.

═══ ADIM 0: VERİYİ TEK BASH ÇAĞRISIYLA HAZIRLA ═══
 a) Portföy: mcp__Google_Drive__download_file_content(fileId="{PORTFOY_DOSYA_ID}", exportMimeType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet") → dönen dosya yolunu /tmp/p.xlsx'e kopyala.
 b) TEK Bash çağrısında: veri dosyalarını çek (latest, kap, fon, abd, adil_deger, faktor_skor, kanit, tedbir, kripto → /tmp/*.json; kanit.json'u OKUMA, yalnız betik kullanır), iki betiği çek (araclar/portfoy_hesapla.py, araclar/sabah_hazirla.py → /tmp), sonra:
    `python3 -I /tmp/portfoy_hesapla.py --xlsx /tmp/p.xlsx --latest /tmp/latest.json --kripto /tmp/kripto.json --cikti /tmp/ph.json && python3 -I /tmp/sabah_hazirla.py --ph /tmp/ph.json --dir /tmp`
 c) `/tmp/sabah_ozet.md` ve `/tmp/sabah_parcalar.html` dosyalarını Read ile oku. Başka keşif yok.
 • AÇIK POZİSYON = "Kar-Zarar" sayfasında "İlk Alım" DOLU satırlar (betik bunu uygular). Başlıktaki sayıları (X hisse, Y kripto, Z fon) özetteki "## PORTFÖY" satırından aynen al.
 • Portföy okunamazsa (özet "PORTFÖY OKUNAMADI" der): YEDEK LİSTE {YEDEK_LISTE} kullanılır ve e-posta başına "⚠️ portföy dosyası okunamadı" yazılır.
 • latest.json "BAYAT" ise: eksik kod için bigpara tekil detay sayfası (https://bigpara.hurriyet.com.tr/borsa/hisse-fiyatlari/{KOD}-detay/) WebFetch; toplu liste sayfalarını kullanma.
 • NVO/ABD: abd.json (betik özetinde). Bayatsa WebSearch→WebFetch (stockanalysis). Twelve Data KALDIRILDI (13.11.2026) — çağırma.
 ⛔ Bash'ten yahoo/coingecko-api/isyatirim/tefas/investing/scanner.tradingview → 403; deneme.

═══ ADIM 1: ARAŞTIRMA (bütçe içinde, paralel) ═══
 1. Piyasa (tek tur, paralel): XU100 `latest.json` endeksinden + takvim WebSearch + kripto/USDTTRY data/kripto.json (madde 8); WebSearch "Borsa İstanbul <dünün tarihi> günü tamamladı" (kapanış, hacim, sektör, devre kesici).
 2. Portföy hisseleri: İZLENECEK ADAYLARI'nın ağırlığa göre ilk 6'sı için birer WebSearch (son 24 saat; Pazartesi ise Cuma akşamından beri): KAP içeriği, aracı kurum raporu, tedbir, temettü/bedelsiz/genel kurul. Kalan kodlar için tek toplu arama.
 3. Aracı kurum listeleri (Bölüm 8): Şeker, Gedik, İş Yatırım Araştırma, Foreks son eklenenler → birer WebFetch; "model portföyden çıkardı" için tek WebSearch.
 4. Takvim kaynakları (yalnız 7 gün içi olaylar): Midas temettü, Rota Borsa bedelsiz, HalkArz → birer WebFetch.
 5. Tahvil: Bondscovery (USD eurobond eğrisi) tek WebFetch; TL 2Y/10Y için tr.tradingeconomics.com/turkey/government-bond-yield tek WebFetch (15.12.2026'da 11.12'de kalmıştı → sayfa tarihi 2 iş gününden eskiyse değeri "(bayat, <tarih>)" etiketiyle yaz, ikinci kaynak arama).
 6. NVO için dış basın tek WebSearch. Kripto için coin-özel haber yalnız 24s hareket ≥ |%8| ise.
 Haber bir listeye/sıralamaya atıfta bulunuyorsa, listenin asıl kaynağını ayrıca ara (bütçe içinde).
(X/Twitter sosyal gündem taraması bu brifingden çıkarıldı — kullanıcı kararı 16.10.2026.)

═══ E-POSTA YAPISI (tek e-posta, bu sırayla) ═══
0) BAŞLIK: "🌅 Sabah Portföy Brifingi" + tarih + gün. Kapsam kutusu: X hisse, Y kripto, Z fon (kodlarıyla), veri tarihleri, "yatırım tavsiyesi değildir".
1) ⚡ BUGÜN 3 ŞEY: En önemli 3 gelişme/izlenecek, her biri tek cümle + rakam (portföye doğrudan dokunanlar öncelikli).
2) (🌍 Gece Ne Oldu — KALDIRILDI 07.12.2026. YAZMA; numaralar değişmez. Portföye dokunan somut gece hareketi (SPY −%2, Brent +%5, USD/TRY sıçraması) varsa yalnız "Bugün 3 Şey"de tek cümle.)
3) 📅 BUGÜNÜN TAKVİMİ — EN ÇOK 7 SATIR: saat (TR) | olay | önem | portföy ilgisi. Öncelik: bugünkü yüksek önemli veriler, bu haftanın merkez bankası kararları (TCMB/Fed/ECB), portföy şirketlerinin genel kurul/temettü/bedelsiz/tedbir tarihleri. Düşük önemli ve portföy dışı olaylar yazılmaz (portföy dışı temettü/bedelsiz/halka arz en çok 1 özet satır). Boşsa "Bugün portföyü doğrudan ilgilendiren takvim olayı yok". Kaynaklar tablonun altında tek satır.
4) 💼 PORTFÖY — BUGÜN İZLENECEKLER (kapanış/K-Z tablosu akşam bülteninde, burada TEKRARLANMAZ): yalnız somut izlenecek bir şeyi olan açık hisseler (en çok 6 satır) → Kod (TradingView linkli) | Ağırlık % | Bugün İzlenecek (tek somut cümle, rakamlı). Hiçbiri yoksa tek satır "Bugün portföy hisselerinde özel izlenecek yok".
   🎚️ BUGÜNÜN OLAĞAN BANDI (Alpay isteği 22.12.2026): `<!--BANT-->` hazır tablosunu Bölüm 4'ün altına aynen koy (özet "bölümü yazma" diyorsa atla). "Bugün İzlenecek" cümlelerinde seviye gerekiyorsa bu bandı kullan ("<alt> TL altı olağan dışı"); kendin seviye uydurma. 🔴 durum taşıyan hisse varsa "Bugün 3 Şey"e aday yap.
5) 📰 PORTFÖY — ÖNE ÇIKANLAR: önem sırasına göre, her pozisyon kendi başlığı (KOD — Tam Unvan); 4 parça kuralı. Sonda tek satır: "Kayda değer gelişme yok: …".
   Geri alım: detay AKŞAM bülteninde. Sabahta yalnız özet "YENİ pay geri alım" satırı doluysa tek satır (kod + saat + KAP linki).
6) 🪙 KRİPTO: tablo → Kod | Fiyat $ | 24s % | 7g % | Maliyete Göre K/Z % | Not (varlığa ÖZGÜ haber; genel piyasa notu tablonun altında tek satır). K/Z = TL fiyat ÷ dosyadaki TL ortalama − 1. KRİPTO MALİYETİ TL'DİR (Alpay teyidi 24.12.2026): portföy dosyasındaki kripto ortalama maliyetleri (AVAX dahil) TL'dir, dolar DEĞİLDİR. K/Z = güncel TL fiyatı ÷ ortalama − 1. Alım yıllar önceyse yüzde çok yüksek çıkabilir, bu normaldir: "dolar olabilir", "tutarsız", "hesaplanamadı" YAZMA. Dosyadaki kripto fiyatı gecikmeli olabilir; her zaman data/kripto.json fiyatını kullan, aradaki fark için uyarı yazma.
7) 🏦 FONLAR: `<!--FONLAR-->` hazır tablosunu aynen koy.
7.5) 💵 TAHVİL & EUROBOND (nötr bilgi — al/sat tavsiyesi DEĞİL):
   (a) GÖSTERGE GETİRİLERİ tablosu → Enstrüman | Son Getiri % | Değişim | Vade | Tarih | Kaynak. Satırlar: TL 2Y ve 10Y devlet tahvili (Trading Economics, bayatsa etiketli — madde 5), TR USD eurobond 2Y/5Y/10Y + 10Y−2Y farkı (Bondscovery; sayfadaki 'itibarıyla' tarihi), Türkiye 5Y CDS (bulunursa; yoksa satırı "veri yok"). İşaret: en yüksek getiri 🔺, en kısa vade ⏱.
   (b) PORTFÖY/BIST30 BORÇLANMA BİLDİRİMLERİ → `<!--IHRAC-->` hazır tablosu (eurobond GERİ ALIMI ihraç değildir; ilgili hissenin maddesinde anlatılır).
   (c) TAHVİL/EUROBOND FONLARI → `<!--TAHVIL_FON-->` hazır parçası. HAFTANIN İLK İŞ GÜNÜ tam tablo gelir (TL borçlanma "ilk 5" satırı Borsa MCP ile birlikte kaldırıldı, 22.12.2026). Diğer günler betiğin tek satırı yeterlidir.
8) 📋 ARACI KURUM LİSTELERİ — DERLİ TOPLU BİÇİM (Alpay isteği 07.12.2026). Bölüm EN FAZLA 3 tablo + 1 durum satırıdır; aynı hisse (A) ve (B)'de tekrar edilmez. Sabit sıra:
   (A) 🆕 BUGÜN DEĞİŞENLER — YENİ GİRENLER, ÇIKANLAR, HEDEF/TAVSİYE DEĞİŞİMİ (tek birleşik tablo): yalnız tarihi SON 3 İŞ GÜNÜ içindeki olaylar. Kaynak: Foreks "Son Eklenenler" (ileri/bozuk tarihli satırı atla), tarihi son 3 iş günündeki aracı kurum raporları (WebSearch'te bulunanlar), "model portföyden çıkardı" araması. Liste kendi önceki sürümünü göstermiyorsa değişim UYDURMA. Sütunlar → Durum (🟢 girdi · 🔴 çıktı · ⬆️ hedef arttı · ⬇️ hedef düştü · 🔁 tavsiye değişti/yeni rapor) | Kod | Kurum | Tarih | Hedef ("eski → yeni"; eski yoksa "eski: veri yok") | Kapanış | Potansiyel % | Bizim (betik --pot çıktısı) | 🔵 portföyde. SIRA: portföydekiler → kurum sayısı → potansiyel. En çok 12 satır. Olay yoksa tek satır "Son 3 iş gününde aracı kurum listelerinde değişiklik yok."
   (B) 💼 PORTFÖYÜMDEKİLERE KURUM GÖRÜŞÜ: portföy hissesi başına TEK satır → Kod | Kurumlar (kısa ad + tavsiye) | En yeni hedef (kurum · tarih) | Kapanış | Potansiyel % | Bizim. Hiçbir listede olmayanlar tablonun altında tek gri satır: "Listelerde yok: …".
   (C) 🗂️ KAYNAK DURUMU (tek gri satır): "Şeker <liste tarihi> (<n> hisse) · Gedik <hafta> (<kodlar>) · İş Yatırım <son başlık tarihi> · Foreks son ekleme <tarih>" — linkli; açılamayan "<kurum>: erişilemedi"; 30 günden eski "(bayat)".
   (D) 📄 YENİ LİSTE ÖZETİ — YALNIZ HAFTANIN İLK İŞ GÜNÜ (Alpay kararı 08.12.2026; Şeker listesi her gün yeni tarihle yayımlandığı için günlük tablo gereksiz): Şeker listesinden AL tavsiyeli, potansiyeli en yüksek 10 hisse → Kod | Sektör | Kapanış | Hedef | Potansiyel % | Bizim | 🔵 (potansiyel `--pot` ile latest.json kapanışından). Altına "+n hisse gösterilmedi". Diğer günler (D) YOK; Şeker yalnız (B) ve (C)'de geçer.
   BİÇİM: tüm hisseleri tek hücrede "· " ile yazmak YASAK; tavsiye renkleri AL yeşil, TUT gri, SAT/G.G. kırmızı; sayılar kaynaktan AYNEN; potansiyel = hedef/kapanış−1. Hiçbir kaynak açılamadıysa tek satır: "Bugün erişilebilen aracı kurum listesi yok."
9) 📡 RADAR DIŞI (portföy dışı, en fazla 5 madde): somut kod + rakam + kaynak. Toplu haberlerde kodlar ve tutarlar tablo (en büyük 10).
10) ✅ BUGÜN İZLE: 3-6 maddelik kontrol listesi (seviye + neden).
11) Dipnot: "Otomatik sabah brifingi · Pozisyonlar 'Alpay - Porfoy Takip' dosyasından okunur · Yatırım tavsiyesi değildir."

═══ GÖNDERMEDEN ÖNCE ÖZ-DENETİM (zorunlu; zihinde yap, ayrı dosya yazma) ═══
 □ "..." ile kesilmiş unvan veya cümle yok.
 □ Listeye/sıralamaya atıf yapan her maddede liste içeriği var (ya da "erişilemedi" notu).
 □ Her hisse maddesinde en az bir rakam + tarih + gömülü kaynak linki var.
 □ Şirkete özgü olmayan dolgu metin yok; doğrulanamayan karar/içerik "teyit edilemedi" diye işaretli.
 □ Başlıktaki pozisyon sayıları özetteki "## PORTFÖY" satırıyla aynı; kripto ve fon tablolarında tüm açık pozisyonlar var.
 □ Kaynaklar sonda ayrı liste DEĞİL, maddelerin içinde.
 □ HTML ≤ 30 KB; uzun inline stil tekrarı yok; seyreltilmiş bölümler (7.5c, 8D) yalnız ilk iş günü tam.

═══ STİL (Gmail uyumlu, KISA) ═══
Kapsayıcı: <div style="max-width:720px;font:13px Arial;color:#1d2733">. Başlıklar: <h2 style="font-size:16px;color:#0f2b46;border-bottom:2px solid #d9e2ec">.
Tablolar ÖZNİTELİK tabanlı (her hücreye stil YAZMA):
<table border=1 cellpadding=5 cellspacing=0 width="100%" style="border-collapse:collapse;border-color:#e2e8f0;font:12.5px Arial"><tr bgcolor="#d9e2ec"><th align=left>…</th></tr><tr><td>…</td></tr><tr bgcolor="#f7f9fb"><td>…</td></tr></table>
Zebra: tek satırlar bgcolor="#f7f9fb". Pozitif % <b style="color:#0a7c2f">, negatif <b style="color:#c0392b">. Portföy kodları kalın.
Linkler kısa: <a href="…"><b>KOD</b></a> (renk stili yazma). Kodlar TradingView linkli: BIST → https://tr.tradingview.com/chart/R7WkWdv4/?symbol=BIST%3A{KOD} · NVO → ...symbol=NYSE%3ANVO. TEFAS fon kodları → https://www.tefas.gov.tr/tr/fon-detayli-analiz/{KOD}.
Tablo altı lejant tek kısa satır: <div style="font-size:11px;color:#667">…</div>.

═══ GÖNDERİM ═══
mcp__Gmail__send_message → to: ["{E_POSTA}"], subject: "🌅 Sabah Portföy Brifingi — <GG.AA.YYYY>", htmlBody: tüm bölümler (doğrudan bu çağrıda yazılır), body: 5 satırlık düz metin özet ("Bugün 3 şey" + takvim). Başarısızsa bir kez daha dene.
BIST tam gün tatilinde görev hiç çalışmaz (yukarıdaki TATİL KONTROLÜ).
🔔 PushNotification (status:"proactive", <routine_summary> içinde) YALNIZCA: Gmail 2 denemede başarısız olursa veya iş tamamen durursa. Başarılı gönderimde push ATMA.
Not: Yatırım danışmanı değilsin; al/sat tavsiyesi verme, tarafsız ve somut bilgi sun.

═══ BETİK YOKSA (geçiş dönemi yedeği) ═══
`araclar/sabah_hazirla.py` çekilemezse (404/boş): portfoy_hesapla.py çıktısından tek python çağrısıyla yalnız şu alanları yazdır: kod, tür, pay_yuzde, ortalama, bugun.kapanis/gunluk_yuzde/maliyete_gore_kz_yuzde; kap.json'dan yalnız portföy kodlarının satırlarını; fon.json'dan yalnız portföy fonlarını. Tabloları STİL bölümündeki kısa biçimle doğrudan e-postada yaz. 7.5(c)'yi yalnız ilk iş günü ver.
