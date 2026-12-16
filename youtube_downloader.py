"""Windows desktop edition. Detects FFmpeg and downloads a Windows build automatically."""
import os, sys, shutil, threading, zipfile, tempfile, urllib.request
import customtkinter as ctk
import yt_dlp
from tkinter import filedialog, messagebox

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")
FFMPEG_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"


def app_root():
    return os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))


def find_ffmpeg():
    root = app_root()
    for folder in (os.path.join(root, "ffmpeg", "bin"), os.path.join(root, "bin")):
        if os.path.isfile(os.path.join(folder, "ffmpeg.exe")):
            return folder
    exe = shutil.which("ffmpeg")
    return os.path.dirname(exe) if exe else None


def ensure_ffmpeg():
    found = find_ffmpeg()
    if found: return found
    os.makedirs(os.path.join(app_root(), "ffmpeg"), exist_ok=True)
    archive_path = os.path.join(tempfile.gettempdir(), "yt-dl-ffmpeg.zip")
    request = urllib.request.Request(FFMPEG_URL, headers={"User-Agent": "YTDownloader"})
    with urllib.request.urlopen(request, timeout=90) as response, open(archive_path, "wb") as out:
        shutil.copyfileobj(response, out)
    destination = os.path.join(app_root(), "ffmpeg", "bin")
    os.makedirs(destination, exist_ok=True)
    with zipfile.ZipFile(archive_path) as archive:
        for member in archive.namelist():
            base = member.replace("\\", "/").split("/")[-1].lower()
            if base in ("ffmpeg.exe", "ffprobe.exe"):
                with archive.open(member) as src, open(os.path.join(destination, base), "wb") as dst:
                    shutil.copyfileobj(src, dst)
    if not os.path.isfile(os.path.join(destination, "ffmpeg.exe")):
        raise RuntimeError("FFmpeg download completed but ffmpeg.exe was not found.")
    return destination


class YouTubeDownloader(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("YouTube Downloader"); self.geometry("680x570"); self.resizable(False, False)
        self.folder = os.path.join(os.path.expanduser("~"), "Downloads", "YTDownloader")
        os.makedirs(self.folder, exist_ok=True)
        self.playlist = ctk.BooleanVar(value=False)
        self.ffmpeg_dir = find_ffmpeg()
        ctk.CTkLabel(self, text="YouTube Downloader", font=("Arial", 28, "bold")).pack(pady=22)
        self.url = ctk.CTkEntry(self, placeholder_text="Paste video or playlist URL", width=550, height=44); self.url.pack(pady=10)
        self.quality = ctk.CTkOptionMenu(self, values=["Best Quality", "1080p", "720p", "480p", "360p", "MP3"]); self.quality.pack(pady=10)
        ctk.CTkCheckBox(self, text="Download entire playlist", variable=self.playlist).pack(pady=8)
        self.folder_label = ctk.CTkLabel(self, text=f"Save folder: {self.folder}"); self.folder_label.pack(pady=6)
        ctk.CTkButton(self, text="Choose Download Folder", command=self.choose_folder).pack(pady=6)
        self.ffmpeg_label = ctk.CTkLabel(self, text="FFmpeg: Found" if self.ffmpeg_dir else "FFmpeg: Will auto-download when needed", text_color="green" if self.ffmpeg_dir else "orange"); self.ffmpeg_label.pack(pady=8)
        self.progress = ctk.CTkProgressBar(self, width=500); self.progress.pack(pady=15); self.progress.set(0)
        self.status = ctk.CTkLabel(self, text="Ready"); self.status.pack(pady=8)
        self.button = ctk.CTkButton(self, text="DOWNLOAD", width=220, height=48, command=self.start); self.button.pack(pady=16)

    def choose_folder(self):
        selected = filedialog.askdirectory()
        if selected: self.folder = selected; self.folder_label.configure(text=f"Save folder: {selected}")

    def start(self):
        link = self.url.get().strip()
        if not link.startswith(("https://", "http://")):
            messagebox.showerror("Invalid link", "Please paste a valid URL."); return
        self.button.configure(state="disabled"); self.progress.set(0); self.status.configure(text="Preparing...")
        threading.Thread(target=self.download, args=(link, self.quality.get(), self.playlist.get()), daemon=True).start()

    def hook(self, data):
        if data.get("status") == "downloading":
            total = data.get("total_bytes") or data.get("total_bytes_estimate")
            if total: self.after(0, lambda p=data.get("downloaded_bytes", 0)/total: self.progress.set(min(1, p)))
            self.after(0, lambda: self.status.configure(text="Downloading..."))
        elif data.get("status") == "finished": self.after(0, lambda: self.status.configure(text="Processing..."))

    def download(self, link, quality, playlist):
        try:
            self.ffmpeg_dir = ensure_ffmpeg()
            self.after(0, lambda: self.ffmpeg_label.configure(text="FFmpeg: Found / auto-installed", text_color="green"))
            opts = {"outtmpl": os.path.join(self.folder, "%(title).180B [%(id)s].%(ext)s"), "progress_hooks": [self.hook], "noplaylist": not playlist, "ffmpeg_location": self.ffmpeg_dir, "retries": 5, "fragment_retries": 5}
            if quality == "MP3": opts.update({"format":"bestaudio/best", "postprocessors":[{"key":"FFmpegExtractAudio", "preferredcodec":"mp3", "preferredquality":"192"}]})
            else:
                h = {"1080p":1080,"720p":720,"480p":480,"360p":360}.get(quality)
                opts["format"] = "bestvideo*+bestaudio/best" if h is None else f"bestvideo[height<={h}]+bestaudio/best[height<={h}]"
                opts["merge_output_format"] = "mp4"
            with yt_dlp.YoutubeDL(opts) as ydl: ydl.download([link])
            self.after(0, self.progress.set, 1); self.after(0, lambda: self.status.configure(text="Download complete!"))
            self.after(0, lambda: messagebox.showinfo("Success", f"Saved in:\n{self.folder}"))
        except Exception as exc:
            self.after(0, lambda e=str(exc): self.status.configure(text="Download failed"))
            self.after(0, lambda e=str(exc): messagebox.showerror("Download error", e))
        finally: self.after(0, lambda: self.button.configure(state="normal"))

if __name__ == "__main__": YouTubeDownloader().mainloop()
