"""Flappy Bird : School Edition - touch / Android version (main.py).
Also runs on a PC (python main.py) - click with the mouse to test."""
import os
import re
import math
import json
import array
import random
import sys
import pygame

# True when running inside the Android app
ANDROID = "ANDROID_ARGUMENT" in os.environ or hasattr(sys, "getandroidapilevel")

pygame.mixer.pre_init(22050, -16, 1, 1024 if ANDROID else 512)
pygame.init()

# SETTINGS
WIDTH, HEIGHT = 500, 700
FPS = 60

GAME_TITLE = "Flappy Bird : School Edition"
CREATOR = "Veer"              # shown as "Made by ..." on the main menu
DEFAULT_NAME = "Veer"         # used if the player leaves the name empty
TEACHER_CALL = "mam"          # how the teacher is called in speech bubbles
COLLEGE_NAME = "NOWROSJEE WADIA COLLEGE"   # shown on the building sign

# The game is always drawn on a fixed 500x700 canvas ("screen"). present() scales
# that canvas to fit any phone screen (black bars if the ratio is different) and
# to_game() converts a finger position back into canvas coordinates.
if ANDROID:
    window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
else:
    window = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
screen = pygame.Surface((WIDTH, HEIGHT), 0, window)
pygame.display.set_caption(GAME_TITLE)
clock = pygame.time.Clock()

def present():
    win = pygame.display.get_surface()
    ww, wh = win.get_size()
    sc = min(ww / WIDTH, wh / HEIGHT)
    sw, sh = max(1, int(WIDTH * sc)), max(1, int(HEIGHT * sc))
    ox, oy = (ww - sw) // 2, (wh - sh) // 2
    if ox > 0 or oy > 0:
        win.fill((0, 0, 0))
    if (sw, sh) == (WIDTH, HEIGHT):
        win.blit(screen, (ox, oy))
    else:
        pygame.transform.scale(screen, (sw, sh), win.subsurface((ox, oy, sw, sh)))
    pygame.display.flip()

def to_game(pos):
    win = pygame.display.get_surface()
    ww, wh = win.get_size()
    sc = min(ww / WIDTH, wh / HEIGHT) or 1.0
    sw, sh = int(WIDTH * sc), int(HEIGHT * sc)
    return ((pos[0] - (ww - sw) // 2) / sc, (pos[1] - (wh - sh) // 2) / sc)

# COLORS
WHITE = (255, 255, 255)
BLACK = (40, 45, 65)
SKY = (105, 195, 255)
GREEN = (70, 195, 75)
DARK_GREEN = (35, 145, 55)
YELLOW = (255, 220, 50)
ORANGE = (255, 145, 30)
RED = (245, 75, 75)
GROUND = (220, 180, 110)
SKIN = (235, 190, 150)

# FONTS
def make_font(size, bold=False):
    if not ANDROID:
        try:
            return pygame.font.SysFont("comicsansms", size, bold=bold)
        except Exception:
            pass
    f = pygame.font.Font(None, int(size * 1.25))
    f.set_bold(bold)
    return f

title_font = make_font(48, True)
font = make_font(27, True)
small_font = make_font(19)
tag_font = make_font(14, True)
burst_font = make_font(44, True)

def draw_text_center(text, fnt, color, x, y):
    image = fnt.render(text, True, color)
    screen.blit(image, image.get_rect(center=(x, y)))

# quick loading screen while music is built
screen.fill((40, 90, 65))
draw_text_center("Loading...", font, WHITE, WIDTH // 2, HEIGHT // 2)
present()

# ---------------------------------------------------------------- SAVE DATA
DATA_DIR = os.environ.get("ANDROID_PRIVATE") or os.path.dirname(os.path.abspath(__file__))
SAVE_FILE = os.path.join(DATA_DIR, "flappy_save.json")

def load_save():
    try:
        with open(SAVE_FILE, "r") as f:
            data = json.load(f)
            return data.get("best", 0), data.get("name", DEFAULT_NAME)
    except (OSError, ValueError, AttributeError):
        return 0, DEFAULT_NAME

best_score, saved_name = load_save()
player_name = saved_name
name_text = saved_name

def save_data():
    try:
        with open(SAVE_FILE, "w") as f:
            json.dump({"best": best_score, "name": player_name}, f)
    except OSError:
        pass

# ---------------------------------------------------------------- SOUND
# Your own recordings win over the built-in sounds. Make a "sounds" folder
# next to this file and drop in any of these (wav / ogg / mp3):
#   bgm            chase music            bgm_menu     menu music
#   tension        tense build-up         punch        punch on black screen
#   flap           jump sound             hit          bump into pole
#   gulp           scared gulp            cut          scene cut whoosh
#   mam_homework   mam: where is your homework?
#   veer_scared    Veer: uh... mam... I...
#   mam_shout      mam shouting "AHHHH!" at the end of the intro
#   mam_stop       mam: stop right there!
#   mam_gone       mam: now toh you are gone!
# Press M in game to mute / unmute everything.
BASE = os.path.dirname(os.path.abspath(__file__))
SOUND_DIR = os.path.join(BASE, "sounds")
AUDIO_OK = pygame.mixer.get_init() is not None
muted = False

FUZZY_NAMES = ("mam_homework", "veer_scared", "mam_stop", "mam_gone", "mam_shout")

def _try_load(path):
    try:
        return pygame.mixer.Sound(path)
    except pygame.error:
        return None

def load_sound(name, extra_dir=None, extra_name=None):
    if not AUDIO_OK:
        return None
    for folder in (SOUND_DIR, BASE):
        for ext in (".wav", ".ogg", ".mp3"):
            path = os.path.join(folder, name + ext)
            if os.path.exists(path):
                snd = _try_load(path)
                if snd:
                    return snd
                print("[sound] found but could not load:", path)
    # forgiving match for the voice recordings: ignores capital letters and
    # extras like "mam_homework (1).wav" or "mam_homework.wav.wav"
    if name in FUZZY_NAMES:
        for folder in (SOUND_DIR, BASE):
            if not os.path.isdir(folder):
                continue
            for fn in sorted(os.listdir(folder)):
                low = fn.lower()
                if low.startswith(name) and (".wav" in low or ".ogg" in low or ".mp3" in low):
                    snd = _try_load(os.path.join(folder, fn))
                    if snd:
                        print("[sound] using", os.path.join(folder, fn))
                        return snd
                    print("[sound] found but could not load (not a real wav/mp3/ogg?):", fn)
    if name == "punch" and os.path.isdir(SOUND_DIR):
        # any file with "punch" in its name works, e.g. soraatwod-punch-416719.mp3
        for fn in sorted(os.listdir(SOUND_DIR)):
            low = fn.lower()
            if "punch" in low and low.endswith((".wav", ".ogg", ".mp3")):
                snd = _try_load(os.path.join(SOUND_DIR, fn))
                if snd:
                    return snd
    if extra_dir and extra_name:
        path = os.path.join(extra_dir, extra_name)
        if os.path.exists(path):
            return _try_load(path)
    return None

def to_sound(samples):
    """samples: list of floats in -1..1"""
    rate, _, chans = pygame.mixer.get_init()
    buf = array.array("h")
    for v in samples:
        v = max(-1.0, min(1.0, v))
        iv = int(v * 30000)
        for _ in range(chans):
            buf.append(iv)
    return pygame.mixer.Sound(buffer=buf.tobytes())

def synth(duration, fn):
    if not AUDIO_OK:
        return None
    rate = pygame.mixer.get_init()[0]
    return to_sound([fn(i / rate) for i in range(int(rate * duration))])

def trim_punch(snd):
    """Cut the silence before the hit and the long tail, so many copies can
    be layered on top of each other and each one lands exactly on time."""
    try:
        rate, fmt, chans = pygame.mixer.get_init()
        if fmt != -16:
            return snd
        a = array.array("h")
        a.frombytes(snd.get_raw())
        first = next((i for i, v in enumerate(a) if abs(v) > 1500), None)
        if first is None:
            return snd
        start = max(0, first - 60 * chans)
        b = a[start:start + int(0.55 * rate) * chans]
        n = len(b)
        fade = int(0.12 * rate) * chans
        for i in range(max(0, n - fade), n):
            b[i] = int(b[i] * (n - i) / fade)
        return pygame.mixer.Sound(buffer=b.tobytes())
    except Exception:
        return snd

def _punch(t):
    thud = math.sin(2 * math.pi * (140 * t - 150 * t * t))
    noise = random.uniform(-1, 1) * math.exp(-t * 45) * 0.7
    return (thud * 0.9 + noise) * math.exp(-t * 12)

def _gulp(t):
    env = math.sin(math.pi * min(1.0, t / 0.22))
    return math.sin(2 * math.pi * (520 * t - 1100 * t * t)) * env * 0.6

def _flap(t):
    p = min(1.0, t / 0.14)
    return math.sin(2 * math.pi * (380 * t + 3500 * t * t)) * (1 - p) * 0.55

def _hit(t):
    noise = random.uniform(-1, 1) * math.exp(-t * 35) * 0.8
    thud = math.sin(2 * math.pi * (180 * t - 300 * t * t)) * math.exp(-t * 14) * 0.9
    return noise + thud

def _make_shout():
    """Crude synthetic 'AHHH' (vowel-like buzz with a wobble) if no recording is given."""
    if not AUDIO_OK:
        return None
    rate = pygame.mixer.get_init()[0]
    D = 1.0
    phase = 0.0
    out = []
    for i in range(int(rate * D)):
        t = i / rate
        f0 = 330 - 70 * t + 14 * math.sin(2 * math.pi * 6 * t)
        phase += 2 * math.pi * f0 / rate
        v = 0.0
        for k in range(1, 19):
            fk = k * f0
            w = (math.exp(-((fk - 800) / 380) ** 2)
                 + 0.7 * math.exp(-((fk - 1250) / 450) ** 2)
                 + 0.3 * math.exp(-((fk - 2600) / 700) ** 2))
            v += w * math.sin(k * phase) / k
        v += random.uniform(-1, 1) * 0.05
        env = min(1.0, t / 0.04) * (1.0 if t < 0.7 else max(0.0, 1 - (t - 0.7) / 0.3))
        out.append(v * env)
    peak = max(abs(x) for x in out) or 1.0
    return to_sound([x / peak * 0.9 for x in out])

def _make_cut():
    y = [0.0]
    D = 0.4
    def fn(t):
        y[0] += (random.uniform(-1, 1) - y[0]) * 0.25
        return y[0] * math.sin(math.pi * t / D) * 1.4
    return synth(D, fn)

def _make_tension():
    D = 4.2
    beats = []
    tb, per = 0.3, 0.85
    while tb < D - 0.2:
        beats.append(tb)
        tb += per
        per = max(0.38, per * 0.93)

    def fn(t):
        p = t / D
        drone = math.sin(2 * math.pi * (50 * t + 30 * t * t / D)) * (0.25 + 0.4 * p)
        drone2 = math.sin(2 * math.pi * (75 * t + 45 * t * t / D)) * (0.12 + 0.2 * p)
        scr = 0.0
        if p > 0.35:
            q = (p - 0.35) / 0.65
            vib = math.sin(2 * math.pi * 6 * t) * 8
            scr = math.sin(2 * math.pi * ((500 + 900 * q * q) * t + vib)) * 0.18 * q * q
        hb = 0.0
        for b in beats:
            if t < b:
                break
            if t - b > 0.45:
                continue
            for off, amp in ((0.0, 1.0), (0.17, 0.7)):
                dt = t - b - off
                if 0 <= dt < 0.25:
                    hb += math.sin(2 * math.pi * (70 * dt - 100 * dt * dt)) * math.exp(-dt * 16) * amp * 0.9
        return (drone + drone2 + scr + hb) * 0.85
    return synth(D, fn)

# ---- tiny music synth (no numpy needed)
def midi_hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)

def tri(ph):
    ph -= math.floor(ph)
    return 4 * abs(ph - 0.5) - 1

def sq(ph):
    return 1.0 if (ph - math.floor(ph)) < 0.5 else -1.0

def add_note(buf, rate, start, length, freq, amp, wave, decay):
    length = min(length, len(buf) - start)
    for k in range(length):
        t = k / rate
        env = min(1.0, t / 0.004) * math.exp(-t * decay)
        buf[start + k] += amp * env * wave(freq * t)

def render_music(chords, patterns, bpm, lead_wave, lead_amp, bass_amp, cycles=2):
    rate = pygame.mixer.get_init()[0]
    spc = int(60.0 / bpm / 2 * rate)            # samples per eighth note
    nsteps = len(chords) * 8 * cycles
    buf = [0.0] * (spc * nsteps)
    for i in range(nsteps):
        chord = chords[(i // 8) % len(chords)]
        pat = patterns[(i // (8 * len(chords))) % len(patterns)]
        idx = pat[i % 8]
        note = chord[idx % 3] + 12 * (idx // 3) + 12
        add_note(buf, rate, i * spc, spc, midi_hz(note), lead_amp, lead_wave, 6)
        if i % 2 == 0:
            add_note(buf, rate, i * spc, spc * 2, midi_hz(chord[0] - 12), bass_amp, tri, 3)
    peak = max(abs(v) for v in buf) or 1.0
    return to_sound([v / peak * 0.85 for v in buf])

def make_chase_music():
    # tense minor loop: Am - F - G - E
    chords = [[57, 60, 64], [53, 57, 60], [55, 59, 62], [52, 56, 59]]
    patterns = [[0, 1, 2, 1, 0, 1, 2, 1], [0, 2, 3, 2, 0, 2, 4, 2]]
    return render_music(chords, patterns, 150, sq, 0.16, 0.55)

def make_menu_music():
    # calm classroom loop: C - Am - F - G
    chords = [[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]]
    patterns = [[0, 1, 2, 3, 2, 1, 2, 1]]
    return render_music(chords, patterns, 90, tri, 0.4, 0.5, cycles=1)

if AUDIO_OK:
    _p = load_sound("punch")
    s_punch = trim_punch(_p) if _p else synth(0.4, _punch)
    pygame.mixer.set_num_channels(24)
    s_gulp = load_sound("gulp") or synth(0.22, _gulp)
    s_flap = load_sound("flap") or synth(0.14, _flap)
    s_hit = load_sound("hit") or synth(0.3, _hit)
    s_cut = load_sound("cut") or _make_cut()
    s_shout = load_sound("mam_shout") or _make_shout()
    s_tension = load_sound("tension") or _make_tension()
    bgm_chase = load_sound("bgm") or make_chase_music()
    bgm_menu = load_sound("bgm_menu") or make_menu_music()
else:
    s_punch = s_gulp = s_flap = s_hit = s_cut = s_tension = s_shout = None
    bgm_chase = bgm_menu = None

for _snd, _vol in ((s_flap, 0.35), (s_hit, 0.8), (s_gulp, 0.7),
                   (s_cut, 0.5), (s_tension, 0.75), (s_punch, 1.0), (s_shout, 0.9)):
    if _snd:
        _snd.set_volume(_vol)

def play(snd):
    if snd and not muted:
        snd.play()

def play_punch():
    """One punch on its own channel, slightly different loudness each time."""
    if s_punch and not muted:
        ch = s_punch.play()
        if ch:
            ch.set_volume(random.uniform(0.45, 0.65))

current_bgm = None   # (sound, volume)

def bgm_stop():
    global current_bgm
    if current_bgm:
        current_bgm[0].stop()
    current_bgm = None

def bgm_play(snd, vol):
    global current_bgm
    bgm_stop()
    if not snd:
        return
    snd.set_volume(0.0 if muted else vol)
    snd.play(loops=-1)
    current_bgm = (snd, vol)

def toggle_mute():
    global muted
    muted = not muted
    if current_bgm:
        current_bgm[0].set_volume(0.0 if muted else current_bgm[1])

# ---- character voices
# Real recordings in sounds/ always win. Otherwise the game tries to make the
# voices with your PC's built-in speech (needs: pip install pyttsx3). They are
# saved in sounds/voices so this happens only once per name.
VOICE_DIR = os.path.join(SOUND_DIR, "voices")
VOICE_LINES = {
    # key: (spoken text, female voice?)
    "mam_homework": ("{name}, where is your homework?", True),
    "veer_scared": ("Uh... ma'am... I...", False),
    "mam_stop": ("Stop right there, {name}!", True),
    "mam_gone": ("{name}, now toh you are gone!", True),
}

def _safe(name):
    return re.sub(r"[^A-Za-z0-9_-]", "_", name) or "player"

def voice_file(key, name):
    return os.path.join(VOICE_DIR, f"{_safe(name)}_{key}.wav")

def _pick_voice(engine, female):
    try:
        voices = engine.getProperty("voices")
    except Exception:
        return None
    prefer = ("heera", "zira", "hazel", "female") if female else ("ravi", "david", "mark", "george")
    for want in prefer:
        for v in voices:
            label = (getattr(v, "name", "") or "").lower()
            if want in label and (female or "female" not in label):
                return v.id
    return None

def generate_voices(name):
    # AI / text-to-speech voices are switched OFF. Only your own recordings
    # in the "sounds" folder are used, and no "voices" folder is created.
    return
    missing = [k for k in VOICE_LINES
               if load_sound(k) is None and not os.path.exists(voice_file(k, name))]
    if not missing:
        return
    try:
        import pyttsx3
        os.makedirs(VOICE_DIR, exist_ok=True)
        engine = pyttsx3.init()
        engine.setProperty("rate", 165)
        for key in missing:
            text, female = VOICE_LINES[key]
            vid = _pick_voice(engine, female)
            if vid:
                engine.setProperty("voice", vid)
            engine.save_to_file(text.format(name=name), voice_file(key, name))
        engine.runAndWait()
        try:
            engine.stop()
        except Exception:
            pass
    except Exception as e:
        print("Could not make voices (install pyttsx3 or add recordings):", e)

v_mam_ask = v_veer_scared = v_mam_stop = v_mam_gone = None

# "Fahh" sound effect that plays in the background when mam asks about the homework.
# Put fahhhhh.mp3 next to this file (or inside the "sounds" folder).
s_fahh = None          # loaded as a normal sound (preferred)
fahh_path = None       # fallback: streamed through pygame.mixer.music

def _find_fahh():
    for folder in (BASE, SOUND_DIR, os.getcwd()):
        if not os.path.isdir(folder):
            continue
        for fn in sorted(os.listdir(folder)):
            low = fn.lower()
            if low.startswith("fah") and low.endswith((".mp3", ".wav", ".ogg")):
                return os.path.join(folder, fn)
    return None

if AUDIO_OK:
    fahh_path = _find_fahh()
    if fahh_path is None:
        print("[Fahh sfx] fahhhhh.mp3 NOT FOUND. Put it in:", BASE)
    else:
        try:
            s_fahh = pygame.mixer.Sound(fahh_path)
            s_fahh.set_volume(0.9)
            print("[Fahh sfx] loaded:", fahh_path)
        except pygame.error as e:
            print("[Fahh sfx] Sound() failed (", e, ") - using music player instead")

def play_fahh():
    if muted:
        return
    if s_fahh:
        s_fahh.play()
    elif fahh_path:
        try:
            pygame.mixer.music.load(fahh_path)
            pygame.mixer.music.set_volume(0.9)
            pygame.mixer.music.play()
        except pygame.error as e:
            print("[Fahh sfx] could not play:", e)

def stop_fahh():
    if s_fahh:
        s_fahh.stop()
    try:
        pygame.mixer.music.stop()
    except pygame.error:
        pass

def load_voices(name):
    global v_mam_ask, v_veer_scared, v_mam_stop, v_mam_gone
    def get(key):
        return load_sound(key)
    v_mam_ask = get("mam_homework")
    v_veer_scared = get("veer_scared")
    v_mam_stop = get("mam_stop")
    v_mam_gone = get("mam_gone")
    print("[voices] looking in:", SOUND_DIR)
    for k, v in (("mam_homework", v_mam_ask), ("veer_scared", v_veer_scared),
                 ("mam_stop", v_mam_stop), ("mam_gone", v_mam_gone),
                 ("mam_shout", s_shout)):
        print("[voices]", k, "->", "OK" if v else "MISSING")

def prepare_voices(name):
    generate_voices(name)
    load_voices(name)

def stop_story_audio():
    stop_fahh()
    for s in (s_tension, s_gulp, s_cut, s_shout, v_mam_ask, v_veer_scared, v_mam_stop, v_mam_gone):
        if s:
            s.stop()

# ---------------------------------------------------------------- GAME VARIABLES
state = "menu"   # menu, name, loading, intro, playing, caught, blackout, gameover
paused = False

bird_x = 170
bird_y = 320
bird_velocity = 0

GRAVITY = 0.42
JUMP = -8
PIPE_SPEED = 3
PIPE_GAP = 180

pipes = []
score = 0
frame = 0

# STORY VARIABLES
intro_t = 0
INTRO_END = 430
SHOUT_AT = 320
caught_t = 0
CAUGHT_END = 110
black_t = 0
BLACK_END = 215          # ~3 seconds of punching + a short tail
black_hits = []
bursts = []
hit_pulse = 0
loading_t = 0
flash = 0
bg_scroll = 0

MAM_SCALE = 1.1
MAM_CHASE_X = 48
MAM_MAX_Y = int(HEIGHT - 122 * MAM_SCALE - 12)    # keeps her feet on screen
mam_x = MAM_CHASE_X
mam_y = 290

# CLOUDS
clouds = [
    [random.randint(0, WIDTH), random.randint(50, 260)]
    for _ in range(7)
]

# BUTTON RECTANGLES
play_button = pygame.Rect(150, 390, 200, 65)
start_button = pygame.Rect(283, 602, 188, 48)   # START key on the on-screen keyboard
resume_button = pygame.Rect(150, 340, 200, 60)
pause_home_button = pygame.Rect(150, 425, 200, 60)
restart_button = pygame.Rect(140, 430, 220, 60)
gameover_home_button = pygame.Rect(140, 510, 220, 60)

# BUTTON
def draw_button(rect, text, color=GREEN):
    pygame.draw.rect(
        screen, DARK_GREEN,
        (rect.x, rect.y + 5, rect.width, rect.height),
        border_radius=18
    )

    pygame.draw.rect(
        screen, color, rect,
        border_radius=18
    )

    label = font.render(text, True, WHITE)
    screen.blit(label, label.get_rect(center=rect.center))

# SPEECH BUBBLE
def draw_bubble(text, cx, cy, tail_x, tail_y):
    img = small_font.render(text, True, BLACK)
    r = img.get_rect(center=(cx, cy)).inflate(30, 22)
    r.clamp_ip(screen.get_rect().inflate(-10, -10))

    pygame.draw.rect(screen, WHITE, r, border_radius=14)
    pygame.draw.rect(screen, BLACK, r, 2, border_radius=14)

    tx = max(r.left + 20, min(r.right - 20, tail_x))
    pygame.draw.polygon(
        screen, WHITE,
        [(tx - 10, r.bottom - 2), (tx + 10, r.bottom - 2), (tail_x, tail_y)]
    )
    pygame.draw.lines(
        screen, BLACK, False,
        [(tx - 10, r.bottom), (tail_x, tail_y), (tx + 10, r.bottom)], 2
    )
    screen.blit(img, img.get_rect(center=r.center))

# BACKGROUND
def draw_cloud(x, y):
    pygame.draw.circle(screen, WHITE, (int(x), int(y)), 20)
    pygame.draw.circle(screen, WHITE, (int(x+22), int(y-10)), 25)
    pygame.draw.circle(screen, WHITE, (int(x+45), int(y)), 20)

def update_clouds():
    for cloud in clouds:
        cloud[0] -= 0.6

        if cloud[0] < -80:
            cloud[0] = WIDTH + random.randint(20, 120)
            cloud[1] = random.randint(50, 260)

# ---------------------------------------------------------------- CHASE BACKGROUND
# The chase scrolls through a sequence of places:
#   classroom -> school -> basketball court -> playground -> (school again...)
CLASS_W = 1000
SEG_W = 1200
OUTDOOR = ["school", "court", "playground"]

def vis(x, pad=130):
    return -pad < x < WIDTH + pad

def draw_tree(x):
    pygame.draw.rect(screen, (120, 80, 50), (x - 6, 592, 12, 58))
    pygame.draw.circle(screen, (50, 150, 70), (x, 575), 22)
    pygame.draw.circle(screen, (50, 150, 70), (x - 15, 592), 16)
    pygame.draw.circle(screen, (50, 150, 70), (x + 15, 592), 16)

def draw_outdoor_base(ox, w):
    pygame.draw.rect(screen, SKY, (ox, 0, w, HEIGHT))
    pygame.draw.circle(screen, YELLOW, (int(ox + w * 0.75), 90), 42)
    for cx, cy in clouds:
        draw_cloud(cx, cy)
    pygame.draw.rect(screen, (110, 200, 110), (ox, 595, w, 60))

def draw_picket_fence(ox, w):
    for x in range(ox, ox + w, 40):
        if vis(x, 20):
            pygame.draw.rect(screen, (245, 245, 235), (x, 622, 8, 28))
            pygame.draw.polygon(screen, (245, 245, 235),
                                [(x, 622), (x + 8, 622), (x + 4, 616)])
    pygame.draw.rect(screen, (225, 225, 215), (ox, 630, w, 4))
    pygame.draw.rect(screen, (225, 225, 215), (ox, 642, w, 4))

def draw_ground(ox, w, top, body, line=None, dash=None):
    """Foreground strip: grass edge, then a coloured surface."""
    pygame.draw.rect(screen, GREEN, (ox, 650, w, 12))
    pygame.draw.rect(screen, body, (ox, 662, w, 38))
    if line:
        pygame.draw.rect(screen, line, (ox, 662, w, 3))
    if dash:
        for x in range(ox, ox + w, 60):
            if vis(x, 40):
                pygame.draw.rect(screen, dash, (x, 682, 34, 4))

# ---- classroom (the chase starts here)
def draw_seg_classroom(ox):
    w = CLASS_W
    pygame.draw.rect(screen, (235, 220, 180), (ox, 0, w, HEIGHT))
    pygame.draw.rect(screen, (170, 120, 70), (ox, 600, w, 100))
    pygame.draw.rect(screen, (120, 80, 45), (ox, 595, w, 8))
    for x in range(ox, ox + w, 60):
        if vis(x, 80):
            pygame.draw.line(screen, (150, 105, 60), (x, 603), (x - 30, 700), 2)

    # two blackboards
    for bx, lines in ((70, ("CHAPTER 5", "Exercise 2")),
                      (650, ("DID YOU DO", "YOUR HOMEWORK?"))):
        if vis(ox + bx, 300):
            pygame.draw.rect(screen, (110, 75, 40), (ox + bx, 70, 280, 160), border_radius=6)
            pygame.draw.rect(screen, (40, 90, 65), (ox + bx + 8, 78, 264, 144), border_radius=4)
            draw_text_center(lines[0], small_font, WHITE, ox + bx + 140, 130)
            draw_text_center(lines[1], small_font, (215, 215, 215), ox + bx + 140, 170)

    # windows and clock
    for wx in (400, 520):
        if vis(ox + wx, 100):
            pygame.draw.rect(screen, (240, 240, 240), (ox + wx - 4, 86, 100, 138))
            pygame.draw.rect(screen, (175, 225, 250), (ox + wx, 90, 92, 130))
            pygame.draw.line(screen, (240, 240, 240), (ox + wx + 46, 90), (ox + wx + 46, 220), 3)
            pygame.draw.line(screen, (240, 240, 240), (ox + wx, 155), (ox + wx + 92, 155), 3)
    if vis(ox + 470, 40):
        pygame.draw.circle(screen, WHITE, (ox + 470, 46), 22)
        pygame.draw.circle(screen, BLACK, (ox + 470, 46), 22, 3)
        pygame.draw.line(screen, BLACK, (ox + 470, 46), (ox + 470, 30), 3)
        pygame.draw.line(screen, BLACK, (ox + 470, 46), (ox + 482, 52), 3)

    # students at their desks
    for i, sx in enumerate((110, 260, 410, 560, 710, 840)):
        if vis(ox + sx, 60):
            draw_student(ox + sx, 545, STUDENT_SHIRTS[i % len(STUDENT_SHIRTS)])
            draw_desk(ox + sx, 590, 80)

    # exit door at the far end
    if vis(ox + 950, 80):
        pygame.draw.rect(screen, (230, 230, 225), (ox + 912, 322, 82, 278))
        pygame.draw.rect(screen, (120, 80, 50), (ox + 920, 330, 66, 270))
        pygame.draw.circle(screen, YELLOW, (ox + 974, 470), 5)
        pygame.draw.rect(screen, (30, 150, 70), (ox + 927, 290, 52, 24), border_radius=4)
        draw_text_center("EXIT", tag_font, WHITE, ox + 953, 302)

# ---- school building
def draw_school_main(ox):
    BRICK = (205, 100, 85)
    ROOF = (110, 70, 65)
    WIN = (175, 225, 250)
    PALE = (240, 240, 240)

    pygame.draw.rect(screen, ROOF, (ox + 30, 452, 280, 20))
    pygame.draw.rect(screen, BRICK, (ox + 40, 472, 260, 178))
    pygame.draw.rect(screen, (40, 80, 160), (ox + 50, 421, 240, 30), border_radius=4)
    draw_text_center(COLLEGE_NAME, tag_font, WHITE, ox + 170, 436)

    for row_y in (490, 545):
        for wx in (60, 110, 210, 250):
            pygame.draw.rect(screen, PALE, (ox + wx - 2, row_y - 2, 36, 36))
            pygame.draw.rect(screen, WIN, (ox + wx, row_y, 32, 32))
            pygame.draw.line(screen, PALE, (ox + wx + 16, row_y), (ox + wx + 16, row_y + 32), 2)

    pygame.draw.circle(screen, WHITE, (ox + 176, 510), 15)
    pygame.draw.circle(screen, BLACK, (ox + 176, 510), 15, 2)
    pygame.draw.line(screen, BLACK, (ox + 176, 510), (ox + 176, 500), 2)
    pygame.draw.line(screen, BLACK, (ox + 176, 510), (ox + 183, 513), 2)

    pygame.draw.rect(screen, (120, 80, 50), (ox + 156, 595, 40, 55))
    pygame.draw.rect(screen, (150, 150, 150), (ox + 150, 645, 52, 5))

    pygame.draw.line(screen, (150, 150, 150), (ox + 292, 452), (ox + 292, 390), 3)
    pygame.draw.rect(screen, (255, 153, 51), (ox + 294, 391, 26, 8))
    pygame.draw.rect(screen, (250, 250, 250), (ox + 294, 399, 26, 8))
    pygame.draw.rect(screen, (19, 136, 8), (ox + 294, 407, 26, 8))
    pygame.draw.circle(screen, (30, 40, 140), (ox + 307, 403), 2)

def draw_seg_school(ox):
    w = SEG_W
    draw_outdoor_base(ox, w)
    for tx in (110, 1010, 1140):
        if vis(ox + tx, 50):
            draw_tree(ox + tx)
    if vis(ox + 480, 200):
        draw_school_main(ox + 300)
    # library wing
    lx = ox + 740
    if vis(lx, 220):
        pygame.draw.rect(screen, (110, 70, 65), (lx - 8, 508, 216, 14))
        pygame.draw.rect(screen, (225, 170, 90), (lx, 522, 200, 128))
        pygame.draw.rect(screen, (60, 120, 80), (lx + 50, 482, 100, 26), border_radius=4)
        draw_text_center("LIBRARY", tag_font, WHITE, lx + 100, 495)
        for wx in (20, 80, 140):
            pygame.draw.rect(screen, (240, 240, 240), (lx + wx - 2, 540, 44, 44))
            pygame.draw.rect(screen, (175, 225, 250), (lx + wx, 542, 40, 40))
        pygame.draw.rect(screen, (120, 80, 50), (lx + 80, 600, 40, 50))
    draw_picket_fence(ox, w)
    draw_ground(ox, w, 650, (200, 110, 85), WHITE, WHITE)

# ---- basketball court
def draw_hoop(x, d):
    pygame.draw.rect(screen, (90, 90, 90), (x - 4, 545, 8, 105))
    pygame.draw.rect(screen, WHITE, (x - 5 + d * 6, 515, 10, 56))
    pygame.draw.rect(screen, RED, (x - 5 + d * 6, 515, 10, 56), 2)
    pygame.draw.line(screen, ORANGE, (x + d * 10, 556), (x + d * 36, 556), 4)
    for k in range(5):
        pygame.draw.line(screen, WHITE, (x + d * (12 + k * 6), 558),
                         (x + d * (17 + k * 4), 582), 1)
    pygame.draw.line(screen, WHITE, (x + d * 15, 570), (x + d * 32, 570), 1)

def draw_seg_court(ox):
    w = SEG_W
    draw_outdoor_base(ox, w)
    # chain-link fence along the back
    for x in range(ox - 90, ox + w, 18):
        if vis(x, 110):
            pygame.draw.line(screen, (150, 150, 160), (x, 565), (x + 85, 650), 1)
            pygame.draw.line(screen, (150, 150, 160), (x + 85, 565), (x, 650), 1)
    pygame.draw.rect(screen, (110, 110, 120), (ox, 560, w, 5))
    for px in range(ox, ox + w + 1, 150):
        if vis(px, 20):
            pygame.draw.rect(screen, (110, 110, 120), (px, 560, 6, 90))
    # bleachers and banner
    bx = ox + 520
    if vis(bx, 260):
        pygame.draw.rect(screen, (80, 80, 90), (bx + 8, 484, 4, 30))
        pygame.draw.rect(screen, (80, 80, 90), (bx + 268, 484, 4, 30))
        pygame.draw.rect(screen, (200, 50, 60), (bx, 488, 280, 36), border_radius=4)
        draw_text_center("SCHOOL CHAMPS", small_font, WHITE, bx + 140, 506)
        for i, (inset, y) in enumerate(((0, 632), (22, 610), (44, 588))):
            pygame.draw.rect(screen, (150, 150, 165), (bx + inset, y, 240 - inset, 10))
            pygame.draw.rect(screen, (110, 110, 125), (bx + inset + 10, y + 10, 6, 640 - y - 10))
            pygame.draw.rect(screen, (110, 110, 125), (bx + 228 - inset, y + 10, 6, 640 - y - 10))
    draw_hoop(ox + 200, 1)
    draw_hoop(ox + 1000, -1)
    if vis(ox + 330, 20):
        pygame.draw.circle(screen, (230, 120, 40), (ox + 330, 640), 10)
        pygame.draw.line(screen, (60, 30, 10), (ox + 320, 640), (ox + 340, 640), 1)
        pygame.draw.line(screen, (60, 30, 10), (ox + 330, 630), (ox + 330, 650), 1)
    draw_ground(ox, w, 650, (205, 130, 70), WHITE, None)
    pygame.draw.rect(screen, WHITE, (ox, 676, w, 3))

# ---- playground
def draw_seg_playground(ox):
    w = SEG_W
    draw_outdoor_base(ox, w)
    for tx in (80, 1130):
        if vis(ox + tx, 50):
            draw_tree(ox + tx)
    pygame.draw.rect(screen, (60, 150, 80), (ox, 628, w, 22), border_radius=10)

    # swing set
    sx = ox + 300
    if vis(sx, 120):
        sway = math.sin(bg_scroll * 0.05) * 14
        for ax in (sx - 70, sx + 70):
            pygame.draw.line(screen, (200, 60, 60), (ax, 540), (ax - 28, 650), 6)
            pygame.draw.line(screen, (200, 60, 60), (ax, 540), (ax + 28, 650), 6)
        pygame.draw.line(screen, (200, 60, 60), (sx - 70, 540), (sx + 70, 540), 7)
        for cx in (sx - 25, sx + 25):
            seat_x = cx + sway
            pygame.draw.line(screen, (90, 90, 90), (cx, 540), (seat_x, 612), 2)
            pygame.draw.rect(screen, (240, 190, 60), (seat_x - 14, 612, 28, 7), border_radius=3)

    # slide
    lx = ox + 700
    if vis(lx, 180):
        pygame.draw.rect(screen, (60, 120, 200), (lx, 560, 44, 90))
        pygame.draw.rect(screen, (230, 70, 70), (lx - 4, 552, 52, 10))
        for ry in range(570, 650, 16):
            pygame.draw.line(screen, (240, 240, 240), (lx - 20, ry), (lx, ry), 3)
        pygame.draw.line(screen, (240, 240, 240), (lx - 20, 562), (lx - 20, 650), 3)
        pygame.draw.line(screen, (250, 200, 60), (lx + 44, 560), (lx + 160, 646), 14)
        pygame.draw.line(screen, (230, 70, 70), (lx + 44, 552), (lx + 160, 638), 3)

    # see-saw
    sx2 = ox + 1000
    if vis(sx2, 120):
        tilt = math.sin(bg_scroll * 0.04) * 16
        pygame.draw.line(screen, (150, 100, 55), (sx2 - 80, 628 - tilt), (sx2 + 80, 628 + tilt), 10)
        pygame.draw.polygon(screen, (90, 90, 100), [(sx2 - 16, 650), (sx2 + 16, 650), (sx2, 626)])
        pygame.draw.circle(screen, (230, 70, 70), (int(sx2 - 80), int(628 - tilt)), 7)
        pygame.draw.circle(screen, (230, 70, 70), (int(sx2 + 80), int(628 + tilt)), 7)
    draw_ground(ox, w, 650, (235, 205, 135), None, None)
    for x in range(ox, ox + w, 45):
        if vis(x, 20):
            pygame.draw.circle(screen, (215, 185, 115), (x + 10, 680), 4)
            pygame.draw.circle(screen, (215, 185, 115), (x + 30, 690), 3)

SEGMENT_DRAWERS = {
    "classroom": draw_seg_classroom,
    "school": draw_seg_school,
    "court": draw_seg_court,
    "playground": draw_seg_playground,
}

def draw_school_background():
    cam = bg_scroll
    segs = []
    if cam < CLASS_W:
        segs.append(("classroom", 0, CLASS_W))
    if cam + WIDTH > CLASS_W:
        k0 = max(0, (cam - CLASS_W) // SEG_W)
        k1 = (cam + WIDTH - CLASS_W) // SEG_W
        for k in range(k0, k1 + 1):
            segs.append((OUTDOOR[k % len(OUTDOOR)], CLASS_W + k * SEG_W, SEG_W))

    screen.fill(SKY)
    for name, start, w in segs:
        ox = start - cam
        clip = pygame.Rect(ox, 0, w, HEIGHT).clip(screen.get_rect())
        if clip.width <= 0:
            continue
        screen.set_clip(clip)
        SEGMENT_DRAWERS[name](ox)
    screen.set_clip(None)

# BIRD
def draw_bird(bx=None, by=None, tag=False):
    x = int(bird_x if bx is None else bx)
    y = int(bird_y if by is None else by)

    pygame.draw.circle(screen, YELLOW, (x, y), 19)

    wing_y = y + int(
        math.sin(pygame.time.get_ticks()/100)*3
    )

    pygame.draw.ellipse(
        screen, ORANGE,
        (x-13, wing_y, 19, 12)
    )

    pygame.draw.circle(screen, WHITE, (x+8, y-8), 7)
    pygame.draw.circle(screen, BLACK, (x+10, y-8), 3)

    pygame.draw.polygon(
        screen, ORANGE,
        [(x+17, y-2), (x+30, y+3), (x+17, y+9)]
    )

    if tag:
        draw_text_center(player_name.upper(), tag_font, WHITE, x, y - 33)

# ---------------------------------------------------------------- PEOPLE
def draw_student(x, y, shirt=(90, 130, 200), scared=False):
    x, y = int(x), int(y)
    pygame.draw.rect(screen, shirt, (x-20, y+16, 40, 55), border_radius=8)
    pygame.draw.circle(screen, SKIN, (x, y), 17)
    pygame.draw.ellipse(screen, (30, 25, 25), (x-18, y-21, 36, 17))

    if scared:
        for ex in (x-6, x+6):
            pygame.draw.circle(screen, WHITE, (ex, y-1), 5)
            pygame.draw.circle(screen, (20, 20, 20), (ex, y-1), 2)
        pygame.draw.line(screen, (30, 25, 25), (x-11, y-9), (x-2, y-11), 2)
        pygame.draw.line(screen, (30, 25, 25), (x+2, y-11), (x+11, y-9), 2)
        pygame.draw.ellipse(screen, (120, 40, 40), (x-5, y+6, 10, 9))
    else:
        pygame.draw.circle(screen, (20, 20, 20), (x-6, y-1), 2)
        pygame.draw.circle(screen, (20, 20, 20), (x+6, y-1), 2)
        pygame.draw.line(screen, (120, 40, 40), (x-4, y+8), (x+4, y+8), 2)

def draw_mam(x, y, scale=1.0, target=None, shout=False):
    """x, y = centre of the head. Facing right.
    target = (x, y) point her arm reaches towards, or None for arm down."""
    s = scale
    x, y = int(x), int(y)

    def P(dx, dy):
        return (int(x + dx * s), int(y + dy * s))

    # shoes
    pygame.draw.rect(screen, (60, 40, 30), (*P(-14, 112), int(11*s), int(10*s)))
    pygame.draw.rect(screen, (60, 40, 30), (*P(4, 112), int(11*s), int(10*s)))
    # saree
    pygame.draw.polygon(
        screen, (190, 50, 95),
        [P(-18, 18), P(18, 18), P(28, 114), P(-28, 114)]
    )
    pygame.draw.polygon(
        screen, (240, 200, 70),
        [P(-4, 18), P(8, 18), P(14, 114), P(2, 114)]
    )
    # arm
    shoulder = P(14, 30)
    if target is not None:
        reach = 52 * s
        dx = target[0] - shoulder[0]
        dy = target[1] - shoulder[1]
        dist = math.hypot(dx, dy) or 1.0
        k = min(dist, reach) / dist
        hand = (int(shoulder[0] + dx * k), int(shoulder[1] + dy * k))
        ang = math.atan2(dy, dx)
        pygame.draw.line(screen, SKIN, shoulder, hand, max(3, int(8*s)))
        pygame.draw.circle(screen, SKIN, hand, int(7*s))
        for a in (-0.5, 0.5):
            tip = (int(hand[0] + math.cos(ang + a) * 11 * s),
                   int(hand[1] + math.sin(ang + a) * 11 * s))
            pygame.draw.line(screen, SKIN, hand, tip, max(2, int(4*s)))
    else:
        hand = P(20, 80)
        pygame.draw.line(screen, SKIN, shoulder, hand, max(3, int(8*s)))
        pygame.draw.circle(screen, SKIN, hand, int(6*s))
    # hair, bun, face
    pygame.draw.circle(screen, (30, 20, 20), P(-3, -4), int(19*s))
    pygame.draw.circle(screen, (30, 20, 20), P(-15, -13), int(9*s))
    pygame.draw.circle(screen, SKIN, P(1, 1), int(16*s))
    # glasses
    pygame.draw.circle(screen, (40, 40, 40), P(5, -2), int(5*s), 2)
    pygame.draw.circle(screen, (40, 40, 40), P(14, -2), int(5*s), 2)
    pygame.draw.circle(screen, (20, 20, 20), P(6, -2), max(1, int(2*s)))
    pygame.draw.circle(screen, (20, 20, 20), P(15, -2), max(1, int(2*s)))
    # angry brows and mouth
    pygame.draw.line(screen, (30, 20, 20), P(0, -10), P(9, -7), max(2, int(3*s)))
    pygame.draw.line(screen, (30, 20, 20), P(19, -10), P(10, -7), max(2, int(3*s)))
    if shout:
        pygame.draw.ellipse(screen, (110, 20, 30), (*P(5, 5), int(13*s), int(15*s)))
    else:
        pygame.draw.line(screen, (150, 40, 40), P(6, 11), P(15, 9), max(2, int(2*s)))
    # bindi
    pygame.draw.circle(screen, RED, P(10, -9), max(1, int(1.5*s)))

# ---------------------------------------------------------------- CLASSROOM
STUDENT_SHIRTS = [(200, 110, 90), (110, 170, 120), (170, 120, 190),
                  (220, 180, 80), (100, 160, 200)]
VEER_SHIRT = (60, 110, 230)
VEER_DESK_X = 330
VEER_DESK_Y = 480

def draw_desk(cx, top, width=90, label=None):
    pygame.draw.rect(screen, (150, 100, 55), (cx - width//2, top, width, 26), border_radius=4)
    pygame.draw.rect(screen, (110, 70, 35), (cx - width//2, top + 22, width, 6), border_radius=2)
    pygame.draw.rect(screen, (100, 65, 35), (cx - width//2 + 6, top + 28, 6, 22))
    pygame.draw.rect(screen, (100, 65, 35), (cx + width//2 - 12, top + 28, 6, 22))
    if label:
        draw_text_center(label, tag_font, (255, 240, 200), cx, top + 12)

def draw_classroom(board_lines=None):
    """board_lines: list of (text, font, color, y) written on the blackboard."""
    screen.fill((235, 220, 180))
    pygame.draw.rect(screen, (170, 120, 70), (0, 360, WIDTH, 340))
    pygame.draw.rect(screen, (120, 80, 45), (0, 355, WIDTH, 8))
    for x in range(0, WIDTH, 60):
        pygame.draw.line(screen, (150, 105, 60), (x, 363), (x - 40, 700), 2)

    # blackboard
    pygame.draw.rect(screen, (110, 75, 40), (50, 40, 400, 200), border_radius=6)
    pygame.draw.rect(screen, (40, 90, 65), (60, 50, 380, 180), border_radius=4)
    for text, fnt, color, y in (board_lines or []):
        draw_text_center(text, fnt, color, 250, y)

    # classmates in the back row
    for i, sx in enumerate((70, 175, 280, 385, 465)):
        draw_student(sx, 300, STUDENT_SHIRTS[i % len(STUDENT_SHIRTS)])
        draw_desk(sx, 332, 80)

def make_vignette():
    small = pygame.Surface((50, 70), pygame.SRCALPHA)
    for x in range(50):
        for y in range(70):
            d = math.hypot((x - 24.5) / 25, (y - 34.5) / 35)
            a = max(0.0, min(1.0, (d - 0.35) / 0.9))
            small.set_at((x, y), (70, 0, 10, int(230 * a * a)))
    return pygame.transform.smoothscale(small, (WIDTH, HEIGHT))

vignette = make_vignette()

def draw_shout(age):
    """Jagged comic shout bubble with 'AHHHHH!!!' coming out of mam's mouth."""
    scale = min(1.0, 0.55 + age * 0.08)
    cx, cy = 265, 352
    pts = []
    n = 16
    for i in range(n * 2):
        ang = math.pi * i / n
        rr = 1.0 if i % 2 == 0 else 0.72
        wob = 1 + 0.05 * math.sin(age * 1.7 + i)
        pts.append((cx + math.cos(ang) * 150 * rr * scale * wob,
                    cy + math.sin(ang) * 62 * rr * scale * wob))
    pygame.draw.polygon(screen, WHITE, pts)
    pygame.draw.polygon(screen, (20, 20, 20), pts, 4)
    word = "AHHHHH!!!"
    shake = (random.randint(-2, 2), random.randint(-2, 2))
    face = burst_font.render(word, True, (215, 30, 30))
    edge = burst_font.render(word, True, (20, 20, 20))
    size = (max(1, int(face.get_width() * 0.85 * scale)), max(1, int(face.get_height() * 0.85 * scale)))
    face = pygame.transform.smoothscale(face, size)
    edge = pygame.transform.smoothscale(edge, size)
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        screen.blit(edge, edge.get_rect(center=(cx + dx + shake[0], cy + dy + shake[1])))
    screen.blit(face, face.get_rect(center=(cx + shake[0], cy + shake[1])))
    # shout lines coming from her mouth
    for a in (-0.5, -0.25, 0.0, 0.25):
        x0 = 168 + math.cos(a) * 6
        y0 = 446 + math.sin(a) * 6 + 8
        L = 22 + (age % 6) * 3
        pygame.draw.line(screen, (255, 240, 200), (x0, y0),
                         (x0 + math.cos(a - 0.6) * L, y0 + math.sin(a - 0.6) * L), 3)

def draw_intro(t):
    draw_classroom([
        ("HOMEWORK CHECK", font, WHITE, 105),
        ("Chapter 5 - Exercise 2", small_font, (215, 215, 215), 155),
    ])

    scared = t >= 110
    shake = int(math.sin(t * 1.8) * 4) if scared else 0
    vx = VEER_DESK_X + shake

    draw_student(vx, VEER_DESK_Y, VEER_SHIRT, scared)
    draw_desk(VEER_DESK_X, 512, 120, player_name.upper())
    if scared:
        for i in range(2):
            dy = (t * 2 + i * 15) % 30
            pygame.draw.ellipse(screen, (120, 200, 255),
                                (vx + 18 + i * 8, 470 + dy, 7, 11))
        draw_text_center("!!", font, RED, vx, 428)

    shouting = t >= SHOUT_AT
    jx = random.randint(-3, 3) if shouting else 0
    draw_mam(130 + jx, 430, 1.3, None, shout=shouting)

    # dialogue
    if 40 <= t < 170:
        draw_bubble(f"{player_name}, where is your homework?", 250, 372, 140, 402)
    if 175 <= t < SHOUT_AT:
        draw_bubble(f"Uh... {TEACHER_CALL}... I...", 340, 405, VEER_DESK_X, 458)
    if shouting:
        draw_shout(t - SHOUT_AT)

    # sounds, each fires once
    if t == 15:
        play(s_tension)
    if t == 40:
        play(v_mam_ask)
        play_fahh()       # Fahh sfx in the background
    if t == 110:
        play(s_gulp)
    if t == 175:
        play(v_veer_scared)
    if t == SHOUT_AT:
        play(s_shout)

    # tension: slow zoom on Veer, red vignette, small camera shake
    p = max(0.0, min(1.0, (t - 20) / 230.0))
    if p > 0:
        z = 1.0 + 0.4 * p
        vw, vh = int(WIDTH / z), int(HEIGHT / z)
        fx, fy = 250 + 80 * p, 350 + 120 * p
        if shouting:   # swing the camera over to mam while she shouts
            q = min(1.0, (t - SHOUT_AT) / 12.0)
            fx, fy = fx * (1 - q) + 175 * q, fy * (1 - q) + 400 * q
        left = int(fx - vw / 2 + random.uniform(-2, 2) * p * (2 + (8 if shouting else 0)))
        top = int(fy - vh / 2 + random.uniform(-2, 2) * p * (2 + (8 if shouting else 0)))
        left = max(0, min(WIDTH - vw, left))
        top = max(0, min(HEIGHT - vh, top))
        snap = screen.copy()
        pygame.transform.smoothscale(
            snap.subsurface(pygame.Rect(left, top, vw, vh)), (WIDTH, HEIGHT), screen
        )
        vignette.set_alpha(int(255 * p))
        screen.blit(vignette, (0, 0))

    draw_text_center("TAP = skip", tag_font, (110, 80, 50), 440, 685)

# ---------------------------------------------------------------- CARTOON PUNCHING
PUNCH_WORDS = ["POW!", "BAM!", "WHAM!", "BOOM!", "SMACK!", "THWACK!", "BIFF!", "KAPOW!"]

def draw_star(x, y, r, rot, color=(255, 225, 60)):
    pts = []
    for i in range(10):
        ang = rot + math.pi * i / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((x + math.cos(ang) * rr, y + math.sin(ang) * rr))
    pygame.draw.polygon(screen, color, pts)
    pygame.draw.polygon(screen, (200, 120, 20), pts, 2)

def draw_fight_cloud(t, pulse):
    """The classic cartoon dust cloud with fists, a shoe and feathers poking out."""
    shake = 2 + pulse * 1.3
    cx = 250 + random.uniform(-shake, shake)
    cy = 345 + random.uniform(-shake, shake)
    grow = 1.0 + pulse * 0.015

    # things poking out from behind the cloud: a shoe and a tail feather
    a2 = t * 0.21 + 2.0
    r2 = (112 + 14 * math.sin(t * 0.5)) * grow
    pygame.draw.ellipse(screen, (110, 70, 40),
                        (cx + math.cos(a2) * r2 - 20, cy + math.sin(a2) * r2 * 0.8 - 11, 40, 22))
    a3 = t * 0.17 + 4.2
    r3 = (118 + 12 * math.sin(t * 0.6 + 1)) * grow
    pygame.draw.ellipse(screen, YELLOW,
                        (cx + math.cos(a3) * r3 - 8, cy + math.sin(a3) * r3 * 0.8 - 18, 16, 36))

    # the cloud itself, drawn twice: outline first, then the fill
    puffs = []
    for i in range(16):
        a = i * math.tau / 16 + t * 0.12
        r = (72 + 16 * math.sin(t * 0.3 + i * 1.7)) * grow
        size = (38 + 8 * math.sin(t * 0.4 + i)) * grow
        puffs.append((cx + math.cos(a) * r, cy + math.sin(a) * r * 0.8, size, i))
    for x, y, size, i in puffs:
        pygame.draw.circle(screen, (150, 150, 168), (int(x), int(y)), int(size + 4))
    pygame.draw.circle(screen, (150, 150, 168), (int(cx), int(cy)), int(78 * grow + 4))
    for x, y, size, i in puffs:
        pygame.draw.circle(screen, (238, 238, 245) if i % 2 == 0 else (214, 214, 228),
                           (int(x), int(y)), int(size))
    pygame.draw.circle(screen, (240, 240, 246), (int(cx), int(cy)), int(78 * grow))

    # mam's fist swinging out of the cloud (saree sleeve + hand)
    a1 = t * 0.28
    reach = (122 + 34 * abs(math.sin(t * 0.55))) * grow
    sx, sy = cx + math.cos(a1) * 55, cy + math.sin(a1) * 45
    hx, hy = cx + math.cos(a1) * reach, cy + math.sin(a1) * reach * 0.82
    pygame.draw.line(screen, (190, 50, 95), (sx, sy), (hx, hy), 20)
    pygame.draw.circle(screen, SKIN, (int(hx), int(hy)), 16)
    pygame.draw.circle(screen, (200, 150, 110), (int(hx), int(hy)), 14, 2)
    # a second fist on the opposite side
    a4 = a1 + math.pi + 0.6
    reach4 = (122 + 34 * abs(math.cos(t * 0.5))) * grow
    sx, sy = cx + math.cos(a4) * 55, cy + math.sin(a4) * 45
    hx, hy = cx + math.cos(a4) * reach4, cy + math.sin(a4) * reach4 * 0.82
    pygame.draw.line(screen, (190, 50, 95), (sx, sy), (hx, hy), 20)
    pygame.draw.circle(screen, SKIN, (int(hx), int(hy)), 16)
    pygame.draw.circle(screen, (200, 150, 110), (int(hx), int(hy)), 14, 2)

    # little stars circling around
    for i in range(6):
        a = t * 0.09 + i * math.tau / 6
        draw_star(cx + math.cos(a) * 175, cy + math.sin(a) * 140, 11, t * 0.15 + i)

def add_burst():
    burst_jit = [random.uniform(0.82, 1.18) for _ in range(24)]
    bursts.append({
        "word": random.choice(PUNCH_WORDS),
        "x": random.randint(110, 390),
        "y": random.randint(170, 520),
        "rot": random.uniform(-18, 18),
        "age": 0,
        "jit": burst_jit,
    })

def draw_bursts():
    LIFE = 24
    for b in bursts[:]:
        b["age"] += 1
        age = b["age"]
        if age > LIFE:
            bursts.remove(b)
            continue
        if age < 6:
            scale = 0.4 + 0.12 * age
        elif age > LIFE - 5:
            scale = max(0.2, (LIFE - age) / 5.0)
        else:
            scale = 1.0
        n = 12
        pts = []
        for i in range(n * 2):
            ang = math.pi * i / n + math.radians(b["rot"])
            r = (78 if i % 2 == 0 else 46) * b["jit"][i] * scale
            pts.append((b["x"] + math.cos(ang) * r, b["y"] + math.sin(ang) * r))
        pygame.draw.polygon(screen, (255, 225, 60), pts)
        pygame.draw.polygon(screen, (230, 40, 40), pts, 5)
        word = b["word"]
        outline = burst_font.render(word, True, (20, 20, 20))
        face = burst_font.render(word, True, (230, 40, 40))
        size = (max(1, int(face.get_width() * scale * 0.9)), max(1, int(face.get_height() * scale * 0.9)))
        outline = pygame.transform.rotate(pygame.transform.smoothscale(outline, size), b["rot"])
        face = pygame.transform.rotate(pygame.transform.smoothscale(face, size), b["rot"])
        for ox_, oy_ in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            screen.blit(outline, outline.get_rect(center=(b["x"] + ox_, b["y"] + oy_)))
        screen.blit(face, face.get_rect(center=(b["x"], b["y"])))

# PIPES
def create_pipe():
    top = random.randint(100, 360)

    pipes.append({
        "x": WIDTH,
        "top": top,
        "passed": False
    })

def draw_pipes():
    for pipe in pipes:
        x = int(pipe["x"])
        top = pipe["top"]
        bottom = top + PIPE_GAP

        pygame.draw.rect(
            screen, GREEN, (x, 0, 65, top-20)
        )

        pygame.draw.rect(
            screen, DARK_GREEN,
            (x-5, top-20, 75, 20)
        )

        pygame.draw.rect(
            screen, GREEN,
            (x, bottom+20, 65, 650-bottom-20)
        )

        pygame.draw.rect(
            screen, DARK_GREEN,
            (x-5, bottom, 75, 20)
        )

        pygame.draw.rect(
            screen, (115, 230, 105),
            (x+10, 0, 8, max(0, top-20))
        )

        pygame.draw.rect(
            screen, (115, 230, 105),
            (x+10, bottom+20, 8,
             max(0, 630-bottom-20))
        )

def update_pipes():
    global score, best_score

    for pipe in pipes:
        pipe["x"] -= PIPE_SPEED

        if not pipe["passed"] and pipe["x"] + 65 < bird_x:
            pipe["passed"] = True
            score += 1

            if score > best_score:
                best_score = score
                save_data()

    pipes[:] = [p for p in pipes if p["x"] > -80]

# COLLISION
def collision():
    if bird_y - 16 < 0 or bird_y + 16 > 650:
        return True

    bird_rect = pygame.Rect(
        bird_x-15, bird_y-15, 30, 30
    )

    for pipe in pipes:
        x = int(pipe["x"])
        top = pipe["top"]
        bottom = top + PIPE_GAP

        obstacles = [
            pygame.Rect(x, 0, 65, top-20),
            pygame.Rect(x-5, top-20, 75, 20),
            pygame.Rect(x, bottom+20, 65, 650-bottom-20),
            pygame.Rect(x-5, bottom, 75, 20)
        ]

        if any(bird_rect.colliderect(r) for r in obstacles):
            return True

    return False

# STATE CHANGES
def go_menu():
    global state, paused
    state = "menu"
    paused = False
    stop_story_audio()
    if not current_bgm or current_bgm[0] is not bgm_menu:
        bgm_play(bgm_menu, 0.12)

name_fresh = True   # first key you tap replaces the old name

def go_name():
    global state, name_text, name_fresh
    state = "name"
    name_text = player_name
    name_fresh = True

def confirm_name():
    global state, loading_t, player_name
    player_name = name_text.strip() or DEFAULT_NAME
    save_data()
    state = "loading"
    loading_t = 0

def start_intro():
    global state, intro_t, paused
    state = "intro"
    intro_t = 0
    paused = False
    bgm_stop()

def reset_game(from_intro=False):
    global bird_y, bird_velocity, pipes
    global score, frame, state, paused
    global mam_x, mam_y, flash, bg_scroll

    stop_story_audio()
    bird_y = 320
    bird_velocity = 0
    pipes = []
    score = 0
    frame = 0
    paused = False
    mam_x = MAM_CHASE_X
    mam_y = bird_y - 30
    bg_scroll = 0
    state = "playing"
    bgm_play(bgm_chase, 0.14)
    if from_intro:
        flash = 10
        play(s_cut)

def start_caught():
    global state, caught_t
    state = "caught"
    caught_t = 0
    bgm_stop()
    play(s_hit)

def start_blackout():
    global state, black_t, black_hits, bursts, hit_pulse
    state = "blackout"
    black_t = 0
    bursts = []
    hit_pulse = 0
    # a punch every 0.18 - 0.25 s for 3 seconds
    black_hits = []
    t = 15
    while t < 195:
        black_hits.append(t)
        t += random.randint(11, 15)

def clamp_mam_target(y, limit):
    return max(30, min(limit, y))

# MAIN MENU
def draw_menu():
    draw_classroom([
        ("FLAPPY BIRD", title_font, WHITE, 105),
        ("SCHOOL EDITION", font, YELLOW, 168),
    ])
    pygame.draw.line(screen, (215, 215, 215), (120, 138), (380, 138), 2)

    draw_mam(70, 440, 1.2, None)

    draw_button(play_button, "PLAY")

    draw_text_center(
        f"MAX SCORE: {best_score}",
        font, WHITE, 250, 510
    )

    bob = math.sin(pygame.time.get_ticks() / 250) * 12
    draw_bird(400, 470 + bob)

    draw_text_center(f"Made by {CREATOR}", small_font, (255, 240, 200), 250, 675)

# NAME ENTRY (on-screen keyboard, see draw_keyboard)
def draw_name_screen():
    draw_classroom([
        ("WRITE YOUR NAME", font, WHITE, 105),
        ("(you are the one who forgot the homework)", tag_font, (215, 215, 215), 160),
    ])

    box = pygame.Rect(100, 330, 300, 56)
    pygame.draw.rect(screen, WHITE, box, border_radius=14)
    pygame.draw.rect(screen, DARK_GREEN, box, 4, border_radius=14)
    cursor = "|" if (pygame.time.get_ticks() // 450) % 2 == 0 else ""
    draw_text_center(name_text + cursor, font, BLACK, box.centerx, box.centery)

    draw_text_center("Tap the keys, then press START", small_font, (255, 240, 200), 250, 412)
    draw_keyboard()

# PAUSE MENU
def draw_pause_menu():
    overlay = pygame.Surface(
        (WIDTH, HEIGHT), pygame.SRCALPHA
    )
    overlay.fill((20, 30, 45, 175))
    screen.blit(overlay, (0, 0))

    draw_text_center(
        "PAUSED", title_font, YELLOW, 250, 245
    )

    draw_button(resume_button, "RESUME")
    draw_button(pause_home_button, "MAIN MENU", ORANGE)

    draw_text_center(
        f"MAX SCORE: {best_score}",
        small_font, WHITE, 250, 520
    )

# GAME OVER (shown on a black screen after the punches)
def draw_game_over():
    screen.fill((0, 0, 0))

    draw_text_center(
        "GAME OVER", title_font, RED, 250, 240
    )

    draw_text_center(
        f"SCORE: {score}", font, WHITE, 250, 320
    )

    draw_text_center(
        f"MAX SCORE: {best_score}",
        font, YELLOW, 250, 365
    )

    draw_button(restart_button, "PLAY AGAIN")
    draw_button(gameover_home_button, "MAIN MENU", ORANGE)

# ---------------------------------------------------------------- TOUCH CONTROLS
BG_EVENTS = tuple(getattr(pygame, n) for n in ("APP_WILLENTERBACKGROUND", "APP_DIDENTERBACKGROUND")
                  if hasattr(pygame, n))
FG_EVENTS = tuple(getattr(pygame, n) for n in ("APP_DIDENTERFOREGROUND", "APP_WILLENTERFOREGROUND")
                  if hasattr(pygame, n))

mute_button = pygame.Rect(10, 10, 74, 36)
pause_button = pygame.Rect(WIDTH - 58, 10, 48, 36)

KEY_W, KEY_H, KEY_GAP = 46, 48, 4
KEYS = []

def _build_keys():
    for letters, y in (("QWERTYUIOP", 440), ("ASDFGHJKL", 494)):
        total = len(letters) * KEY_W + (len(letters) - 1) * KEY_GAP
        x = (WIDTH - total) // 2
        for ch in letters:
            KEYS.append((pygame.Rect(x, y, KEY_W, KEY_H), ch))
            x += KEY_W + KEY_GAP
    total = 7 * KEY_W + 6 * KEY_GAP + KEY_GAP + 92
    x = (WIDTH - total) // 2
    for ch in "ZXCVBNM":
        KEYS.append((pygame.Rect(x, 548, KEY_W, KEY_H), ch))
        x += KEY_W + KEY_GAP
    KEYS.append((pygame.Rect(x, 548, 92, KEY_H), "BACK"))
    KEYS.append((pygame.Rect(29, 602, 250, KEY_H), "SPACE"))
    KEYS.append((start_button, "START"))

_build_keys()

def keyboard_hit(pos):
    for rect, label in KEYS:
        if rect.inflate(KEY_GAP, KEY_GAP).collidepoint(pos):
            return label
    return None

def draw_keyboard():
    for rect, label in KEYS:
        if label == "START":
            col, txt, tc = GREEN, "START", WHITE
        elif label == "BACK":
            col, txt, tc = ORANGE, "DEL", WHITE
        elif label == "SPACE":
            col, txt, tc = (235, 235, 245), "SPACE", BLACK
        else:
            col, txt, tc = (245, 245, 250), label, BLACK
        pygame.draw.rect(screen, (60, 60, 80), rect.move(0, 3), border_radius=8)
        pygame.draw.rect(screen, col, rect, border_radius=8)
        draw_text_center(txt, font if len(txt) == 1 else small_font, tc, rect.centerx, rect.centery)

def add_name_char(ch):
    global name_text, name_fresh
    if name_fresh:
        name_text = ""
        name_fresh = False
    if len(name_text) >= 12:
        return
    if ch == " ":
        if name_text and not name_text.endswith(" "):
            name_text += " "
        return
    if not name_text or name_text.endswith(" "):
        name_text += ch.upper()
    else:
        name_text += ch.lower()

def draw_hud_buttons():
    pygame.draw.rect(screen, (30, 35, 55), mute_button, border_radius=10)
    pygame.draw.rect(screen, WHITE, mute_button, 2, border_radius=10)
    draw_text_center("MUTED" if muted else "SOUND", tag_font,
                     (255, 130, 130) if muted else WHITE, mute_button.centerx, mute_button.centery)
    if state == "playing" and not paused:
        pygame.draw.rect(screen, (30, 35, 55), pause_button, border_radius=10)
        pygame.draw.rect(screen, WHITE, pause_button, 2, border_radius=10)
        cx, cy = pause_button.center
        pygame.draw.rect(screen, WHITE, (cx - 8, cy - 9, 6, 18))
        pygame.draw.rect(screen, WHITE, (cx + 2, cy - 9, 6, 18))

def handle_tap(pos):
    global bird_velocity, paused, name_text, name_fresh

    if mute_button.inflate(16, 16).collidepoint(pos):
        toggle_mute()
        return

    if state == "menu":
        if play_button.collidepoint(pos):
            go_name()

    elif state == "name":
        key = keyboard_hit(pos)
        if key == "START":
            confirm_name()
        elif key == "BACK":
            if name_fresh:
                name_text = ""
                name_fresh = False
            else:
                name_text = name_text[:-1]
        elif key == "SPACE":
            add_name_char(" ")
        elif key:
            add_name_char(key)

    elif state == "intro":
        reset_game(True)

    elif state == "playing":
        if paused:
            if resume_button.collidepoint(pos):
                paused = False
            elif pause_home_button.collidepoint(pos):
                go_menu()
        elif pause_button.inflate(16, 16).collidepoint(pos):
            paused = True
        else:
            bird_velocity = JUMP
            play(s_flap)

    elif state == "gameover":
        if restart_button.collidepoint(pos):
            reset_game()
        elif gameover_home_button.collidepoint(pos):
            go_menu()

# MAIN LOOP
bgm_play(bgm_menu, 0.12)
running = True

while running:
    clock.tick(FPS)

    update_clouds()

    # EVENTS
    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type in BG_EVENTS:      # app sent to background: pause everything
            if state == "playing":
                paused = True
            pygame.mixer.pause()

        if event.type in FG_EVENTS:
            pygame.mixer.unpause()

        if event.type == pygame.KEYDOWN:

            if state == "name":
                if event.key == pygame.K_RETURN:
                    confirm_name()
                elif event.key == pygame.K_BACKSPACE:
                    name_text = name_text[:-1]
                elif event.key == pygame.K_ESCAPE:
                    go_menu()
                elif event.unicode and event.unicode.isprintable() and len(name_text) < 12:
                    name_text += event.unicode

            elif event.key == pygame.K_m:
                toggle_mute()

            elif event.key == pygame.K_ESCAPE:
                if state == "playing":
                    paused = not paused

            elif event.key == pygame.K_p:
                if state == "playing":
                    paused = not paused

            elif event.key == pygame.K_SPACE:
                if state == "playing" and not paused:
                    bird_velocity = JUMP
                    play(s_flap)

                elif state == "menu":
                    go_name()

                elif state == "intro":
                    reset_game(True)

                elif state == "gameover":
                    reset_game()

            elif event.key == pygame.K_RETURN:
                if state == "menu":
                    go_name()
                elif state == "gameover":
                    reset_game()

        # TOUCH / MOUSE (a finger tap arrives as a left mouse click)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            handle_tap(to_game(event.pos))

    # MENU
    if state == "menu":
        draw_menu()

    # NAME ENTRY
    elif state == "name":
        draw_name_screen()

    # LOADING (makes the character voices once per name)
    elif state == "loading":
        loading_t += 1
        draw_classroom()
        draw_text_center("Getting ready...", font, WHITE, 250, 130)
        if loading_t == 3:
            prepare_voices(player_name)
            start_intro()

    # INTRO (classroom scene, ends with a hard cut into the chase)
    elif state == "intro":
        intro_t += 1
        draw_intro(intro_t)

        if intro_t >= INTRO_END:
            reset_game(True)

    # PLAYING
    elif state == "playing":
        draw_school_background()

        if not paused:
            bg_scroll += PIPE_SPEED
            bird_velocity += GRAVITY
            bird_y += bird_velocity

            frame += 1

            if frame % 95 == 0:
                create_pipe()

            if frame == 8:
                play(v_mam_stop)

            update_pipes()

            # mam chases from the left, always fully on screen
            goal = clamp_mam_target(bird_y - 30, MAM_MAX_Y)
            mam_y += (goal - mam_y) * 0.06

            if collision():
                start_caught()

        draw_pipes()
        draw_mam(mam_x, mam_y, MAM_SCALE, (bird_x, bird_y))
        draw_bird(tag=True)

        if frame < 110 and state == "playing":
            draw_bubble(
                f"Stop right there, {player_name}!",
                300, max(60, mam_y - 60), mam_x + 5, mam_y - 22
            )

        draw_text_center(
            str(score), title_font, WHITE, 250, 65
        )

        if paused:
            draw_pause_menu()

    # CAUGHT (mam grabs the bird and speaks)
    elif state == "caught":
        draw_school_background()
        caught_t += 1

        goal = clamp_mam_target(bird_y - 30, 600)
        mam_y += (goal - mam_y) * 0.3

        # lunge forward until her hand is on the bird
        shoulder_dy = bird_y - (mam_y + 30 * MAM_SCALE)
        grab_dx = math.sqrt(max(0.0, 45 ** 2 - shoulder_dy ** 2))
        grab_x = bird_x - 14 * MAM_SCALE - grab_dx
        p = min(1.0, caught_t / 14)
        mam_x = MAM_CHASE_X + (grab_x - MAM_CHASE_X) * p

        draw_pipes()
        wobble = random.randint(-3, 3) if caught_t > 14 else 0
        draw_bird(bird_x + wobble, bird_y)
        draw_mam(mam_x, mam_y, MAM_SCALE, (bird_x + wobble, bird_y))

        if caught_t >= 25:
            draw_bubble(
                f"{player_name}, now toh you are gone!",
                270, max(60, mam_y - 70), mam_x + 5, mam_y - 22
            )
        if caught_t == 25:
            play(v_mam_gone)

        draw_text_center(
            str(score), title_font, WHITE, 250, 65
        )

        if caught_t >= CAUGHT_END:
            start_blackout()

    # BLACKOUT (black screen, audio only)
    elif state == "blackout":
        black_t += 1
        screen.fill((0, 0, 0))

        if black_t in black_hits:
            play_punch()
            add_burst()
            hit_pulse = 6

        if black_t >= 15:
            draw_fight_cloud(black_t, hit_pulse)
            draw_bursts()
        if hit_pulse > 0:
            hit_pulse -= 1

        if black_t >= BLACK_END:
            state = "gameover"

    # GAME OVER
    elif state == "gameover":
        draw_game_over()

    # white flash right after the scene cut
    if flash > 0:
        fl = pygame.Surface((WIDTH, HEIGHT))
        fl.fill(WHITE)
        fl.set_alpha(int(255 * flash / 10))
        screen.blit(fl, (0, 0))
        flash -= 1

    draw_hud_buttons()
    present()

pygame.quit()
