"""RoFormer Stem Splitter - Windows drag & drop app (Tkinter + audio-separator).
Modes:
  vocals : BS-RoFormer (model_bs_roformer_ep_368_sdr_12.9628.ckpt) -> vocals + instrumental
  six    : Demucs htdemucs_6s -> vocals, drums, bass, other, guitar, piano
  drums  : MDX23C DrumSep -> kick, snare, toms, hi-hat, cymbals
Run: python app.py  (install deps first via install.bat)
"""
import os
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# Di .exe PyInstaller mode --windowed, sys.stdout / sys.stderr adalah None
# (tidak ada console). Library seperti tqdm / audio-separator mencoba
# menulis ke sana saat memuat model, sehingga gagal dengan
# "'NoneType' object has no attribute 'write'".
class _NullWriter:
    def write(self, *a, **k):
        return 0
    def flush(self, *a, **k):
        pass
    def isatty(self):
        return False

if sys.stdout is None:
    sys.stdout = _NullWriter()
if sys.stderr is None:
    sys.stderr = _NullWriter()

# ffmpeg: audio-separator / audioread / pydub butuh ffmpeg untuk MP3.
# Di laptop pengguna ffmpeg belum tentu terpasang, jadi pakai ffmpeg
# bawaan paket imageio-ffmpeg bila ada, dan tambahkan ke PATH.
try:
    import imageio_ffmpeg
    _ff = imageio_ffmpeg.get_ffmpeg_exe()
    os.environ["PATH"] = os.path.dirname(_ff) + os.pathsep + os.environ.get("PATH", "")
    os.environ.setdefault("FFMPEG_BINARY", _ff)
except Exception:
    pass

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    BaseTk = TkinterDnD.Tk
    HAS_DND = True
except Exception:
    BaseTk = tk.Tk
    HAS_DND = False

MODES = {
    "Vokal + Instrumen (BS-RoFormer, paling bersih)": {
        "model": "model_bs_roformer_ep_368_sdr_12.9628.ckpt",
        "desc": "Vokal dipisah paling bersih, sisanya jadi 1 file instrumental.",
    },
    "6 Stem (Demucs: vokal, drum, bass, other, gitar, piano)": {
        "model": "htdemucs_6s",
        "desc": "6 stem standar, cocok untuk remix / belajar aransemen.",
    },
    "Drum pecah (MDX23C DrumSep: kick, snare, hi-hat, dll)": {
        "model": "MDX23C_DrumSep",
        "desc": "Pecah drum jadi kick, snare, toms, hi-hat, cymbals.",
    },
}

AUDIO_EXTS = (".mp3", ".wav", ".flac", ".m4a", ".ogg", ".aac")


class App(BaseTk):
    def __init__(self):
        super().__init__()
        self.title("RoFormer Stem Splitter")
        self.geometry("620x560")
        self.input_file = tk.StringVar()
        self.output_dir = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "Music", "Stems"))
        self.mode_var = tk.StringVar(value=list(MODES)[0])
        self.status_var = tk.StringVar(value="Siap. Pilih lagu atau drag & drop file audio ke sini.")
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_text = tk.StringVar(value="")
        self.log_q = queue.Queue()
        self.progress_q = queue.Queue()
        self._build()
        self.after(200, self._drain_log)
        self.after(200, self._drain_progress)

    def _build(self):
        pad = {"padx": 10, "pady": 6}
        tk.Label(self, text="RoFormer Stem Splitter", font=("Segoe UI", 16, "bold")).pack(**pad)
        tk.Label(self, text="Pisahkan lagu jadi stem (vokal / drum / bass / dll) — drag & drop saja.",
                 wraplength=580, justify="center").pack(**pad)
        drop = tk.Label(self, text="Drag & drop file MP3 / WAV / FLAC ke sini\natau klik tombol Pilih Lagu",
                        relief="groove", borderwidth=2, height=4, wraplength=560)
        drop.pack(fill="x", **pad)
        if HAS_DND:
            drop.drop_target_register(DND_FILES)
            drop.dnd_bind("<<Drop>>", self._on_drop)
        else:
            drop.config(text="Klik tombol Pilih Lagu di bawah\n(tkinterdnd2 belum terpasang, drag & drop tidak aktif)")
        tk.Button(self, text="Pilih Lagu…", command=self._pick_file).pack(**pad)
        tk.Label(self, textvariable=self.input_file, wraplength=580, fg="#555").pack(**pad)
        tk.Label(self, text="Mode pemisahan:").pack(anchor="w", padx=10)
        ttk.Combobox(self, textvariable=self.mode_var, values=list(MODES), width=70,
                     state="readonly").pack(**pad)
        tk.Label(self, text="Folder hasil:").pack(anchor="w", padx=10)
        row = tk.Frame(self)
        row.pack(fill="x", **pad)
        tk.Entry(row, textvariable=self.output_dir, width=55).pack(side="left", padx=(0, 6))
        tk.Button(row, text="Pilih…", command=self._pick_out).pack(side="left")
        tk.Button(self, text="PISAHKAN", font=("Segoe UI", 12, "bold"),
                  bg="#1f7a3a", fg="white", height=2, command=self._start).pack(fill="x", **pad)
        # Progress bar + persen
        self.progress = ttk.Progressbar(self, variable=self.progress_var, maximum=100, length=580)
        self.progress.pack(fill="x", **pad)
        tk.Label(self, textvariable=self.progress_text, font=("Segoe UI", 10, "bold")).pack(**pad)
        tk.Label(self, textvariable=self.status_var, wraplength=580, justify="left").pack(**pad)
        self.log = tk.Text(self, height=8, state="disabled")
        self.log.pack(fill="both", expand=True, **pad)

    def _set_progress(self, pct, text=""):
        self.progress_q.put((pct, text))

    def _drain_progress(self):
        while not self.progress_q.empty():
            pct, text = self.progress_q.get()
            self.progress_var.set(pct)
            self.progress_text.set(f"{int(pct)}%  {text}" if text else f"{int(pct)}%")
        self.after(200, self._drain_progress)

    def _log(self, msg):
        self.log_q.put(msg)

    def _drain_log(self):
        while not self.log_q.empty():
            msg = self.log_q.get()
            self.log.config(state="normal")
            self.log.insert("end", msg + "\n")
            self.log.see("end")
            self.log.config(state="disabled")
        self.after(200, self._drain_log)

    def _on_drop(self, event):
        path = event.data.strip("{}").split("} {")[0]
        if os.path.isfile(path) and path.lower().endswith(AUDIO_EXTS):
            self.input_file.set(path)
            self.status_var.set(f"File dipilih: {os.path.basename(path)}")
        else:
            messagebox.showwarning("Bukan file audio", "Pilih file MP3 / WAV / FLAC / M4A.")

    def _pick_file(self):
        p = filedialog.askopenfilename(filetypes=[("Audio", "*.mp3 *.wav *.flac *.m4a *.ogg *.aac")])
        if p:
            self.input_file.set(p)

    def _pick_out(self):
        d = filedialog.askdirectory(initialdir=self.output_dir.get())
        if d:
            self.output_dir.set(d)

    def _start(self):
        if not self.input_file.get():
            messagebox.showwarning("Belum ada lagu", "Pilih lagu dulu.")
            return
        self._set_progress(0, "Memulai…")
        threading.Thread(target=self._run, daemon=True).start()

    def _rename_outputs(self, out, src, before):
        import re
        song = os.path.splitext(os.path.basename(src))[0]
        song_clean = re.sub(r"[^A-Za-z0-9._-]+", "_", song).strip("_") or "lagu"
        renamed = []
        for name in sorted(os.listdir(out)):
            if not name.lower().endswith(".wav"):
                continue
            path = os.path.join(out, name)
            if path in before:
                continue
            stem = os.path.splitext(name)[0]
            stem = stem.replace(song, "").replace(song_clean, "")
            stem = re.sub(r"[()\[\]{}]", " ", stem)
            stem = re.sub(r"^[\s_\-.]+|[\s_\-.]+$", "", stem)
            stem = re.sub(r"[^A-Za-z0-9]+", "_", stem).strip("_").lower() or "stem"
            new_name = f"{stem}_{song_clean}.wav"
            new_path = os.path.join(out, new_name)
            if new_path != path:
                if os.path.exists(new_path):
                    os.remove(new_path)
                os.rename(path, new_path)
                renamed.append(new_name)
                self._log(f"Rename: {name} -> {new_name}")
            else:
                renamed.append(new_name)
        return renamed

    def _run(self):
        src = self.input_file.get()
        mode = MODES[self.mode_var.get()]
        out = self.output_dir.get()
        os.makedirs(out, exist_ok=True)
        before = {os.path.join(out, f) for f in os.listdir(out)}
        self._set_progress(2, "Menyiapkan…")
        self.status_var.set("Memproses… (model diunduh otomatis saat pertama dipakai, mohon tunggu)")
        self._log(f"Input : {src}")
        self._log(f"Model : {mode['model']}")
        done = threading.Event()
        progress_state = {"pct": 20.0}
        # Animasi progres selama pemisahan berjalan: naik pelan 20% -> 85%
        # karena audio-separator tidak memberi callback persen yang asli.
        def _animate():
            while not done.is_set():
                if progress_state["pct"] < 85:
                    progress_state["pct"] = min(85, progress_state["pct"] + 1.5)
                    self._set_progress(progress_state["pct"], "Memisahkan stem…")
                time.sleep(2)
        threading.Thread(target=_animate, daemon=True).start()
        try:
            # Import eksplisit supaya PyInstaller ikut membungkus modul-modul
            # yang dipakai audio-separator secara dinamis.
            import audioread  # noqa: F401
            import soundfile  # noqa: F401
            import librosa  # noqa: F401
            import onnxruntime  # noqa: F401
            import torch  # noqa: F401
            import numba  # noqa: F401
            import scipy  # noqa: F401
            import pydub  # noqa: F401
            import tqdm  # noqa: F401
            from audio_separator.separator import Separator
            self._set_progress(10, "Memuat model…")
            model_dir = os.path.join(os.path.expanduser("~"), "models", "audio-separator-models")
            sep = Separator(output_dir=out, output_format="WAV", model_file_dir=model_dir)
            self._log("Memuat model… (unduh otomatis bila belum ada)")
            sep.load_model(model_filename=mode["model"])
            self._set_progress(20, "Memisahkan stem…")
            outputs = sep.separate(src)
            done.set()
            self._log(f"Hasil mentah: {outputs}")
            self._set_progress(92, "Memberi nama file hasil…")
            renamed = self._rename_outputs(out, src, before)
            self._set_progress(100, "Selesai!")
            self.status_var.set(f"Selesai! {len(renamed)} stem tersimpan di: {out}")
            detail = "\n".join(renamed) if renamed else "Tidak ada file WAV baru ditemukan."
            messagebox.showinfo("Selesai", f"Stem tersimpan di:\n{out}\n\n{detail}")
        except ImportError as e:
            done.set()
            self._set_progress(0, "Gagal")
            self._log(f"IMPORT ERROR: {type(e).__name__}: {e}")
            self.status_var.set(f"audio-separator tidak bisa dimuat: {e}")
            messagebox.showerror("Belum terpasang",
                                 f"audio-separator tidak bisa dimuat:\n{e}\n\n"
                                 "Kalau ini versi .exe, coba build terbaru. "
                                 "Kalau ini versi Python, jalankan install.bat dulu.")
        except Exception as e:
            done.set()
            self._set_progress(0, "Gagal")
            self.status_var.set(f"Gagal: {e}")
            self._log(f"ERROR: {type(e).__name__}: {e}")
            messagebox.showerror("Gagal", f"Proses gagal:\n{e}\n\nLihat log di aplikasi.")


if __name__ == "__main__":
    App().mainloop()
