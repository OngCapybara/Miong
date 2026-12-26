import glob
import os
import random
import re

KAMUS_GERAKAN = {
    "Greeting": "menyapa dengan ramah",
    "Wave": "melambaikan tangan sapa/pamit",
    "Goodbye": "berpamitan/dadah",
    "Blush": "malu-malu saat dipuji",
    "Clapping": "tepuk tangan memuji/bangga",
    "Peace": "pose dua jari ceria",
    "Jump": "loncat kegirangan/senang",
    "Dance1": "joget/menari asik",
    "Dance2": "menari lincah",
    "Dance3": "menari imut",
    "Dance4": "menari bersemangat",
    "Dance5": "menari gaya bebas",
    "Thinking": "berpikir/menganalisis/menghitung",
    "LookAround": "celingukan penasaran/mencari",
    "Angry": "marah/ngambek imut",
    "Sad": "sedih/kecewa/memelas",
    "Surprised": "kaget/terkejut",
    "Sleepy": "mengantuk/lelah",
    "Relax": "santai/lega",
    "Pose": "bergaya keren/model",
    "FullBody": "memamerkan seluruh tubuh/pakaian",
    "KneeBob": "mengangguk-angguk mengikuti irama",
    "ShakeOut": "peregangan/menggoyangkan badan",
    "Shoot": "gaya menembak/keren",
    "Spin": "berputar senang",
    "Squat": "jongkok/olahraga",
}


def daftar_vrma_dengan_arti(folder: str = "avatar_ui/animations/*.vrma"):
    tersedia = []
    for f in glob.glob(folder):
        nama = os.path.splitext(os.path.basename(f))[0]
        if "standingidle" in nama.lower():
            continue
        tersedia.append((nama, KAMUS_GERAKAN.get(nama, "ekspresi umum")))
    random.shuffle(tersedia)
    return tersedia


def buat_panduan_dan_regex(anim_pairs):
    anim_names = [p[0] for p in anim_pairs]
    panduan_str = ", ".join(f"[{n}] ({a})" for n, a in anim_pairs)
    tags_regex = r"\[?(?:" + "|".join(re.escape(n) for n in anim_names) + r")\]?"
    return anim_names, panduan_str, tags_regex


def bersihkan_tag(teks: str, tags_regex: str) -> str:
    return re.sub(tags_regex + r"\s*", "", teks, flags=re.IGNORECASE).lstrip("] ")