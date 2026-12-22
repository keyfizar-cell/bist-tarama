# CLAUDE.md — keyfizar-cell/bist-tarama

Alpay'ın BIST portföy otomasyonunun veri hattı. **Tüm yazışma Türkçe.**
Amaç: kullanım limitini korumak, **kaliteden asla ödün vermemek**. Tasarruf, işi daha az yaparak
değil; daha az okuyarak, daha az tekrar ederek ve daha kısa yazarak sağlanır.

## 1. Başlangıç (her oturum)
- Değişiklikten önce `SISTEM_DURUMU.md` Bölüm 1–7'yi oku: `sed -n '1,/^## 8/p' SISTEM_DURUMU.md`.
  Bölüm 8 (günlük) yalnız ilgili kayıt aranırken `grep` ile okunur. Eski kayıtlar
  `arsiv/DEGISIKLIK_GUNLUGU.md`'dedir; yalnız geçmiş araştırılırken açılır.
- İş KeyfiZar videosuysa önce `keyfizar-icerik` skill'i yüklenir. Diğer işlerde video kuralları okunmaz.
- Bir iş = bir oturum. Konu değişince yeni oturum açılması önerilir; bağlam şişerse `/compact`.

## 2. Değişmez kurallar (tasarruf bunları asla kısmaz)
- Her değişiklikte `SISTEM_DURUMU.md` aynı commit'te güncellenir: sürüm tablosu ve günlüğün en üstüne bir satır.
  Günlükte son 15 kayıt durur; fazlası `arsiv/DEGISIKLIK_GUNLUGU.md`'nin tablosunun başına taşınır.
- Dışarıdan gelen dosya eski sürüme dayanıyorsa birebir kopyalanmaz; güncel dosyaya birleştirilir.
  Kullanılmayacaklar geri getirilmez (ör. youtube-transcript-api / proxy yolu). Yeni karar → SISTEM_DURUMU 6.1, ret → 6.2;
  KeyfiZar içerik kararları → icerik-uretim `KARARLAR.md`.
- Betikler ana taramayı bozmaz, her durumda JSON yazar, `exit(0)` ile biter. `data/`'yı bot üretir, elle değiştirilmez.
- Görev davranışı `gorevler/*.md`'de değişir; sonra `python araclar/gorev_kontrol.py` geçmeli. Başlatıcıya veya
  EK bloğuna dokunmadan hemen önce görev yeniden okunur.
- Python değişikliğinden sonra `python -m unittest discover -s testler` geçmeli. Test atlanmaz, silinmez, gevşetilmez.
- **Repo herkese açık:** portföy verisi, e-posta, Drive kimliği ve kişisel bilgi repoya, `data/`'ya, testlere ve
  Actions'a yazılmaz; yer tutucu kullanılır (SISTEM_DURUMU Bölüm 6.1). Gizli anahtar sohbete yazılmaz.
- Git: dal `ccr-…` üzerinde çalışılır → PR → squash-merge. `icerik-uretim` doğrudan `main`'e gider.
- Bilgi doğrulanmadan yazılmaz: tarih, rakam, alıntı ve kaynak kontrol edilir. Tahmin "doğrulanmadı" diye işaretlenir.

## 3. Tasarruf kuralları
**Okuma**
- Önce `Grep`/`Glob`, sonra yalnız gereken satırlar (`Read` offset/limit, `sed -n`). Bilinen dosyanın tamamı okunmaz.
- `data/*.json` büyük: `python -c`/`jq` ile yalnız gereken alan çekilir.
- Aynı dosya oturumda ikinci kez okunmaz; düzenlemeden sonra doğrulamak için yeniden okunmaz.
- Alt ajan (Agent) yalnız Alpay isterse açılır; her biri bağlamı sıfırdan kurar.

**Komut çıktısı**
- Uzun çıktı kırpılır: `| tail -20`, `| head -c 3000`, `cut -c1-200`. Testlerde özet yeter:
  `python -m unittest discover -s testler 2>&1 | tail -3`. Hata çıkarsa yalnız o test ayrıntılı çalıştırılır.
- Bağımsız komutlar tek çağrıda birleştirilir.

**Bekleme**
- Uzun işler (TTS, render, indirme, CI) `run_in_background` ile çalışır ve tek bitiş bildirimiyle beklenir.
  Satır satır Monitor kurulmaz, ara olaylar için mesaj yazılmaz, `sleep` ile yoklama yapılmaz.

**Tekrarı koda taşı**
- Her seferinde elle yapılan adım betiğe dönüşür. Örnekler: `araclar/saglik.py`, `bulten_hazirla.py` hazır hesapları,
  `icerik-uretim/araclar/bitir.py`, `kalite_kontrol.py`.
- Zamanlanmış görev, Actions'ın hesapladığını yeniden hesaplamaz; hazır JSON'u okur.

**Model seçimi (zamanlanmış görevler)**
- Akıl yürütme ve yazım kalitesi isteyen işler Opus'ta kalır: sabah ve akşam bültenleri, koç notları.
- Kural tabanlı ve araştırma rutinleri Sonnet'tedir: veri kaynağı araştırması, emeklilik takibi.
- Yeni görevde bu ayrım uygulanır; çıktı kalitesi düşerse görev Opus'a geri alınır.

**Yanıt**
- Kısa yazılır: ne yapıldı, nasıl doğrulandı, atlanan şey veya risk tek satırda, kullanılan skill tek satırda.
- Ara anlatı, tekrar özet ve yapılmayacak seçeneklerin dökümü yazılmaz.
- Karar gerekiyorsa en çok 3 seçenek ve bir öneri sunulur.

## 4. Skill kullanımı (Alpay kararı 14.11.2026)
Türkçe kelimelerden ihtiyaç anlaşılıyorsa uygun skill **sormadan** kullanılır. Skill yalnız açık çağrıyla
çalışıyorsa (ör. `anthropic-skills:morning`) bu kural onu aşmaz.

| Tetik kelimeler | Skill |
|---|---|
| Excel, xlsx, csv | `anthropic-skills:xlsx` |
| Word, docx | `anthropic-skills:docx` |
| sunum, slayt, pptx | `anthropic-skills:pptx` |
| PDF | `anthropic-skills:pdf` |
| Google E-Tablolar/Dokümanlar'da düzenle, Portföy Takip'e ekle | `anthropic-skills:google-workspace` |
| grafik, çizelge, pano | `dataviz` (sayfa ise `artifact-design` de) |
| derinlemesine araştır, karşılaştırmalı rapor | `anthropic-skills:deep-research` |
| güvenlik kontrolü | `security-review` |
| sadeleştir | `simplify` |
| mutabakat, bilanço, sapma analizi | `finance:*` |
| her X dakikada bir (oturum içi) | `loop` |
| KeyfiZar video, short, film, içerik | önce `keyfizar-icerik`, sonra `cinematic-film` / Opuscar / HyperFrames |
| fikri geliştir | `idea-refine` |
| spec yaz | `spec-driven-development` |
| planla | `planning-and-task-breakdown` |
| test yazarak geliştir | `test-driven-development` |
| neden bozuldu | `debugging-and-error-recovery` |
| Actions/CI | `ci-cd-and-automation` |
| yavaş | `performance-optimization` |
| loglama | `observability-and-instrumentation` |
| eskiyi kaldır | `deprecation-and-migration` |
| belgele | `documentation-and-adrs` |
| beni sorgula | `interview-me` |

Repo kuralları (SISTEM_DURUMU, exit(0), Türkçe, kişisel veri yasağı) bu skill'lerin genel önerilerinden önce gelir.

- **Ponytail (20.11.2026):** `.claude/skills/ponytail*` (MIT, `LICENSE-ponytail`). Bu repoda ve `icerik-uretim`de her
  kodlama işinde varsayılan açıktır (full):
  - önce mevcut kod, stdlib ya da kurulu paket kullanılır;
  - en küçük çalışan değişiklik yapılır;
  - doğrulama, hata yakalama, güvenlik ve kişisel veri koruması kısılmaz;
  - riskli mantığa bir küçük test yazılır.

  Kısayol `# shortcut: <sınır>, <ne zaman yükseltilir>` ile işaretlenir. Tetikler:
  - "kodu incele" → `ponytail-review`
  - "depoyu denetle" → `ponytail-audit`
  - "kısayolları listele" → `ponytail-debt`

  Raporlar Türkçe yazılır.
- **Yeni skill eklenince (24.11.2026):** Sormadan şunlar yapılır:
  - Türkçe tetik bu tabloya ya da skill açıklamasına eklenir;
  - lisans veya KAYNAK notu konur;
  - SISTEM_DURUMU güncellenir;
  - içerikle ilgiliyse `icerik-uretim/sablonlar/` ve `stiller.md` güncellenir.

## 5. Ücretli araçlar (Alpay kararı 14.11.2026)
Ücretli ya da kullanıma göre faturalanan (ücretsiz kredisi olsa bile) hiçbir servis, bağlayıcı, API, model veya
paket **Alpay'ın açık "onaylıyorum"u olmadan kurulmaz**. Önce tek mesajda şunlar söylenir:
- ne olduğu,
- ücreti,
- ücretsiz alternatifi.

Ücretsiz yol varsa o tercih edilir.
