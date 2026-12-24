---
name: keyfizar-haftalik
description: KeyfiZar YouTube kanalı için haftalık short partisi. Her Cumartesi bulut görevi 7 short üretir: 4 deyim/atasözü + 3 "Dergi Anketi" (90'lar 2000'ler Türkiyesi nostaljisi ve güncel/genç konular; her biri farklı yaş grubuna) (senaryo, XTTS sesi, dikey 1080x1920 film, 3 marka katmanı, kalite kontrolü, meta.json), her birini ertesi günden başlayarak günde bir 19:00'a zamanlar, özel icerik-uretim deposuna gönderir ve Türkçe özet yazar. Stili Claude seçer (haftalık parti istisnası). "haftalık short partisi", "bu haftanın shortlarını üret", "7 short hazırla", "anket short", "dergi anketi", "90'lar 2000'ler Türkiyesi" gibi isteklerde kullanılır.
---

# KeyfiZar haftalık short partisi

Bu beceri bir bulut görevinin (Claude Code bulut, ortam `bist-tarama`, kaynaklar: `keyfizar-cell/bist-tarama` +
`keyfizar-cell/icerik-uretim`) her Cumartesi adım adım izlediği talimattır. Elle tek video istendiğinde KULLANILMAZ
(o zaman eski kural: numaralı stil listesi + Alpay seçer).

**Önce oku:** `bist-tarama/CLAUDE.md` ve `bist-tarama/.claude/skills/keyfizar-icerik/SKILL.md` (marka, ses, küfür, stil, ücretli araç kuralları — bu belgedeki her şeyden önce
gelir), `icerik-uretim/README.md` (meta.json alanları), `icerik-uretim/stiller.md`,
`.claude/skills/cinematic-film/SKILL.md`. Tüm yazışma Türkçe.

## Değişmez kurallar
- **Ücretli hiçbir şey yok:** ücretli TTS, AI görsel, HeyGen bulut modelleri, ✦ işaretli stiller (50, 64, 65) kullanılmaz.
- **Kişisel veri yok:** referans ses, e-posta, Drive kimliği depoya, meta.json'a, commit mesajına yazılmaz.
- **Referans ses depoya girmez:** yalnız geçici dizinde (`$TMPDIR` / `/tmp/kz-ref/`) durur, iş bitince silinir.
- **Hata = o videoyu atla.** Bir video herhangi bir adımda iki denemede düzelmezse klasörünü sil, özetin "Atlananlar"
  bölümüne nedeniyle yaz, kalanlarla devam et. Tek bir hata partiyi durdurmaz.
- `bist-tarama`ya bu görevde yazılmaz (yalnız okunur). Yalnız `icerik-uretim/videolar/<yeni klasörler>/` ve
  `icerik-uretim/stiller.md` (✅ işareti) değişir.

## Adımlar

### (a) Depoları güncelle
```bash
git -C bist-tarama pull --ff-only; git -C icerik-uretim pull --ff-only
```
Kurulum (tümü ücretsiz): `pip install "torch==2.8.0" "torchaudio==2.8.0" --index-url https://download.pytorch.org/whl/cpu`
(torch ≥ 2.9 coqui-tts için ayrıca torchcodec ister) + `pip install coqui-tts "transformers<5" faster-whisper six skia-python numpy pillow
soundfile scipy` (coqui-tts transformers 5.x ile sentezde `get_seq_length` hatası verir; 4.57.x çalışıyor); ilk XTTS çağrısı modeli (~1,8 GB) indirir; ffmpeg yoksa `apt-get install -y ffmpeg`. `python3 .claude/skills/cinematic-film/scripts/check_setup.py` çalıştır.
Anketler için ayrıca `icerik-uretim/sablonlar/revideo-anket/README.md` "Kurulum" (npm + 3 yazı tipi, ~10 sn; Revideo telemetrisi `DISABLE_TELEMETRY=true` ile kapalı).

### (a2) Haftalık analizi oku (24.12.2026)
`icerik-uretim/istatistik/rapor.md` (her Cuma yenilenir): medyanı yüksek konu ve görüntü ailesine ağırlık ver, en düşüğü
azalt; özette tek cümleyle hangi veriye dayandığını yaz. En az 3 videosu olmayan gruptan sonuç çıkarma. Kesin kurallar
(4 + 3 karışımı, stil havuzu, marka, argo sınırı, doğrulama) rapordan önce gelir. Dosya yoksa atla, partiyi durdurma.

### (b) 4 deyim / atasözü seç
Haftalık karışım (Alpay kararı 16.12.2026): **4 deyim/atasözü + 3 Dergi Anketi = 7 short.** Anket bulunamaz ya da
atlanırsa yerine deyim konmaz; parti eksik kalır, özette yazılır.
1. Kullanılmışları topla: `icerik-uretim/yuklenenler.json` anahtarları + `videolar/*/meta.json` (`baslik`, `aciklama`,
   `etiketler`) + `stiller.md`'deki video adları. Aynı ya da çok benzer bir söz seçilmez.
2. Çeşitlilik: en az 1 atasözü + en az 1 deyim (tercihen 2+2); konular farklı (hayvan, yemek, para, aile, iş, yolculuk, doğa...);
   en çok 1 argo/küfürlü söz (küfür kuralına göre işlenir).
3. Yalnız anlamı ve (varsa) kökeni sağlam kaynakta (TDK Güncel Türkçe Sözlük / Atasözleri ve Deyimler Sözlüğü,
   ansiklopedi) doğrulanabilen sözler. Doğrulanamayanı bırak, başka söz seç.

### (b2) 3 Dergi Anketi seç (dergi/test sayfası tadında etkileşim short'ları)
Amaç: yorum ve paylaşım almak; izleyici kendini bir yaş grubunda bulsun. **3 anket = 3 farklı yaş grubu.**

| Grup | Yaş | Kanca dünyası |
|---|---|---|
| Z | 13–24 | sınav (LGS/YKS), okul, oyun, sosyal medya akımları, yapay zekâ, dizi/müzik, ilk iş, harçlık |
| Y ("90'lar çocukları") | 25–40 | Tazo, kaset, çevirmeli internet ve internet kafe, MSN, ankesörlü telefon kartı, atari salonu, okul kantini, yerli çizgi film/dizi kuşağı |
| X | 41–56 | 80'ler-90'lar TV kuşağı, ilk cep telefonu, plak/kaset, mahalle oyunları, ilk bilgisayar |
| 57+ | 57+ | radyo kuşağı, mahalle kültürü, eski bayram ve okul anıları, "bizim zamanımızda" |

- **Haftalık dönüşüm:** her hafta bir grup dışarıda kalır. Geçen haftanın anketlerinde (`videolar/*/meta.json`,
  `oynatma_listesi: "Dergi Anketleri"`, `yas-<grup>` etiketi) bulunmayan grup bu hafta mutlaka girer. Gruplardan en az biri **"90'lar 2000'ler Türkiyesi"** alt serisinden (nostalji), en az biri
  **güncel** konudan olur.
- **Güncel konu bulma:** en çok 3 `WebSearch` (gençlerin gündemi, haftanın popüler dizi/oyun/müzik/teknoloji başlığı).
  Haberin kendisi değil, ondan çıkan zararsız soru kullanılır ("Ödev için yapay zekâ kullanır mısın?").
- **Biçimler** (haftada en az 2 farklı biçim):
  1. *Kaçını hatırlıyorsun?* — 5 madde, sonunda puan: 0–1 "Gençsin", 2–3 "Arada kalmışsın", 4–5 "Tam 90'lar çocuğu".
  2. *A mı B mi?* — iki seçenek, "Takımını seç".
  3. *Hangisi sensin?* — 3–4 seçenek (A/B/C/D), her biri tek satırlık tip ("A: Kaset saran", "B: CD'ci"...).
  4. *Tamamla* — yarım bırakılmış nostaljik cümle/replik değil, durum ("Çevirmeli internete bağlanırken sen...").
- **Kurallar:**
  - Anket sonucu, yüzde, "Türkiye'nin %70'i..." gibi istatistik **uydurulmaz**; sonuçlar yorumlarda toplanır.
  - Nostalji olguları (yıl, fiyat, ilk çıkış tarihi) kaynakta doğrulanır, `fact_notes`'a yazılır; doğrulanamayan
    yıl/fiyat söylenmez.
  - Marka, dizi, ünlü yalnız **adıyla** anılabilir: logo, görüntü, müzik, jenerik, replik sesi kullanılmaz; kimse
    küçümsenmez, kuşaklar birbirine karşı aşağılanmaz (şakalaşma serbest).
  - Siyaset, din, kumar/bahis, alkol, sağlık iddiası yok; dil 13 yaşa uygun (küfür kuralı burada da geçerli).
- Kullanılmış anketler (b)-1'deki gibi toplanır; aynı konu 8 hafta içinde tekrarlanmaz.
- **OmniFacts'ten ayrışma (Alpay kararı 17.12.2026):** OmniFacts'in İngilizce "90s Magazine Quiz" ve "Only Real Ones
  Know" (Gen Z) serileri var. KeyfiZar anketleri **Türkiye'ye özgü** olur: yerli dizi/TV kuşağı, okul ve sınav
  sistemi, mahalle, bayram, yerli ürün/yer, Türkçe internet kültürü. Küresel teknoloji/internet tarihi, ABD
  karşılaştırması, İngilizce argo ve kelime kökeni gibi OmniFacts konuları seçilmez.

### (c) Senaryo (her video için)
- `script.json` (cinematic-film biçimi): 20–45 sn konuşma ≈ 50–110 kelime, 5–8 satır.
- Akış: söz (kanca) → kısa sahne/hikâye → **anlamı** → (varsa) köken → izleyiciye soru + "KeyfiZar'ı takip et".
- **Uydurma yok.** Köken belirsizse "rivayete göre" de; hiç bilinmiyorsa köken satırı konmaz. Her iddia için
  `fact_notes`'a kaynak notu yaz.
- `spoken` alanı: sayılar yazıyla; kanal adı `spoken`'da da `KeyfiZar` yazılabilir: `xtts_say.py` okumadan önce onu
  kendiliğinden tek kelime "Keyfizar" (ekleriyle, kesme işaretsiz: "Keyfizarı") yapar; "Keyfi Zar" diye AYRI YAZILMAZ
  (araya duraksama girer). Ekranda/altyazıda/meta'da yine `KeyfiZar`. Küfür: `spoken`'da yer tutucu kelime ("tatata"), ekranda yıldız/`SANSÜR`, seste bip.
- **Anket senaryosu** (deyim akışının yerine): kanca soru ("90'lar çocukları, bunu bilen kaldı mı?") → 3–5 seçenek
  ya da madde, her biri ekranda harf/numarayla (A/B/C, 1–5) ve kısa beklemeyle → puan/sonuç ya da "takımını seç" →
  "Cevabını yorumlara yaz: A mı, B mi, C mi? KeyfiZar'ı takip et." Süre ve kelime sınırı aynı (20–45 sn).
  Seçenek yazıları ekranda en az 1,5 sn kalır (izleyici okuyabilsin).

### (d) Referans ses
Google Drive bağlayıcısıyla başlıkta `BelgeselSesi.wav` ara (`İçerik Üretim` klasörü), içeriğini indir,
`/tmp/kz-ref/BelgeselSesi.wav` olarak kaydet. Bulunamazsa partiyi durdurma: özete "referans ses bulunamadı" yaz ve
görevi bitir (sentetik/ücretli ses kullanma).

### (e) Üretim — dikey 1080x1920
Stil seçimi (haftalık parti istisnası, CLAUDE.md):
- **Stil havuzu (kanal ayrımı, 17.12.2026):** yalnız KeyfiZar stilleri: 1–8, Lemo **9–43, 60–65, 70–74**, 108–114, 116–118. Lemo 44–59, 66–69, 75–107 OmniFacts'indir, kullanılmaz.
- 4 deyimde 4 farklı stil, 3 ankette stil 112 (3 farklı palet); son 2 haftada (`stiller.md` ✅ tarihleri ve `yuklenenler.json` zamanları) kullanılanlar
  tercih edilmez; ✦ stiller asla. İçeriğe uyan, bu ortamda üretilebilir stil seç.
- Hızlı yol: cinematic-film motoru (`look`: wall/slate/charcoal/paper/studio/blueprint/night + özel renk) ya da
  HyperFrames (stil 108; her komutta `HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1`). Opuscar stilleri (9–107)
  bu motorlarla görünümü uyarlanarak ya da lemo-opuscar klonlanarak (`git clone --depth 1`, depoya kopyalanmaz)
  yapılabilir; `icerik-uretim/sablonlar/` altındaki hazır şablonlar (golge-oyunu, casus-jenerigi, tek-cizgi,
  kazima-edit) varsa onları kullan.

**Kadraj kuralı (24.12.2026):** görüntü en geç 3 sn'de bir değişir (yeni açı, yer ya da özne; yazının değişmesi
sayılmaz) ve ilk 1,5 sn'de olay görünür. Yalnız yazıya dayalı tema seçilmez: karakter ya da küçük bir hikâye olur.
Haftada en az 2 short 116 (derinlikli fotoğraf), 117 (3B karakter) ya da 118 (harita) ile yapılır; motor herkese açık
OmniFacts deposunda: `git clone --depth 1 https://github.com/alpayaydemir-ui/SonyBraviaVH1 /tmp/omni && bash /tmp/omni/tools/sahne/kur.sh`,
kullanım `/tmp/omni/tools/sahne/README.md`. 720x1280 üretip `--buyut 1080x1920` ile büyüt.

**Verimlilik (Alpay kararı 24.11.2026 — kullanım limiti; aşağıdaki akıştan ÖNCE gelir):**
- Önce 7 videonun senaryosunu bitir, sonra **tek seslendirme süreci** başlat: tüm videoların tüm take'lerini sırayla
  üreten tek bir arka plan komutu (XTTS modeli bir kez yüklenir); `run_in_background` + bitince tek bildirim.
  Satır satır izleme, ara mesaj yok. Beklerken sahneleri yaz.
- Hazır şablonu olan stili tercih et (`icerik-uretim/sablonlar/`, `stiller.md` şablon sütunu); `--probe` karelerine
  yalnız yeni (şablonsuz) stilde ve tek temas kartı olarak bak.
- 7 render'ı da tek arka plan komutunda sırayla çalıştır (tek bildirim).
- Render bulutta (Actions) yapılmaz: harcanan limit CPU süresi değil mesaj/araç çağrısı sayısıdır; render tek komut
  ve tek bildirimle zaten ucuzdur, Actions'a taşımak yalnız risk ekler.

Akış (cinematic-film, proje geçici dizinde, ör. `/tmp/kz/<sira>-<ad>/`):
1. `script.json` → her take için satırları boş satırla ayrılmış bir `.txt`.
2. Ses: `python3 scripts/xtts_say.py /tmp/kz-ref/BelgeselSesi.wav <take>.txt <proje>/audio/takes/<take>.wav`
   (XTTS v2 + Whisper denetimi; tohum puanı < 0.90 kalan satır varsa satırı sadeleştirip yeniden üret).
   Tek take'te 7 satır CPU'da ~10 dk sürer. Betik her satırı son kelimeden sonraki ilk gerçek sessizlikte keser
   (sönümlü) ve sonrasında hâlâ ses kalan tohumu (uydurma "gi" gibi kuyruk) eler; günlükte `kuyruk temiz/KİRLİ`
   yazar. Kapanış satırı da artık ≥ 0.97 almalı; "UYARI … temiz kuyruklu tohum yok" çıkan satırı dinle ya da yeniden üret.
3. `split_takes.py` → `build_narration.py` (zamanlama `audio/timing.json`).
4. **Yazı tipleri (atlanırsa altyazı taşar):** `cond` rolü için Bebas Neue'yu her zaman dosya olarak koy:
   `curl -sSfL -o <proje>/fonts/cond.ttf https://raw.githubusercontent.com/google/fonts/main/ofl/bebasneue/BebasNeue-Regular.ttf`
   (`get_fonts.py` sistemde Impact bulursa onu kullanır; Impact geniş olduğu için dikeyde 6 kelimelik altyazı satırı
   taşar). El yazısı gerekiyorsa `hand.ttf` = Kalam Bold (`ofl/kalam/Kalam-Bold.ttf`). Türkçe glifleri
   (İ Ş Ğ ı ş ğ) `skia.Typeface.unicharsToGlyphs` ile denetle; sonra `prep_assets.py`.
5. `scene.py` yaz; `render.py --probe` ile her satırdan bir kare 540x960 al ve **bak**. Dikeyde görünen dünya
   genişliği 3840/zoom: en geniş yazı satırı bunun %85'ini geçmesin. İçeriği karenin üst %62'sine koy
   (altta altyazı bandı).
6. `render.py --cues` → `build_sfx.py` → `mix_soundtrack.py --sfx-db -6` → `render.py --size 1080x1920 --workers 3 --out out/temiz.mp4 --audio audio/mix.m4a`
   (4 çekirdekte 34 sn ≈ 5 dk).
7. `burn_captions.py --project <proje> --video out/temiz.mp4 --audio audio/mix.m4a --style highlighter --out out/altyazili.mp4`
   (**yollar proje köküne göre göreli verilir**; mutlak `--out` yolu betikte hata verir). Dikeyde uzun Türkçe
   kelimeler taşarsa `captions.chunks_for`'u daha kısa parçalarla (≤ 4 kelime / 24 harf) değiştiren küçük bir
   sarmalayıcı yaz; `burn_captions` "spawn" havuzu kullandığı için yamayı modül düzeyinde bırak, `main()`'i
   `if __name__ == "__main__":` altında çağır (yoksa alt süreçler sonsuz döngüye girer) →
   `marka.py --video <proje>/out/altyazili.mp4 --out <proje>/out/markali.mp4`.
8. Son kodlama (boyut ve ses seviyesi, ~18 MB / 34 sn):
   `ffmpeg -i out/markali.mp4 -vf hqdn3d=3:3:4:4 -c:v libx264 -preset slow -crf 26 -pix_fmt yuv420p -af loudnorm=I=-14:TP=-1.5:LRA=11 -c:a aac -b:a 160k -ar 48000 -movflags +faststart video.mp4`

**Anket görünümü:** stil **112 · Optik Form Testi** — `icerik-uretim/sablonlar/revideo-anket/` (Revideo, MIT;
`README.md` akışı: spec.json → sessiz video → cinematic-film 7–8. adımlar). Üst bant "KeyfiZar · Test Köşesi" 2. marka
katmanıdır. 3 ankette 3 farklı palet. OmniFacts'in dergi görünümü (pastel sayfa, halftone, VHS izi, Memphis
süsleri) kullanılmaz. Şablon bozulursa o anket stil havuzundaki (aşağıda) başka bir KeyfiZar stiliyle yapılır.

**Üç marka katmanı (her video):** (1) `marka.py` köşe filigranı (dikey sol üst) + son 2 sn imza; (2) temaya gömülü tek
bir marka öğesi (ör. tahtada "KeyfiZar Tebeşir Dersi" başlığı, "KeyfiZar Haber" bandı) — `font="marka"` ile;
(3) kapanış cümlesinde "KeyfiZar'ı takip et". Yazım her yerde tam `KeyfiZar`. Açılışa logo konmaz.

### (f) Kalite kontrolü (her video, geçmeyen düzeltilir ya da atlanır)
**Önce betik** (kota tasarrufu; yalnız ffmpeg + standart kitaplık, ~1–2 dk/video):
```bash
python3 bist-tarama/.claude/skills/cinematic-film/scripts/kalite_kontrol.py icerik-uretim/videolar/<no>-<ad> [...] --json /tmp/kz/kk.json
```
Ölçer: 1080x1920 · 20–45 sn · −16…−12 LUFS ve true peak ≤ −1 dBTP · baş sessizlik ≤ 1 sn, son ≤ 3.5 sn ·
siyah (imza hariç) ve ≥ 3 sn donmuş görüntü yok · kenar 8 px bantlarında ekranda kalan kesik yazı/altyazı izi yok
(saniyede ~1 kare; çerçeve çizgileri ve kamera geçişi sayılmaz) · son 2 sn imza (kararma + ortada koyu kutu) ·
`meta.json` alanları/uzunlukları/19:00+03:00/son etiket `KeyfiZar`/marka yazımı · başlık, açıklama, yorum ve
etiketlerde sansürsüz küfür yok. Çıktı satır satır ✓/✗ + JSON; çıkış kodu 0 = hepsi ✓, 1 = ✗ var, 2 = girdi hatası.
- **Kadraj denetimi:** `python3 /tmp/omni/tools/sahne/kadraj_say.py video.mp4`. ZAYIF çıkan videoya bir kez çekim eklenir;
  yine ZAYIF ise yayımlanır ve özete gerekçesi yazılır (ölçü kabadır).
- **Betik ✓ verdiyse kareye bakılmaz.** ✗ verdiyse yalnız o video için **tek bir temas kartına** bak
  (tek tek kare açma), sorunu düzelt, betiği yeniden çalıştır:
  `ffmpeg -v error -i video.mp4 -vf "fps=1/3,scale=270:-1,tile=6x2" -frames:v 1 /tmp/kz/<ad>_kart.jpg`
  Betiğin `kenar_kesik_yazi` ayrıntısındaki `t` saniyesi kartta hangi karenin şüpheli olduğunu söyler.
- Betiğin ölçemedikleri (yeni stil/temada bir kez, temas kartında): Shorts arayüz bölgesi (sağ 12 %, alt 18 %),
  karanlık zeminde koyu yazı, tema içi "KeyfiZar" yazımı.
- Sesi Whisper ile metne karşı bir kez daha kontrol et (benzerlik ≥ 0.90); sessiz/kesik satır yok.
- Kareler ve ara dosyalar depoya girmez.

### (g) meta.json
Klasör: `icerik-uretim/videolar/<sıradaki 3 haneli no>-<kısa-ad>/` → `video.mp4` + `meta.json`. Mevcut short'lardaki
(ör. `videolar/012-*`, `videolar/005-*`) biçim aynen:
- `tur: "short"`, `baslik` (≤ 92 karakter, emoji serbest, `#shorts`'u yükleyici ekler), `aciklama` (kanca + söz +
  "Anlamı:" + varsa köken + soru 👇 + "KeyfiZar'ı takip et." + hashtag'ler + "Seslendirme yapay zekâ ile üretilmiştir."),
  `etiketler` (8–10, sonuncusu `KeyfiZar`), `kategori` (`egitim` ya da `eglence`), `gizlilik: "public"`,
  `yapay_icerik: true`, `stil` (stiller.md numarası, ör. `"117"`; analiz bununla karşılaştırır), `oynatma_listesi: "Deyimler ve Halk Sözleri"`, `yorum` (izleyiciye soru, emoji).
- **Anket short'u farkları:** `oynatma_listesi: "Dergi Anketleri"` (yükleyici listeyi yoksa kendisi açar; kalite
  betiği bu listede "Anlamı:" aramaz), `kategori: "eglence"`, `aciklama` = kanca + "Soru:" satırı + seçenekler
  (A/B/C…) + "Cevabını yorumlara yaz 👇" + "KeyfiZar'ı takip et." + hashtag'ler (#90lar #2000ler #nostalji #anket…)
  + "Seslendirme yapay zekâ ile üretilmiştir.", `etiketler` içinde `anket`, `yas-<Z|Y|X|57>` ve sonuncusu `KeyfiZar`,
  `yorum` = seçenekli soru ("Sen hangisisin? A/B/C 👇"). 90'lar/2000'ler nostaljisinde başlığa "90'lar 2000'ler
  Türkiyesi" ya da kısa biçimi konabilir.
- Yayın sırası: anketler haftaya yayılır (ör. Salı, Perşembe, Cumartesi); deyimler kalan günlere.
- `yayin_zamani`: ertesi günden başlayarak her gün `YYYY-MM-DDT19:00:00+03:00`. Kuyrukta (`videolar/*/meta.json`,
  `video.mp4`'ü depoda duran) zaten o güne zamanlanmış video varsa o gün atlanır, sonraki boş güne geçilir.
- Doğrula: `cd icerik-uretim && python araclar/yukle.py --kuru` — hata yoksa devam.

### (h) Stil kataloğu
`stiller.md`'de kullanılan her stilin satırına `✅ <video adı> (GG.AA.YYYY)` ekle (Opuscar tablolarında "Not",
KeyfiZar temalarında "Kullanıldığı video" sütunu). Numaralar ve diğer satırlar değişmez.

### (i) Gönder
```bash
cd icerik-uretim && git add videolar/<yeni klasörler> stiller.md
git commit -m "Haftalık parti GG.AA.YYYY: 4 deyim + 3 anket (…)" && git push origin main
```
Push reddedilirse `git pull --rebase` ve bir kez daha dene. Referans sesi ve `/tmp/kz*` dizinlerini sil.

### (j) Türkçe özet (görevin son mesajı)
```
| Gün | Yayın | Tür · yaş | Konu | Stil (no · ad) | Süre |
|---|---|---|---|---|---|
| Pzt 24.11 | 19:00 | Deyim | Dimyat'a pirince giderken… | 24 · Kara Tahta Tebeşir | 34 sn |
| Sal 25.11 | 19:00 | Anket · Y | Kaçını hatırlıyorsun: 90'lar okul kantini | 112 · Optik Form Testi (pembe) | 31 sn |
…
Atlananlar: (varsa, nedeniyle)

Gelecek hafta için anket önerileri (6 fikir, her yaş grubundan en az 1; 2'si "90'lar 2000'ler Türkiyesi", 2'si
güncel; her biri: biçim · yaş grubu · kanca cümlesi · neden ilgi çeker):
1. …
Topluluk sekmesi önerisi: bu haftanın en iyi anket sorusu YouTube topluluk anketi olarak (elle) paylaşılabilir.
Değiştirmek istediğin stil varsa söyle; o videoyu seçtiğin stille yeniden üretirim.
```
