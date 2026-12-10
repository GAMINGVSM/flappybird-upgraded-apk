[app]
title = Flappy Bird School Edition
package.name = flappyschool
package.domain = org.veer

source.dir = .
source.include_exts = py,png,jpg,jpeg,wav,ogg,mp3,ttf,json
source.exclude_dirs = bin,.buildozer,__pycache__,.git

version = 1.0

requirements = python3==3.10.12,hostpython3==3.10.12,pygame

orientation = portrait
fullscreen = 1

icon.filename = %(source.dir)s/icon.png

android.api = 33
android.minapi = 21
android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
p4a.bootstrap = sdl2

[buildozer]
log_level = 2
warn_on_root = 1
