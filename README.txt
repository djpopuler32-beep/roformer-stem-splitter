RoFormer Stem Splitter (Windows) - by Muse for Wen
====================================================
Aplikasi Windows sederhana untuk memisahkan lagu (drag & drop):
- Vokal + Instrumen (BS-RoFormer, paling bersih untuk vokal)
- 6 Stem (Demucs htdemucs_6s: vokal, drum, bass, other, gitar, piano)
- Drum pecah (kick, snare, hi-hat, dll - model MDX23C DrumSep)

CARA PASANG (sekali saja):
1. Install Python 3.11 atau 3.12 dari python.org (centang "Add python.exe to PATH").
2. Klik kanan install.bat > Run as administrator. Tunggu sampai selesai.
   (Mengunduh PyTorch + audio-separator, sekitar 2-3 GB. Jangan tutup jendela.)
3. Jalankan RoFormer-Stem-Splitter.bat atau shortcut di Desktop.

CARA PAKAI:
1. Buka aplikasi, klik "Pilih Lagu" atau drag & drop file MP3/WAV/FLAC ke jendela.
2. Pilih mode, pilih folder output, klik "Pisahkan".
3. Model AI diunduh otomatis saat pertama dipakai (sekitar 600 MB - 1 GB per model).
4. Hasil WAV tersimpan di folder output.

CATATAN:
- Ini BUKAN file .exe jadi, melainkan paket installer. EXE standalone butuh
  build di Windows asli (PyInstaller) dan ukurannya 2-3 GB.
- Stem adalah rekonstruksi AI dari stereo mix, bukan multitrack asli.
- Jangan pakai stem lagu berhak cipta untuk diunggah ulang / video komersial.
- Butuh internet saat pertama kali (unduh model) dan ruang disk kosong.
