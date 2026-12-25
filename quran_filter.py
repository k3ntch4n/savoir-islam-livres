"""Tri des vidéos des récitateurs : on ne garde que la récitation du Coran.

Les chaînes de récitateurs publient aussi des nasheeds, des poèmes, l'adhan,
des douas... Une vidéo est gardée si son titre parle du Coran ET ne contient
aucun mot de la liste d'exclusion (l'exclusion l'emporte toujours).
"""
from __future__ import annotations

import re

_QURAN_AR = ("سورة", "سوره", "القرآن", "القران", "قرآن", "تلاوة", "ختمة", "جزء")
_EXCLUDE_AR = (
    "نشيد", "أنشودة", "انشودة", "أناشيد", "اناشيد", "قصيدة", "قصيده", "معلقة",
    "المعلقات", "ميدلي", "دعاء", "أذكار", "اذكار", "أذان", "اذان", "يؤذن",
    "صلوا على",
)
_QURAN_LAT = re.compile(
    r"\b(surah|surat|sura|sourate|quran|qur'?an|koran|coran|tilawa+h?|juz+|recitation|récitation)\b",
    re.IGNORECASE,
)
_EXCLUDE_LAT = re.compile(
    r"\b(nasheeds?|anasheed|nashid|nachid|anachid|poem|po[eè]me|qa[sş]ida|qaseeda|medley|"
    r"mu'?allaqa[t]?|du'?aa?|douaa?|azkar|adhkar|athkar|adhan|azan|athan)\b",
    re.IGNORECASE,
)


def is_quran(title: str) -> bool:
    t = title or ""
    if any(w in t for w in _EXCLUDE_AR) or _EXCLUDE_LAT.search(t):
        return False
    return any(w in t for w in _QURAN_AR) or bool(_QURAN_LAT.search(t))
