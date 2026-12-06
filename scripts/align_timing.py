"""Estimate Hindi and English sentence timings from narration and acoustic pauses."""
import argparse
from bisect import bisect_left
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
import unicodedata

from trim_voice import audio_duration, detect_silences


ABBREVIATIONS = {
    "mr", "mrs", "ms", "dr", "prof", "sr", "jr", "st", "mt", "capt", "col",
    "gen", "lt", "sgt", "rev", "no", "fig", "vs", "e.g", "i.e", "a.m", "p.m",
    "inc", "ltd", "cf",
}
STOP = re.compile(r'[।॥]+|[.!?…]+')
CLOSERS = '\"\'”’»)]}'
TOKEN = re.compile(
    r"(?:[A-Za-z]\.){2,}[A-Za-z]?|"
    r"(?<!\d)\d+(?:,\d{2,3})*(?:\.\d+)?|"
    r"[\u0900-\u0963\u0970-\u097f\u200c\u200d]+|"
    r"[^\W\d_]+(?:[’'][^\W\d_]+)*|[%₹$€£,;:—–]",
    re.UNICODE,
)
HINDI_VOWELS = set("अआइईउऊऋऌऍऎएऐऑऒओऔॠॡॲॳॴॵॶॷ")
HINDI_MATRAS = set("ािीुूृॄॅॆेैॉॊोौॎॏॕॖॗॢॣ")
HINDI_SYLLABLES = {"कैमरा": 3}
ENGLISH_SYLLABLES = {
    "area": 3, "business": 2, "camera": 3, "choir": 1, "every": 2,
    "fire": 1, "hour": 1, "people": 2, "poem": 2, "queue": 1,
    "science": 2, "the": 1, "through": 1, "video": 3, "world": 1,
}
LETTER_SYLLABLES = {"W": 3}
SPOKEN_ACRONYMS = {"NASA", "NATO", "UNESCO", "ISRO", "OPEC", "LASER", "RADAR", "SIM"}
EN_SMALL = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen "
    "fourteen fifteen sixteen seventeen eighteen nineteen"
).split()
EN_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
HI_SMALL = (
    "शून्य एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस "
    "बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस "
    "तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस "
    "चालीस इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास "
    "पचास इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ "
    "साठ इकसठ बासठ तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर "
    "सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उन्नासी "
    "अस्सी इक्यासी बयासी तिरासी चौरासी पचासी छियासी सतासी अट्ठासी नवासी "
    "नब्बे इक्यानवे बानवे तिरानवे चौरानवे पचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे"
).split()


def split_sentences(text):
    sentences = []
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = " ".join(paragraph.split())
        start = 0
        for match in STOP.finditer(paragraph):
            if match.start() < start:
                continue
            mark = match.group()
            end = match.end()
            while end < len(paragraph) and paragraph[end] in CLOSERS:
                end += 1
            if end < len(paragraph) and not paragraph[end].isspace() and mark == ".":
                continue  # Decimal, URL, or an internal dot in an initialism.
            if mark == "." and end < len(paragraph):
                preceding = re.search(r"[A-Za-z.]+$", paragraph[start:match.start()])
                if preceding:
                    word = preceding.group().strip(".")
                    if word.lower() in ABBREVIATIONS or re.fullmatch(r"[A-Z](?:\.[A-Z])+", word):
                        continue
                    if len(word) == 1 and word.isupper() and paragraph[end:].lstrip()[:1].isupper():
                        continue
            if mark in ("...", "…") and end < len(paragraph) and paragraph[end:].lstrip()[:1].islower():
                continue
            sentence = paragraph[start:end].strip()
            if any(character.isalnum() for character in sentence):
                sentences.append(sentence)
            start = end
        tail = paragraph[start:].strip()
        if any(character.isalnum() for character in tail):
            sentences.append(tail)
    return sentences


def is_hindi_consonant(letter):
    return "\u0915" <= letter <= "\u0939" or "\u0958" <= letter <= "\u095f" or "\u0978" <= letter <= "\u097f"


def hindi_syllables(word):
    if word in HINDI_SYLLABLES:
        return HINDI_SYLLABLES[word]
    # Each consonant nucleus starts with an inherent schwa. Matras replace
    # it, virama suppresses it, and marks like nukta and anusvara add no vowel.
    nuclei = []
    for letter in word:
        if letter in HINDI_VOWELS:
            nuclei.append("vowel")
        elif is_hindi_consonant(letter):
            nuclei.append("schwa")
        elif letter in HINDI_MATRAS and nuclei:
            nuclei[-1] = "vowel"
        elif letter == "्" and nuclei:
            nuclei[-1] = "conjunct"

    # Hindi generally drops final inherent schwa in multisyllabic words.
    if len(nuclei) > 1 and nuclei[-1] == "schwa":
        # The final ya keeps its vowel in clusters such as सत्य and साक्ष्य.
        if not (word.endswith("य") and nuclei[-2] == "conjunct"):
            nuclei[-1] = "conjunct"
    # A medial schwa between an earlier nucleus and a later explicit vowel
    # commonly drops (करना, समझना), while adjacent deletions are disallowed.
    for i in range(len(nuclei) - 2, 0, -1):
        if nuclei[i - 1:i + 2] in (["vowel", "schwa", "vowel"], ["schwa", "schwa", "vowel"]):
            nuclei[i] = "conjunct"
    return max(1, sum(item != "conjunct" for item in nuclei))


def english_syllables(word):
    if "." in word or (word.isupper() and 1 < len(word) <= 6 and word not in SPOKEN_ACRONYMS):
        return sum(LETTER_SYLLABLES.get(letter, 1) for letter in word.upper() if letter.isalpha())
    word = "".join(
        letter for letter in unicodedata.normalize("NFKD", word.lower())
        if "a" <= letter <= "z"
    )
    if word in ENGLISH_SYLLABLES:
        return ENGLISH_SYLLABLES[word]
    if len(word) <= 3:
        return 1
    if word.endswith("ed") and not word.endswith(("ted", "ded")):
        word = word[:-2]
    elif word.endswith("es") and not word.endswith(("ses", "xes", "zes", "ches", "shes", "ges")):
        word = word[:-2]
    elif word.endswith("e") and not re.search(r"[^aeiouy]le$", word):
        word = word[:-1]
    return max(1, len(re.findall(r"[aeiouy]+", word)))


def number_words(number, hindi):
    small = HI_SMALL if hindi else EN_SMALL
    if number < len(small):
        return small[number]
    if number < 100:
        tens, rest = divmod(number, 10)
        return EN_TENS[tens - 2] + (f" {small[rest]}" if rest else "")
    units = (
        ((10**11, "खरब"), (10**9, "अरब"), (10**7, "करोड़"),
         (10**5, "लाख"), (1000, "हज़ार"), (100, "सौ"))
        if hindi else
        ((10**12, "trillion"), (10**9, "billion"), (10**6, "million"),
         (1000, "thousand"), (100, "hundred"))
    )
    for size, name in units:
        if number >= size:
            count, rest = divmod(number, size)
            return f"{number_words(count, hindi)} {name}" + (f" {number_words(rest, hindi)}" if rest else "")


def spoken_number(token, hindi):
    integer, point, fractional = token.replace(",", "").partition(".")
    digits = "".join(str(unicodedata.decimal(value)) for value in integer)
    small = HI_SMALL if hindi else EN_SMALL
    if len(digits) > 12 or (len(digits) > 1 and digits.startswith("0")):
        result = " ".join(small[int(digit)] for digit in digits)
    elif not hindi and len(digits) == 4 and 1100 <= int(digits) <= 1999:
        left, right = int(digits[:2]), int(digits[2:])
        result = number_words(left, False) + (" " + number_words(right, False) if right else " hundred")
    else:
        result = number_words(int(digits), hindi)
    if point:
        result += " दशमलव " if hindi else " point "
        result += " ".join(small[unicodedata.decimal(value)] for value in fractional)
    return result


def sentence_weight(sentence):
    tokens = TOKEN.findall(sentence)
    hindi = any(re.search(r"[\u0900-\u0963]", token) for token in tokens)
    weight = 0.45
    for token in tokens:
        if token[0].isdecimal():
            devanagari = hindi or "\u0966" <= token[0] <= "\u096f"
            count = hindi_syllables if devanagari else english_syllables
            weight += sum(count(word) for word in spoken_number(token, devanagari).split())
        elif token in {",", ";", ":", "—", "–"}:
            weight += 0.4
        elif token in {"%", "₹", "$", "€", "£"}:
            weight += 2
        elif re.search(r"[\u0900-\u0963]", token):
            weight += hindi_syllables(token)
        elif any(letter.isalpha() for letter in token):
            weight += english_syllables(token)
    return weight


def align(sentences, duration, silences):
    speech_starts, speech_ends, speech_offsets = [], [], []
    pauses = []
    previous = 0.0
    voiced = 0.0
    for start, end in [*silences, (duration, duration)]:
        if start > previous:
            speech_starts.append(previous)
            speech_ends.append(start)
            voiced += start - previous
            speech_offsets.append(voiced)
        if 0 < start < end < duration:
            pauses.append((voiced, start, end))
        previous = end
    if not speech_starts:
        raise ValueError("No audible speech was detected")

    weights = [sentence_weight(sentence) for sentence in sentences]
    total_weight = sum(weights)
    positions = [0.0]
    cumulative = 0.0
    for weight in weights[:-1]:
        cumulative += weight
        positions.append(voiced * cumulative / total_weight)
    positions.append(voiced)
    pause_positions = [position for position, _, _ in pauses]

    boundaries = [(speech_starts[0], speech_starts[0])]
    for i, position in enumerate(positions[1:-1], 1):
        segment = bisect_left(speech_offsets, position)
        left_offset = speech_offsets[segment - 1] if segment else 0.0
        estimate = min(speech_ends[segment], speech_starts[segment] + position - left_offset)
        lower = max(position - 0.55, (positions[i - 1] + position) / 2)
        upper = min(position + 0.55, (position + positions[i + 1]) / 2)
        closest = bisect_left(pause_positions, position)
        nearby = pauses[max(0, closest - 1):closest + 1]
        eligible = [pause for pause in nearby if lower < pause[0] < upper]
        if eligible:
            _, start, end = min(eligible, key=lambda pause: abs(pause[0] - position))
            boundaries.append((start, end))
        else:
            boundaries.append((estimate, estimate))
    boundaries.append((speech_ends[-1], speech_ends[-1]))

    # Reserve one nanosecond between sentences and inside each sentence.
    # Quantize only at the end so dense scripts cannot collapse to equal times.
    scale = 10**9
    limit = int(speech_ends[-1] * scale)
    previous_end = round(speech_starts[0] * scale) - 1
    if limit - previous_end < 2 * len(sentences):
        raise ValueError("Audio is too short to assign distinct sentence times")
    result = []
    for i, sentence in enumerate(sentences):
        remaining = len(sentences) - i - 1
        latest_end = limit - 2 * remaining
        start = min(latest_end - 1, max(previous_end + 1, round(boundaries[i][1] * scale)))
        end = min(latest_end, max(start + 1, round(boundaries[i + 1][0] * scale)))
        result.append({"text": sentence, "start": start / scale, "end": end / scale})
        previous_end = end
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--script", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    temp_path = None
    try:
        sentences = split_sentences(args.script.read_text(encoding="utf-8-sig"))
        if not sentences:
            raise ValueError("The narration script contains no sentences")
        duration = float(audio_duration(args.audio))
        silences = [
            (start, end) for start, end in detect_silences(args.audio, duration, 0.04)
            if start == 0 or end == duration or end - start >= 0.09
        ]
        result = {
            "duration": duration,
            "sentences": align(sentences, duration, silences),
            "silence_intervals": [{"start": start, "end": end} for start, end in silences],
        }
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=args.out.parent, delete=False) as output:
            temp_path = Path(output.name)
            json.dump(result, output, ensure_ascii=False, indent=2, allow_nan=False)
            output.write("\n")
        temp_path.replace(args.out)
    except (OSError, ValueError, ZeroDivisionError) as error:
        parser.exit(1, f"align_timing: {error}\n")
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
