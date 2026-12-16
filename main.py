"""Android Kivy YouTube downloader. FFmpeg is downloaded on first use when needed."""
import os, sys, zipfile, tempfile, threading, shutil, platform as host_platform
from urllib.request import Request, urlopen
from kivy.app import App
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.checkbox import CheckBox
from kivy.uix.label import Label
from kivy.uix.progressbar import ProgressBar
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.utils import platform
import yt_dlp

FFMPEG_RELEASE = "9.1"
FFMPEG_BASE = f"https://github.com/Tyrrrz/FFmpegBin/releases/download/{FFMPEG_RELEASE}/"
FFMPEG_SHA256 = {
    "arm64": "f8f1e5aa4f0e1367ebcafa7e9f9d44956c4e55407b0366aa74edd4087ac9c83c",
    "arm": "345ee0a5db7c5a2fb475d9b4c4f2d6f166806b09f93ca72af0459409915088a9",
    "x64": "c3bdc713fd7c5a2fb475d9b4c4f2d6f166806b09f93ca72af0459409915088a9",
    "x86": "a0930f03d3ee1adfa829fb090d1d3a98b5925e8e3ef2187198e91d1395485175",
}


def app_data_dir():
    if platform == "android":
        try:
            from android.storage import app_storage_path
            return app_storage_path()
        except Exception:
            pass
    return os.path.join(os.path.expanduser("~"), ".ytdownloader")


def download_folder():
    if platform == "android":
        try:
            from android.storage import primary_external_storage_path
            path = os.path.join(primary_external_storage_path(), "Download", "YTDownloader")
            os.makedirs(path, exist_ok=True)
            return path
        except Exception:
            pass
    path = os.path.join(app_data_dir(), "Downloads")
    os.makedirs(path, exist_ok=True)
    return path


def android_abi():
    try:
        from jnius import autoclass
        Build = autoclass("android.os.Build")
        abi = str(Build.SUPPORTED_ABIS[0]).lower()
    except Exception:
        abi = host_platform.machine().lower()
    if "arm64" in abi or "aarch64" in abi: return "arm64"
    if "armeabi" in abi or abi in ("arm", "armv7l"): return "arm"
    if "x86_64" in abi or "x64" in abi: return "x64"
    if "x86" in abi or "i686" in abi: return "x86"
    raise RuntimeError("Unsupported Android CPU architecture: " + abi)


def find_ffmpeg():
    root = app_data_dir()
    candidate = os.path.join(root, "ffmpeg", "ffmpeg")
    if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
        return candidate
    return shutil.which("ffmpeg")


def ensure_android_ffmpeg(status_cb=None):
    found = find_ffmpeg()
    if found:
        return found
    if platform != "android":
        return None
    abi = android_abi()
    filename = f"ffmpeg-android-{abi}.zip"
    url = FFMPEG_BASE + filename
    if status_cb: status_cb("Downloading Android FFmpeg (first time only)...")
    req = Request(url, headers={"User-Agent": "YTDownloader/1.0"})
    with urlopen(req, timeout=60) as response:
        data = response.read()
    import hashlib
    expected = FFMPEG_SHA256[abi]
    if hashlib.sha256(data).hexdigest() != expected:
        raise RuntimeError("FFmpeg download checksum did not match; download cancelled.")
    root = os.path.join(app_data_dir(), "ffmpeg")
    os.makedirs(root, exist_ok=True)
    with zipfile.ZipFile(__import__('io').BytesIO(data)) as archive:
        names = [n for n in archive.namelist() if n.rstrip("/").split("/")[-1] == "ffmpeg"]
        if not names:
            raise RuntimeError("FFmpeg archive did not contain an ffmpeg executable.")
        member = names[0]
        target = os.path.join(root, "ffmpeg")
        with archive.open(member) as src, open(target, "wb") as dst:
            shutil.copyfileobj(src, dst)
    os.chmod(target, 0o755)
    return target


class DownloaderUI(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=18, spacing=10, **kwargs)
        self.folder = download_folder()
        self.add_widget(Label(text="YouTube Downloader", font_size="24sp", bold=True, size_hint_y=None, height=48))
        self.url = TextInput(hint_text="Paste YouTube video / playlist URL", multiline=False, size_hint_y=None, height=48)
        self.add_widget(self.url)
        self.quality = Spinner(text="Best Quality", values=("Best Quality", "1080p", "720p", "480p", "360p", "MP3"), size_hint_y=None, height=48)
        self.add_widget(self.quality)
        row = BoxLayout(size_hint_y=None, height=38)
        self.playlist = CheckBox(active=False, size_hint_x=None, width=42)
        row.add_widget(self.playlist); row.add_widget(Label(text="Download entire playlist", halign="left"))
        self.add_widget(row)
        self.add_widget(Label(text="Save folder: Download/YTDownloader", size_hint_y=None, height=32))
        self.progress = ProgressBar(max=100, value=0, size_hint_y=None, height=22); self.add_widget(self.progress)
        self.status = Label(text="Ready", size_hint_y=None, height=56); self.add_widget(self.status)
        self.btn = Button(text="DOWNLOAD", size_hint_y=None, height=52); self.btn.bind(on_press=self.start); self.add_widget(self.btn)
        self.add_widget(Label(text="FFmpeg is detected automatically and downloaded on first use when needed.", font_size="12sp"))

    def ui(self, status_text=None, progress=None, disabled=None):
        def apply(_dt):
            if status_text is not None: self.status.text = status_text
            if progress is not None: self.progress.value = progress
            if disabled is not None: self.btn.disabled = disabled
        Clock.schedule_once(apply, 0)

    def start(self, *_):
        link = self.url.text.strip()
        if not link.startswith(("https://", "http://")):
            self.status.text = "Please paste a valid URL."; return
        self.btn.disabled = True; self.progress.value = 0; self.status.text = "Preparing..."
        threading.Thread(target=self.run, args=(link, self.quality.text, self.playlist.active), daemon=True).start()

    def hook(self, d):
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            if total: self.ui(progress=min(100, d.get("downloaded_bytes", 0) * 100 / total))
            self.ui(status_text="Downloading...")
        elif d.get("status") == "finished": self.ui(status_text="Processing...")

    def run(self, link, quality, playlist):
        try:
            ffmpeg = ensure_android_ffmpeg(lambda s: self.ui(status_text=s))
            opts = {"outtmpl": os.path.join(self.folder, "%(title).180B [%(id)s].%(ext)s"), "progress_hooks": [self.hook], "noplaylist": not playlist, "retries": 5, "fragment_retries": 5, "quiet": True}
            if ffmpeg: opts["ffmpeg_location"] = ffmpeg
            if quality == "MP3":
                if not ffmpeg: raise RuntimeError("FFmpeg unavailable; cannot convert to MP3.")
                opts.update({"format":"bestaudio/best", "postprocessors":[{"key":"FFmpegExtractAudio","preferredcodec":"mp3","preferredquality":"192"}]})
            else:
                h = {"1080p":1080,"720p":720,"480p":480,"360p":360}.get(quality)
                if ffmpeg:
                    opts["format"] = "bestvideo*+bestaudio/best" if h is None else f"bestvideo[height<={h}]+bestaudio/best[height<={h}]"
                    opts["merge_output_format"] = "mp4"
                else:
                    opts["format"] = "best[ext=mp4]/best" if h is None else f"best[height<={h}][ext=mp4]/best[height<={h}]/best"
            with yt_dlp.YoutubeDL(opts) as ydl: ydl.download([link])
            self.ui(progress=100, status_text="Download complete! Check Download/YTDownloader.")
        except Exception as exc:
            self.ui(status_text="Error: " + str(exc).replace("\n", " ")[:180])
        finally: self.ui(disabled=False)


class DownloaderApp(App):
    def build(self): return DownloaderUI()

if __name__ == "__main__": DownloaderApp().run()
