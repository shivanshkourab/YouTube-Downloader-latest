[app]
title = YouTube Downloader
package.name = ytdownloader
package.domain = org.ytdownloader.app
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 1.1.0
requirements = python3,kivy,yt-dlp,certifi,urllib3,idna,charset-normalizer,requests,mutagen
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,ACCESS_NETWORK_STATE
android.api = 34
android.minapi = 28
android.archs = arm64-v8a,armeabi-v7a
android.accept_sdk_license = True
android.skip_update = True
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 0
