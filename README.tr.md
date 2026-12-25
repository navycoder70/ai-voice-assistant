# Yankı · Voice assistant

[Demoyu aç](https://navycoder70.github.io/yanki/?lang=tr) · [English](README.md)

Metinle veya desteklenen tarayıcıda mikrofonla dene. “Satışlar”, “Temmuz tahmini” ve “not: toplantı” örneklerini kullan. Demo verileri sentetik, ses tanıma tarayıcı sağlayıcısına veri gönderebilir. Yerel servis ve ücretli sağlayıcılar isteğe bağlıdır.

## Yerel önizleme

Proje dizininde Python 3 ile `python -m http.server 8080 --directory web` çalıştır. http://localhost:8080 adresini aç. Bu önizleme yalnızca tarayıcı sürümünü sunar.

## Mimari

Browser recognition → character-trigram nearest centroid → read-only tools / optional WebSocket → speech synthesis

![Mobil](docs/mobile.png)

[Kurulum, testler ve sınırlamalar](README.md)
