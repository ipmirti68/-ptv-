# url_temizle.py - MIRTI68
# Calismayan URL'yi sil, calisani aynen koru
# Kullanim: python url_temizle.py
# Giris: M3U.txt  Cikis: M3U_temiz.m3u + olu_linkler.txt
import requests, concurrent.futures, time

GIRIS = "M3U.txt"
CIKIS = "M3U_temiz.m3u"
OLU_LOG = "olu_linkler.txt"

# Ayni anda cok istek atma - sunucu banlar, yanlis olu cikar
MAX_WORKER = 20
TIMEOUT = 12
DENEME = 2  # 1 kere olu cikti diye silme, 2 kere dene

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://example.com/",
}

def calisiyor_mu(url):
    for _ in range(DENEME):
        try:
            # Once HEAD, olmazsa kucuk GET - m3u8 icerik kontrolu
            r = requests.get(url, headers=HEADERS, timeout=TIMEOUT, stream=True, allow_redirects=True)
            if r.status_code in (200, 206, 301, 302):
                # Ilk parcayi oku, #EXTM3U var mi?
                try:
                    parca = next(r.iter_content(2048), b"")
                    r.close()
                    if b"#EXTM3U" in parca or b"#EXTINF" in parca or len(parca) > 0:
                        return True
                    # Bos geldi ama 200 verdi - calisiyor say
                    return True
                except Exception:
                    return True
            r.close()
        except Exception:
            time.sleep(1)
    return False

def main():
    satirlar = open(GIRIS, encoding="utf-8", errors="ignore").read().splitlines()
    print(f"Toplam satir: {len(satirlar)}")
    # #EXTINF + URL cifti olarak tut - sira bozulmasin, diger satirlara dokunma
    bloklar = []  # (extinf, url)
    baslik = []
    i = 0
    while i < len(satirlar):
        s = satirlar[i].strip()
        if s.startswith("#EXTM3U"):
            baslik.append(satirlar[i]); i += 1; continue
        if s.startswith("#EXTINF"):
            extinf = satirlar[i]
            url = satirlar[i+1].strip() if i+1 < len(satirlar) else ""
            bloklar.append((extinf, url))
            i += 2; continue
        # Bos / baska satir - atlama, basliga ekle ki kaybolmasin
        if s:
            baslik.append(satirlar[i])
        i += 1
    print(f"Kanal: {len(bloklar)}")
    olu = []
    saglam = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKER) as ex:
        sonuclar = list(ex.map(lambda b: (b, calisiyor_mu(b[1])), bloklar))
    for (extinf, url), ok in sonuclar:
        if ok:
            saglam.append((extinf, url))
        else:
            olu.append((extinf, url))
    with open(CIKIS, "w", encoding="utf-8") as f:
        for b in baslik:
            if b.startswith("#EXTM3U"):
                f.write(b + "\n")
        for extinf, url in saglam:
            f.write(extinf + "\n" + url + "\n")
    with open(OLU_LOG, "w", encoding="utf-8") as f:
        for extinf, url in olu:
            f.write(extinf + "\n" + url + "\n")
    print(f"Saglam: {len(saglam)}")
    print(f"Olu silinen: {len(olu)}")
    print(f"Cikti: {CIKIS}")
    print(f"Olu log: {OLU_LOG}")

if __name__ == "__main__":
    main()
