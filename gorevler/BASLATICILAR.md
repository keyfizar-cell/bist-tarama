# Zamanlanmış görev başlatıcıları

Her zamanlanmış görevin prompt'u yalnız aşağıdaki kısa başlatıcıdır; asıl talimat `gorevler/<dosya>.md` içindedir.
Bülten görevlerinde başlatıcının ALTINA, Araştırma görevinin otomatik yönettiği `═══ EK ÜCRETSİZ KAYNAK ENTEGRASYONU` bloğu gelir (o blok yalnız görevde durur, burada değil).
Bir görev yeniden kurulursa (ör. bağlantı temizliği) prompt = aşağıdaki başlatıcı + GİZLİ PARAMETRELER bloğu + (bültenlerde) görevdeki güncel EK bloğu.

## GİZLİ PARAMETRELER (07.11.2026)
Repo herkese açık olduğu için talimat dosyalarında kişisel değerler yer tutucuyla geçer. Gerçek değerler
YALNIZ zamanlanmış görevin kendi prompt'unda, başlatıcının hemen altındaki şu blokta durur
(değerler bu dosyaya, repoya veya GitHub'a YAZILMAZ; görevden `get_trigger` ile okunur):

```text
═══ GİZLİ PARAMETRELER (yalnız bu görevde; talimat dosyasındaki yer tutucuları bu değerlerle değiştirerek uygula; bu değerleri hiçbir repo dosyasına, GitHub'a veya e-posta dışı bir çıktıya yazma) ═══
{E_POSTA} = <alıcı e-posta adresi>
{PORTFOY_DOSYA_ID} = <Google Drive portföy tablosu kimliği>        (yalnız bültenlerde)
{YEDEK_LISTE} = <tarih + türe göre açık pozisyon kodları>          (yalnız bültenlerde)
```
| Görev | E_POSTA | PORTFOY_DOSYA_ID | YEDEK_LISTE |
|---|---|---|---|
| Sabah Portföy Brifingi | ✓ | ✓ | ✓ |
| Günlük Portföy Bülteni | ✓ | ✓ | ✓ |
| BIST Veri Kaynağı Alternatif Araştırması | ✓ | — | — |
| BIST Tarama Sağlık Nöbeti | — | — | — |

## Sabah Portföy Brifingi
- Görev ID: `trig_01DaVTFUontesJ7gXp78zAqV`
- Talimat: `gorevler/sabah_brifingi.md`
- EK bloğu görevde: evet

```text
═══ İNCE BAŞLATICI v2 — Sabah Portföy Brifingi (08.12.2026, kredi tasarrufu) ═══
Bu görevin TAM talimatı repoda sürüm kontrollü tutulur: gorevler/sabah_brifingi.md. İLK İŞ olarak Bash ile (tek çağrıda) çek:
for i in 1 2 3; do curl -sSf --max-time 30 "https://raw.githubusercontent.com/keyfizar-cell/bist-tarama/main/gorevler/sabah_brifingi.md?cb=$(date +%s%N)" -o /tmp/gorev.md && [ -s /tmp/gorev.md ] && break; sleep 20; done
curl -sS --max-time 30 "https://raw.githubusercontent.com/keyfizar-cell/bist-tarama/main/SISTEM_DURUMU.md?cb=$(date +%s%N)" | sed -n '/^## 6\./,/^## 7\./p' > /tmp/sistem.md
Sonra /tmp/gorev.md dosyasını Read ile BAŞTAN SONA oku ve oradaki talimatı uygula — o dosya bu görevin talimatının kendisidir. /tmp/sistem.md yalnız SISTEM_DURUMU Bölüm 6'dır (kalıcı kararlar ve KALDIRILANLAR; tasarruf için diğer bölümler çekilmez); çelişkide o geçerlidir.
Talimat dosyası 3 denemede çekilemezse (HTTP hatası veya boş dosya): hiçbir şey uydurma, işi yapma; PushNotification (status:"proactive", <routine_summary> içinde) ile "Sabah Portföy Brifingi: talimat dosyası gorevler/sabah_brifingi.md çekilemedi — görev bu çalışmada yapılmadı" uyarısı gönder ve bitir.
Aşağıdaki "═══ EK ÜCRETSİZ KAYNAK ENTEGRASYONU" bloğu talimatın PARÇASIDIR: dosyadaki ilgili bölümlere yerleştirerek uygula. Bu blok Araştırma görevi tarafından otomatik güncellendiği için repoda değil burada durur. EK bloğu ile aşağıdaki TASARRUF ÇERÇEVESİ çelişirse TASARRUF ÇERÇEVESİ geçerlidir.

═══ TASARRUF ÇERÇEVESİ v2 (Alpay isteği 08.12.2026; talimat dosyasıyla çelişirse BU geçerlidir; /tmp/gorev.md "talimat v2.0" içeriyorsa oradaki aynı kurallar zaten budur) ═══
1. Portföy: Drive xlsx'i indir, sonra TEK Bash çağrısında araclar/portfoy_hesapla.py ve araclar/sabah_hazirla.py'yi raw.githubusercontent'tan /tmp'ye çek; portfoy_hesapla.py --xlsx /tmp/p.xlsx --latest /tmp/latest.json --cikti /tmp/ph.json çalıştır; sabah_hazirla.py varsa --ph /tmp/ph.json --dir /tmp ile çalıştırıp /tmp/sabah_ozet.md ve /tmp/sabah_parcalar.html'i BİRER kez oku. sabah_hazirla.py yoksa (404) ph.json'dan yalnız gereken alanları tek python satırıyla yazdır. xlsx'i openpyxl ile gezme, ham JSON dosyalarını Read ile açma.
2. E-POSTAYI DOĞRUDAN mcp__Gmail__send_message ÇAĞRISINDA YAZ: Python ile HTML üretip dosyaya yazma ve geri okuma YOK. HTML hedefi ≤30 KB. Tablolar öznitelik tabanlı kısa biçimde: <table border=1 cellpadding=5 cellspacing=0 width="100%" style="border-collapse:collapse;border-color:#e2e8f0;font:12.5px Arial"><tr bgcolor="#d9e2ec"><th align=left>…; zebra satırlar <tr bgcolor="#f7f9fb">; hücrelere stil yazma; linkler <a href="…"><b>KOD</b></a>. (Talimattaki uzun th/td stil kuralının yerine geçer.)
3. Araştırma bütçesi: WebSearch ≤10, WebFetch ≤12; bağımsız çağrıları aynı turda paralel gönder. Ayrı hisse araması yalnız somut tetikleyicisi olan (KAP bildirimi, |gün%|≥5, 52H dibe/zirveye ≤%1, RSI<25 veya >75, hacim ≥2x) en çok 6 hisse için (ağırlığa göre); diğerleri tek toplu arama; sessiz kodlar "Kayda değer gelişme yok".
4. DENEME (08.12.2026'da boşa çağrı oldu): kap.org.tr WebFetch (yalnız link ver), fintables.com akış, ekonomist.com.tr/kap-haberleri, coingecko.com, tradingeconomics.com/…/calendar, uscmarkets.com. KAP içeriği için haber sitesi WebSearch'ü (paratic, borsatek, cnbce, hibya, foreks).
5. Borsa MCP (saidsurucu) KALDIRILDI (22.12.2026, Alpay kararı; barındırılan sunucu 18.12'den beri 503/zaman aşımı) — mcp__saidsurucu_-_MCP__* araçlarını ÇAĞIRMA. XU100: data/latest.json endeks.XU100; ekonomik takvim: tek WebSearch; kripto/USDTTRY: Paribu sayfaları (paribu.com/fiyat/avax, /xrp, /usdt, /floki) tek WebFetch'ler; fon: yalnız fon.json; TL 2Y/10Y: Trading Economics, bayat/ayrışıksa BloombergHT (EK).
6. Seyreltme (Alpay kararı 08.12.2026): Bölüm 7.5(c) tahvil/eurobond fon tablosu YALNIZ haftanın ilk iş günü tam (diğer günler tek satır: 1Y getiri aralığı + en yüksek fon); Bölüm 3 takvim EN ÇOK 7 satır (yüksek önemli + portföyle ilgili); Bölüm 8(D) "en iyi 10" tablosu YALNIZ haftanın ilk iş günü (diğer günler Şeker yalnız (B) ve (C)'de).
7. Ara anlatım tek satır; hafıza okuma/yazma yok; öz-denetimi zihinde yap.

(Ardından görevde: GİZLİ PARAMETRELER — repoya yazılmaz; KULLANICI KURALI — TEFAS FON LİNKLERİ; EK ÜCRETSİZ KAYNAK ENTEGRASYONU.)
```

## Günlük Portföy Bülteni
- Görev ID: `trig_01UjjJQe3p9x4D5SZc484Ryt`
- Talimat: `gorevler/aksam_bulteni.md`
- EK bloğu görevde: evet

```text
═══ İNCE BAŞLATICI — Günlük Portföy Bülteni (08.12.2026) ═══
Bu görevin TAM talimatı repoda sürüm kontrollü tutulur: gorevler/aksam_bulteni.md. İLK İŞ olarak Bash ile iki dosyayı çek:
for i in 1 2 3; do curl -sSf --max-time 30 "https://raw.githubusercontent.com/keyfizar-cell/bist-tarama/main/gorevler/aksam_bulteni.md?cb=$(date +%s%N)" -o /tmp/gorev.md && [ -s /tmp/gorev.md ] && break; sleep 20; done
curl -sS --max-time 30 "https://raw.githubusercontent.com/keyfizar-cell/bist-tarama/main/SISTEM_DURUMU.md?cb=$(date +%s%N)" | sed -n '/^## 6\./,/^## 7\./p' > /tmp/sistem.md
Sonra /tmp/gorev.md dosyasını Read ile BAŞTAN SONA oku (uzunsa parça parça; hiçbir bölümü atlama) ve oradaki talimatı AYNEN uygula — o dosya bu görevin talimatının kendisidir. /tmp/sistem.md yalnız SISTEM_DURUMU Bölüm 6'dır (kalıcı kararlar ve KALDIRILANLAR; tasarruf için diğer bölümler çekilmez); çelişkide o geçerlidir.
Talimat dosyası 3 denemede çekilemezse (HTTP hatası veya boş dosya): hiçbir şey uydurma, işi yapma; PushNotification (status:"proactive", <routine_summary> içinde) ile "Günlük Portföy Bülteni: talimat dosyası gorevler/aksam_bulteni.md çekilemedi — görev bu çalışmada yapılmadı" uyarısı gönder ve bitir.
Bu oturuma send_later ile gelen "DEVAM:" mesajında talimat bu oturumda zaten okunmuşsa yeniden çekmen gerekmez; okunmamışsa (ör. bağlam özetlendiyse) yukarıdaki gibi yeniden çek.
Aşağıdaki "═══ EK ÜCRETSİZ KAYNAK ENTEGRASYONU" bloğu talimatın PARÇASIDIR: dosyadaki ilgili bölümlere yerleştirerek uygula. Bu blok Araştırma görevi tarafından otomatik güncellendiği için repoda değil burada durur.
```

## BIST Tarama Sağlık Nöbeti
- Görev ID: `trig_01KGyiz4sASMZ3jUXM67gce8`
- Talimat: `gorevler/saglik_nobeti.md`
- EK bloğu görevde: hayır

```text
═══ İNCE BAŞLATICI — BIST Tarama Sağlık Nöbeti (07.12.2026) ═══
Bu görevin TAM talimatı repoda sürüm kontrollü tutulur: gorevler/saglik_nobeti.md. İLK İŞ olarak Bash ile dosyayı çek:
for i in 1 2 3; do curl -sSf --max-time 30 "https://raw.githubusercontent.com/keyfizar-cell/bist-tarama/main/gorevler/saglik_nobeti.md?cb=$(date +%s%N)" -o /tmp/gorev.md && [ -s /tmp/gorev.md ] && break; sleep 20; done
Sonra /tmp/gorev.md dosyasını Read ile BAŞTAN SONA oku ve oradaki talimatı AYNEN uygula — o dosya bu görevin talimatının kendisidir. (Tasarruf: bu görev SISTEM_DURUMU.md okumaz; talimat kendi içinde yeterlidir.)
Talimat dosyası 3 denemede çekilemezse (HTTP hatası veya boş dosya): hiçbir şey uydurma, işi yapma; PushNotification (status:"proactive", <routine_summary> içinde) ile "BIST Tarama Sağlık Nöbeti: talimat dosyası gorevler/saglik_nobeti.md çekilemedi — görev bu çalışmada yapılmadı" uyarısı gönder ve bitir.
```

## BIST Veri Kaynağı Alternatif Araştırması
- Görev ID: `trig_01ViuA5ZKASerVpJMqYkoeoz`
- Talimat: `gorevler/veri_kaynagi_arastirma.md`
- EK bloğu görevde: hayır

```text
═══ İNCE BAŞLATICI — BIST Veri Kaynağı Alternatif Araştırması (07.12.2026) ═══
Bu görevin TAM talimatı repoda sürüm kontrollü tutulur: gorevler/veri_kaynagi_arastirma.md. İLK İŞ olarak Bash ile iki dosyayı çek:
for i in 1 2 3; do curl -sSf --max-time 30 "https://raw.githubusercontent.com/keyfizar-cell/bist-tarama/main/gorevler/veri_kaynagi_arastirma.md?cb=$(date +%s%N)" -o /tmp/gorev.md && [ -s /tmp/gorev.md ] && break; sleep 20; done
curl -sS --max-time 30 "https://raw.githubusercontent.com/keyfizar-cell/bist-tarama/main/SISTEM_DURUMU.md?cb=$(date +%s%N)" | sed -n '1,/^## 8\./p' > /tmp/sistem.md
Sonra /tmp/gorev.md dosyasını Read ile BAŞTAN SONA oku (uzunsa parça parça; hiçbir bölümü atlama) ve oradaki talimatı AYNEN uygula — o dosya bu görevin talimatının kendisidir. /tmp/sistem.md'yi de oku (yalnız Bölüm 1–7; değişiklik günlüğü tasarruf için kesildi): güncel sürümler, kararlar ve KALDIRILANLAR oradadır; çelişkide SISTEM_DURUMU.md geçerlidir.
Talimat dosyası 3 denemede çekilemezse (HTTP hatası veya boş dosya): hiçbir şey uydurma, işi yapma; PushNotification (status:"proactive", <routine_summary> içinde) ile "BIST Veri Kaynağı Alternatif Araştırması: talimat dosyası gorevler/veri_kaynagi_arastirma.md çekilemedi — görev bu çalışmada yapılmadı" uyarısı gönder ve bitir.
```
