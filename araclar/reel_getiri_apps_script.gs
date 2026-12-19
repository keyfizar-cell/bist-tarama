/**
 * Reel Getiri sayfası — Google Apps Script (Alpay Portföy Takip dosyasına bir kez yapıştırılır)
 * Sürüm 1.0 (2026-12-19) — Koç v2, Alpay isteği: "Veri sayfasındaki açık pozisyonlara göre ilk alımdan bu yana
 * reel getiri / kayıp hesaplansın, Google E-Tablolar'daki dosyama eklensin".
 *
 * KURULUM (tek sefer): Uzantılar → Apps Script → yeni dosya "ReelGetiri" → bu metni yapıştır → Kaydet →
 * üstteki işlev listesinden "reelGetiriKur" seç → Çalıştır → Google'ın izin ekranında İzin ver.
 * reelGetiriKur: "Reel Getiri" sayfasını kurar ve her akşam 20:30 güncelleme tetikleyicisi ekler.
 * Elle güncellemek istersen "reelGetiriGuncelle" işlevini çalıştır.
 *
 * Hesap (araclar/portfoy_hesapla.py v1.2 reel() ile AYNI kural):
 *  - "Veri" sayfasında Sonuç = "Açık" ve İşlem = "Alış" olan her lot, KENDİ alım tarihinden itibaren.
 *  - Dönem TÜFE'si: TCMB aylık TÜFE (GitHub data/tufe.json, araclar/tufe_cek.py her gün tazeler). Alım ayı ve
 *    bugünün ayı gün oranıyla sayılır; henüz açıklanmamış aylar son açıklanan aylık oranla tahmin edilir.
 *  - Enflasyona göre maliyet = maliyet × (1 + dönem TÜFE). Reel % = güncel ÷ enflasyona göre maliyet − 1.
 *    Reel kazanç/kayıp TL = güncel − enflasyona göre maliyet (paranın alım gücüyle ne kazandırdığı/kaybettirdiği).
 *  - Güncel değer: Veri sayfasının "Toplam Güncel" (N) sütunu (dosyanın kendi canlı fiyatları). Akşam bülteni
 *    BIST hisselerinde tarama kapanışını kullandığı için küçük farklar olabilir.
 * Kişisel veri bu dosyada kalır; GitHub'a hiçbir şey gönderilmez (yalnız kamuya açık TÜFE okunur).
 * Yatırım tavsiyesi değildir.
 */
var RG_SURUM = '1.0';
var RG_TUFE_URL = 'https://raw.githubusercontent.com/keyfizar-cell/bist-tarama/main/data/tufe.json';
var RG_SAYFA = 'Reel Getiri';
var RG_VERI = 'Veri';
var RG_ILK = 5;  // ilk veri satırı
// Veri sayfası sütunları (1 tabanlı): A Tarih, E İşlem, F Kod, G Tür, H Adet, J Top. TL Maliyet, N Toplam Güncel, R Sonuç
var V = { tarih: 1, islem: 5, kod: 6, tur: 7, adet: 8, maliyet: 10, guncel: 14, sonuc: 18 };
var RG_BASLIK = ['Kod', 'Tür', 'İlk Alım', 'Açık Lot', 'Gün', 'Maliyet TL', 'Güncel TL', 'Nominal Getiri',
                 'Dönem TÜFE', 'Enflasyona Göre Maliyet TL', 'Reel Getiri', 'Reel Kazanç / Kayıp TL', 'TÜFE\'yi Yendi mi?'];

function reelGetiriKur() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  if (!ss.getSheetByName(RG_SAYFA)) ss.insertSheet(RG_SAYFA);
  reelGetiriGuncelle();
  var var_ = ScriptApp.getProjectTriggers().some(function (t) { return t.getHandlerFunction() === 'reelGetiriGuncelle'; });
  if (!var_) ScriptApp.newTrigger('reelGetiriGuncelle').timeBased().everyDays(1).atHour(20).nearMinute(30).create();
}

function ayAnahtar(y, m) { return y + '-' + (m < 10 ? '0' : '') + m; }
function ayGun(y, m) { return new Date(y, m, 0).getDate(); }  // m: 1-12

/** Birikimli TÜFE (oran, ör. 0.31) — portfoy_hesapla.birikimli_tufe ile aynı kural. null: seri alımı kapsamıyor. */
function birikimliTufe(aylik, bas, bitis, sonAy) {
  if (bitis < bas) return { oran: 0, tahmini: 0 };
  var sonOran = aylik[sonAy], y = bas.getFullYear(), m = bas.getMonth() + 1, carpan = 1, tahmini = 0;
  var by = bitis.getFullYear(), bm = bitis.getMonth() + 1;
  while (y < by || (y === by && m <= bm)) {
    var k = ayAnahtar(y, m), a = aylik[k];
    if (a === undefined) {
      if (k < sonAy) return null;
      a = sonOran; tahmini++;
    }
    var g = ayGun(y, m);
    var ilk = (y === bas.getFullYear() && m === bas.getMonth() + 1) ? bas.getDate() - 1 : 0;
    var son = (y === by && m === bm) ? bitis.getDate() : g;
    carpan *= Math.pow(1 + a / 100, Math.max(0, son - ilk) / g);
    m++; if (m > 12) { m = 1; y++; }
  }
  return { oran: carpan - 1, tahmini: tahmini };
}

function sayiMi(x) { return typeof x === 'number' && !isNaN(x); }

function reelGetiriGuncelle() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sh = ss.getSheetByName(RG_SAYFA) || ss.insertSheet(RG_SAYFA);
  var yanit = UrlFetchApp.fetch(RG_TUFE_URL + '?cb=' + Date.now(), { muteHttpExceptions: true });
  if (yanit.getResponseCode() !== 200) {
    sh.getRange('A2').setValue('⚠ TÜFE verisi okunamadı (HTTP ' + yanit.getResponseCode() + '); önceki değerler duruyor · ' + new Date());
    return;
  }
  var tufe = JSON.parse(yanit.getContentText());
  var aylik = tufe.aylik || {}, sonAy = tufe.son_ay;
  if (!sonAy) { sh.getRange('A2').setValue('⚠ TÜFE serisi boş · ' + new Date()); return; }

  var vs = ss.getSheetByName(RG_VERI);
  var son = vs.getLastRow();
  var veri = son > 1 ? vs.getRange(2, 1, son - 1, V.sonuc).getValues() : [];
  var bugun = new Date(); bugun.setHours(0, 0, 0, 0);
  var kodlar = {}, dislanan = {}, enCokTahmin = 0;
  veri.forEach(function (r) {
    var tarih = r[V.tarih - 1], islem = String(r[V.islem - 1]).trim(), kod = String(r[V.kod - 1]).trim();
    var j = r[V.maliyet - 1], n = r[V.guncel - 1], sonuc = String(r[V.sonuc - 1]).trim();
    if (!kod || sonuc !== 'Açık' || islem !== 'Alış' || !(tarih instanceof Date) || !sayiMi(j) || j <= 0) return;
    if (!sayiMi(n)) { dislanan[kod] = 'güncel değer yok'; return; }
    var t = birikimliTufe(aylik, tarih, bugun, sonAy);
    if (t === null) { dislanan[kod] = 'TÜFE serisi alımı kapsamıyor'; return; }
    enCokTahmin = Math.max(enCokTahmin, t.tahmini);
    var k = kodlar[kod] || (kodlar[kod] = { kod: kod, tur: r[V.tur - 1], ilk: tarih, lot: 0, m: 0, g: 0, e: 0 });
    if (tarih < k.ilk) k.ilk = tarih;
    k.lot++; k.m += j; k.g += n; k.e += j * (1 + t.oran);
  });

  var liste = Object.keys(kodlar).map(function (k) { return kodlar[k]; });
  liste.sort(function (a, b) { return (a.g / a.e) - (b.g / b.e); });
  var satirlar = liste.map(function (k) {
    return [k.kod, k.tur, k.ilk, k.lot, Math.round((bugun - k.ilk) / 864e5), k.m, k.g, k.g / k.m - 1,
            k.e / k.m - 1, k.e, k.g / k.e - 1, k.g - k.e, k.g > k.e ? '✅ evet' : '❌ hayır'];
  });
  var M = 0, G = 0, E = 0;
  liste.forEach(function (k) { M += k.m; G += k.g; E += k.e; });
  var yenen = liste.filter(function (k) { return k.g > k.e; }).length;

  sh.clear();
  sh.getRange('A1').setValue('📉 Reel Getiri — ilk alımdan bu yana, enflasyona (TÜFE) göre').setFontWeight('bold').setFontSize(13);
  var dis = Object.keys(dislanan).filter(function (k) { return !kodlar[k]; });
  sh.getRange('A2').setValue('Güncelleme: ' + Utilities.formatDate(new Date(), 'Europe/Istanbul', 'dd.MM.yyyy HH:mm') +
    ' · TÜFE son açıklanan ay: ' + sonAy + (enCokTahmin ? ' (sonraki ' + enCokTahmin + ' ay son oranla tahmini)' : '') +
    ' · kaynak: TCMB/TÜİK · Sürüm ' + RG_SURUM + (dis.length ? ' · hesap dışı: ' + dis.join(', ') : ''));
  sh.getRange('A3').setValue('Her açık alış lotu kendi alım tarihinden. Reel kazanç/kayıp TL = güncel − maliyet × (1 + dönem TÜFE). Yatırım tavsiyesi değildir.')
    .setFontColor('#666666').setFontSize(9);
  sh.getRange(RG_ILK - 1, 1, 1, RG_BASLIK.length).setValues([RG_BASLIK]).setFontWeight('bold')
    .setBackground('#d9e2ec').setFontColor('#0f2b46').setWrap(true);
  if (satirlar.length) {
    sh.getRange(RG_ILK, 1, satirlar.length, RG_BASLIK.length).setValues(satirlar);
    var top = RG_ILK + satirlar.length;
    sh.getRange(top, 1, 1, RG_BASLIK.length).setValues([['TOPLAM', '', '', '', '', M, G, G / M - 1, E / M - 1, E, G / E - 1, G - E,
      yenen + ' / ' + liste.length + ' yendi']]).setFontWeight('bold').setBackground('#f0f4f8');
    var n = satirlar.length + 1;
    sh.getRange(RG_ILK, 3, n, 1).setNumberFormat('dd.mm.yyyy');
    [6, 7, 10, 12].forEach(function (c) { sh.getRange(RG_ILK, c, n, 1).setNumberFormat('#,##0'); });
    [8, 9, 11].forEach(function (c) { sh.getRange(RG_ILK, c, n, 1).setNumberFormat('0.0%'); });
    [8, 11, 12].forEach(function (c) {
      var rg = sh.getRange(RG_ILK, c, n, 1), d = rg.getValues();
      rg.setFontColors(d.map(function (x) { return [x[0] > 0 ? '#0a7c2f' : (x[0] < 0 ? '#c0392b' : '#333333')]; }));
    });
  }
  sh.setFrozenRows(RG_ILK - 1);
  sh.setFrozenColumns(1);
  sh.autoResizeColumns(1, RG_BASLIK.length);
}
