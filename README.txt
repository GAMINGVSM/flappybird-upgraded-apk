FLAPPY BIRD SCHOOL EDITION - ANDROID PROJECT

Files:
  main.py          the game (touch version; also runs on PC: python main.py)
  buildozer.spec   build settings for the APK
  icon.png         app icon
  sounds/          all sounds (your voices, Fahh, music, effects) as .wav

Test on PC first:   python main.py   (click = tap)

Build the APK (Linux or WSL2 Ubuntu 22.04):
  sudo apt update
  sudo apt install -y git zip unzip openjdk-17-jdk python3-pip python3-venv \
       autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev \
       libtinfo5 cmake libffi-dev libssl-dev
  python3 -m venv ~/bvenv && source ~/bvenv/bin/activate
  pip install --upgrade pip buildozer "cython<3"
  cd <this folder>        (copy it into your Linux home first, e.g. ~/FlappyBird_Android)
  buildozer android debug
The APK appears in the bin/ folder.

BUILD WITH GITHUB (no Linux needed)
  1. Upload everything in this folder to a GitHub repo (main.py, buildozer.spec,
     icon.png, sounds/, and .github/workflows/build-apk.yml).
  2. Open the repo's "Actions" tab -> "Build Android APK" -> Run workflow.
  3. When it turns green, open the run and download "FlappyBird-APK" under Artifacts.
