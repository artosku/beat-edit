---
name: beat-edit
description: Fan made edit / AMV / video beat sync dari footage yang sudah ada (trailer game, anime, rekaman). AI memilih adegan dari video sumber, menyusunnya jadi cerita yang bereskalasi sampai konflik dan puncak, lalu memotongnya pas di beat musik. Motion tambahan sedikit. Pakai saat user mengetik /beat-edit atau minta edit beat sync dari video mentah + lagu. (Beda dengan /beat-3d yang membuat adegan 3D dari kode.)
argument-hint: "<folder atau video + lagu> [video contoh] [durasi]   contoh: /beat-edit G:\\My Drive\\Claude-Edit\\Genshin-Beat-Sync 60"
---

# /beat-edit

Python: `C:/Users/andi.pramana/lemo-opuscar/.venv/Scripts/python.exe` (`$PY`). Script: `C:/Users/andi.pramana/.claude/skills/beat-edit/scripts` (`$S`). Kerja di `C:/Users/andi.pramana/Documents/project/coba-video-3d/beatedit/<slug>/`.
Script mengerjakan yang berulang. Kamu mengerjakan yang paling menentukan: **memilih adegan dan mengurutkannya jadi cerita**. Habiskan perhatian di situ.

## Standar mutu: Genshin 7.3 `v1` 60 dtk
User: "yang terbaik v1, dari story, runutan story, beat, scene semua perfect". Baca `examples/genshin73_60s_TERBAIK.edit.json` (kolom `note` = alur babak) sebelum menulis rencana baru. `genshin73_60s_v2_ditolak.edit.json` = contoh gagal ("gak nyambung, storynya kurang ngena").

## Aturan user
- Bahasa Indonesia, poin pendek, maksimal 5 poin per pesan. Path file selalu lengkap.
- **Tanpa banner / gambar diam**: kartu nama, key art, judul, logo, countdown, layar hitam tidak dipakai.
- Karakter yang diminta dibuang: catat rentang sumbernya, periksa semua shot (Genshin 7.3 `v1`: tanpa Danica, sumber 30,4-60,5 dan 278-280).
- Video contoh untuk **gaya saja**; beat selalu dari lagu user.
- Motion sedikit, tanpa teks tambahan.
- Hasil selalu **dua bentuk 1080p**: 9:16 (landscape diputar 90° searah jarum jam) dan 16:9.
- **Versi yang sudah dikirim jangan ditimpa**: revisi pakai nama versi dan file `edit*.json` baru.
- Kamu tidak bisa mendengar: irama dinilai user. Katakan saat menyerahkan.

## 1. Pilih potongan lagu (cerita dulu, baru durasi)
- Jangan otomatis mulai dari detik 0. Cari potongan yang punya urutan: **tenang → perkusi naik → hening → dengung/tegang → tarik napas → DROP terbesar → puncak**.
- Drop utama jatuh di sekitar **65-70%** durasi (v1: detik 40,6 dari 59,7), puncak sesudahnya 17-20 dtk penuh, bukan ekor yang mereda panjang.
- Potongan dimulai dan batas babak ditaruh tepat di hit lagu (lihat `onsets.png`).
- **Beri tahu user sejak rencana** bagian lagu yang dipakai (mis. "detik 31-91 dari lagumu") dan alasannya. Kalau user minta mulai dari 0, jelaskan efeknya pada alur sebelum merender.
- Kenapa v2 gagal (analisis saya, bukan kata user): mulai dari 0 membuat drop datang di detik 7 sebelum ceritanya terbentuk, drop terbesar lagu tidak masuk, adegan versi pendek didaur ulang, dan ekornya hanya dengung.

## 2. Kenali footage sampai paham ceritanya
- LIHAT semua sheet `an/video_*.jpg`, lalu `strip.py` untuk tiap kandidat. Kenali tokoh, tempat, ancaman, momen emosional (cari di web bila perlu).
- Sebelum `edit.json`, tulis `story.md`: satu kalimat premis, lalu daftar kandidat per peran: **dunia yang dipertaruhkan, tokoh utama, momen batin, tanda bahaya, antagonis (muncul bertahap), tarik napas, drop, pertarungan, momen emosional, serangan pamungkas, penutup**. Peran kosong = cari lagi di footage.

## 3. Susun eskalasi (resep v1, @100 bpm)
| Babak | Musik | Isi | Panjang shot |
|---|---|---|---|
| 1 dunia | tenang | pemandangan luas → kota → warga → tokoh memandang dunianya | 4 beat |
| 1b bangkit | perkusi masuk | tokoh berdoa, kekuatan menyala, dunia kristal | 2 lalu 1 |
| 2 batin | hening | kenangan lembut, tokoh menengadah | 4 |
| 3 ancaman | dengung naik | tanda di langit → dunia retak → antagonis turun (kaki → tubuh → wajah → wujud penuh) → musuh lain → tangan meraih | 4 → 2 → 1 |
| tarik napas | hampir sunyi | tempat sepi → tatapan → senjata → mata | 1-2 |
| 4 puncak | DROP | serangan tokoh, pertarungan, ledakan, momen emosional (reuni), antagonis melawan, serangan pamungkas bertahap (mengisi → impact → tembakan) | 2 → 1 |
| 5 penutup | ekor | tokoh menoleh, memudar (`fadelong`, `"audioFade": 1.6`) | 4 |

Aturan pilih dan urut:
- Setiap shot menjawab shot sebelumnya (tanda → sumbernya → reaksi tokoh). Adegan acak yang hanya keren dibuang.
- Antagonis diungkap bertahap; wujud penuh disimpan menjelang akhir babak 3.
- Adegan terkuat untuk drop dan serangan pamungkas; jangan dipakai di babak awal. Tidak ada footage yang dipakai dua kali.
- Warna ikut emosi: dingin tenang, emas/merah ancaman, biru-putih menyala puncak.
- Aksi bawaan adegan (flash, tebasan, ledakan) diletakkan di beat.
- fx: `flash punch shake pulse drift push xfade dip fadeout fadelong`. Babak pelan `xfade drift`; ancaman `push`; puncak `punch shake`, `flash` hanya di drop dan titik besar. `speed` < 1 bila shot sumber lebih pendek dari slot.

## Footage banyak klip (rekaman HP: acara keluarga, liburan)
- `$PY $S/song.py <lagu> --out an` lalu `$PY $S/clips.py <folder> --out an` (satu baris per klip, urut jam rekam). Folder asli tidak disalin atau diubah.
- Video yang dikirim "hanya untuk musik": `ffmpeg -i x.mp4 -vn -c:a copy src/music.m4a`, gambarnya jangan ditonton.
- Cerita mengikuti urutan waktu: tiba → ngumpul → camilan/kegiatan → tarik napas (hidangan utama datang) → DROP (momen bersama semua orang) → pulang. Contoh: `examples/makan_keluarga_v1.edit.json`.
- Tiap shot diberi `"src"` sendiri. Klip potret otomatis diletakkan di tengah dengan latar blur. fx tambahan: `bump` (zoom halus, pengganti punch untuk orang asli), `lift` (angkat klip malam yang gelap). Flash hanya di drop dan hentakan terakhir.
- Buang klip: tangan menutupi lensa, terlalu gelap, goyang.
- Potret 9:16: pakai `potret.py` (langkah 8).

## 4. Alur kerja
1. `$PY $S/prep.py --dir <work> --video <mentah> --music <lagu> [--ref <contoh>] --len <durasi>`
2. Lagu: baca energi per bar, LIHAT `an/onsets.png`; `$PY $S/onsets.py <lagu> <dari> <sampai> <bpm> <offset> an/x.png` untuk rentang lain. Usulan jendela dari `song.py` hanya petunjuk.
3. Footage + `story.md` (bagian 2). `$PY $S/strip.py src/video.mp4 an/s1.jpg 4 15-19 68.5-70.5`
4. Tulis `edit.json`; tandai shot drop utama dengan kata `DROP` di `note`.
5. `$PY $S/arc.py edit.json`: jumlah potongan harus naik bersama kerasnya musik dan turun di hening; drop di 50-75%.
6. `$PY $S/check.py edit.json`: perbaiki "static", footage terulang, potongan tak sengaja (flash bawaan adegan boleh).
7. `$PY $S/sync.py edit.json`: lihat potongan yang meleset. Di bagian keras, beat kosong membuat hit jatuh setengah beat sesudahnya: geser (`--snap`, pada salinan json). Angka ini bantuan, bukan nilai mutu: `v1` hanya 43/49 dan dinilai perfect. Sesudah snap, `check.py` lagi.
8. Render sekali saja dalam 16:9 (`run_in_background`, 60 dtk ±9 menit): `$PY $S/edit.py edit.json --landscape --out out/x_landscape.mp4`. Versi 9:16 **jangan dirender ulang**: `$PY $S/potret.py out/x_landscape.mp4 out/x_potret.mp4` (diputar pakai GPU Intel, ±30 dtk). MX350 tidak punya encoder NVENC; lambatnya render ada di olah frame Python + decode 4K di CPU. Lalu `check.py edit.json --sheet an/vN.jpg`, LIHAT dan baca sebagai cerita: kalau urutannya tidak bisa diceritakan dalam 3 kalimat, susun ulang sebelum menyerahkan.
9. Serahkan: `C:/Users/andi.pramana/Videos/video-3d/<Nama>_beatedit_vN_{potret,landscape}.mp4` dan folder Drive `result\`. SendUserFile maksimal 30 MB: buat salinan `_kecil` 720p dan **katakan bahwa itu salinan kecil, file 1080p ada di path penuh**.

## Susunan folder Drive
`G:\My Drive\Claude-Edit\<nama>\` berisi `raw\`, `reference\`, `music\`, `result\`. File lepas dipindahkan ke subfolder itu.

## Edit lirik satu karakter dengan speed ramp
- `$PY $S/lyrics.py <lagu> --from a --to b --out an/words.json` (waktu kata dari file user; lirik tidak diketik dari ingatan dan tidak disalin ke chat).
- Cek tempo bagian itu (detektor bisa mengunci triplet; Snowman: snare 104,9, grid aksen 139,85).
- `$PY $S/ramp.py ramp.json [--stills ..]` : tiap shot `keys` [[u, detik_sumber],...] untuk slow-mo, cepat, mundur, freeze; lirik maksimal 2 kata, 1 kata disorot bergantian. Lalu `potret.py`. Contoh: `examples/tsaritsa_snowman_v1.ramp.json`.
- "Cuma karakter X": periksa tiap rentang sumber, tidak ada tokoh lain.
- Font dan gaya caption mengikuti watak karakter: riset dulu, tulis `character.md` (Tsaritsa: Garamond italic, putih es, bintang empat sudut, kata mengkristal).
### Koreksi user setelah v1 lirik (wajib)
- v1 ditolak: urutan cerita lemah, adegan jauh dari arti lirik, reverse bikin jelek, tidak terasa sync, caption kebesaran, slow-mo patah-patah, tidak ada arahan sutradara.
- Tulis `director.md` dulu: tiap frasa lirik → arti → adegan yang menjawabnya. Jangan reverse. Satu gaya kecepatan (masuk cepat, melambat halus, minimal 0,5x), satu gerak kamera per shot.
- Sync ke ketukan lirik: `$PY $S/align.py <lagu> an/words.json --out an/words.v2.json`, cek kata meragukan dengan energi vokal; potong 34 ms sebelum kata pertama frasa; tiap kata = dorongan zoom (`steps`), kata inti lebih besar.
- Slow-mo wajib `"smooth": true` (interpolasi 120 fps, cache `mi/`). Bangun dulu: `ramp.py plan.json --prepare 0-9 --workers 3` (±8 menit per 10 shot).
- Caption kecil (±86 px di 1080p).
### Aturan edit lirik terbaru (menggantikan zoom per kata dari v2)
- Baca `references/directing.md`. User tidak paham teknik edit: riset dan putuskan sendiri.
- v2 ditolak: zoom tiap kata terasa lag. Dilarang. Sync dari momen aksi di dalam adegan pada kata inti; satu gerak kamera halus per shot (`"calm": true`); sorotan kata hanya terang.
- Sebelum memilih adegan, petakan SEMUA adegan karakter di sumber, terutama ultimate dan serangan pamungkas, dan taruh di puncak. Contoh: `examples/tsaritsa_snowman_v3_mk.py`.
- Koreksi v3: tiap frasa lirik harus adegan sendiri dengan transisi yang terlihat (`"trans"`: dissolve veil frost swipe zoom; puncak potong langsung). Ujung lagu: pastikan kata terakhir utuh (cek ulang transkrip jendela pendek), jangan fade di atas kata itu; `"tail": {"cut": s, "seconds": 1.5}` memberi gema tanpa memasukkan lirik berikutnya.
- Permintaan user: untuk edit lirik, buat dulu **lembar ketukan + storyboard** (kata pemicu → waktu → hit musik → adegan) dan tunggu ACC sebelum render. Pergantian adegan jatuh di kata pemicu. Contoh: `examples/tsaritsa_beatsheet.py`. Adegan Tsaritsa harus megah ("Her Majesty").
- Koreksi v5: pergantian adegan telat dari kata (user: ganti harus sudah terjadi di huruf pertama 'know'); tanpa transisi apa pun (swipe dilarang), potong langsung 0,14 dtk SEBELUM kata.
- Koreksi v6: tiap pergantian harus ke adegan BERBEDA drastis (bukan potongan lanjutan shot yang sama); buat contact sheet satu frame per adegan dan cek tetangga. Karakter Tsaritsa juga punya anak seperti hilichurl bertopeng (trailer 188.6-193.2): boleh dipakai. Trailer punya ±36 adegan Tsaritsa unik.
