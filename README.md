# YouTube Downloader (Windows + Android)

This clean project contains two separate apps:

- `youtube_downloader.py`: Windows desktop app (CustomTkinter).
- `main.py`: Android app (Kivy; used by Buildozer).

## Features

- Single video and playlist downloads.
- Best Quality, 1080p, 720p, 480p, 360p and MP3.
- Progress/status display.
- Windows: detects FFmpeg on PATH or in `ffmpeg/bin`; if missing, downloads the Windows FFmpeg essentials archive on first download and extracts `ffmpeg.exe`/`ffprobe.exe`.
- Android: detects its private FFmpeg binary; if missing, downloads the matching Android architecture build on first download, checks SHA-256, and installs it in app-private storage.
- Android saves to `Download/YTDownloader` when the OS allows it; otherwise it uses app-private storage.

## Windows: run from Python

```powershell
py -m pip install -r requirements.txt
py youtube_downloader.py
```

The first Windows download may take extra time because FFmpeg is downloaded automatically. Internet access is required.

## Android APK: GitHub Actions

1. Upload/replace the project files in your GitHub repository. Keep the `.github/workflows` folder.
2. Remove any older duplicate Android workflow (for example `.github/workflows/main.yml`) so only `android.yml` builds the APK.
3. Open **Actions** and select **Build Android APK**.
4. Wait for the green check, open the run, and download `YouTubeDownloader-Android-APK` under Artifacts.

The Android workflow pre-installs stable Android SDK Build Tools `35.0.0` and platform API 34. The Buildozer config skips automatic SDK updates so it does not try to install a newer release-candidate build-tools package.

## Important notes

- Android uses a separate Kivy app; the Windows CustomTkinter UI cannot run on Android.
- Android FFmpeg is downloaded at runtime on first use (not bundled into the APK), so the first Android download needs internet and may take some time. The downloaded binary is stored in app-private storage and verified against its published SHA-256 checksum.
- MP3 conversion and merging separate video/audio streams require FFmpeg. If FFmpeg cannot be downloaded, the Android app will show an error rather than silently claiming MP3 conversion succeeded.
- Building an APK is not the same as testing it on a physical Android device. The workflow must complete successfully, then the APK should be installed and tested on the target phone.
- Use the app only for content you have permission to download and in accordance with YouTube's terms and applicable law.
