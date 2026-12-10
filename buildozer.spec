[app]
title = Flappy Bird School Edition
package.name = flappyschool
package.domain = org.veer

source.dir = .
source.include_exts = py,png,wav,ogg,json
source.exclude_dirs = bin,.buildozer,__pycache__,.git

version = 1.0

# pygame on Android is picky: this Python version pin is the combination that
# people report working. If the build complains, see the notes in the chat.
requirements = python3==3.10.12,hostpython3==3.10.12,pygame

orientation = portrait
fullscreen = 1

icon.filename = %(source.dir)s/icon.png

android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
p4a.bootstrap = sdl2

[buildozer]
log_level = 2
warn_on_root = 1
