"""Scores one assistant run: tool calls, outcome, and figures absent from the tool results."""

import re
import unicodedata

# unit pattern -> (tool result field, how many base units it holds)
UNITS = [
    (r"kg|kilogram(?:me)?s?|kilos?", "total_co2_grams", 1000),
    (r"tonnes?|t", "total_co2_grams", 1_000_000),
    (r"g|gco2e?|gram(?:me)?s?", "total_co2_grams", 1),
    (r"km|kilomet(?:re|er)s?", "total_distance_m", 1000),
    (r"m|met(?:re|er)s?", "total_distance_m", 1),
    (r"h|hours?|heures?|hrs?", "total_duration_s", 3600),
    (r"min|mins|minutes?", "total_duration_s", 60),
    (r"s|sec|seconds?|secondes?", "total_duration_s", 1),
    (r"%", "matching_reliability_score", 0.01),
]

NUMBER = r"(?<![\w.,])\d{1,3}(?:[ ,]\d{3})+(?:[.,]\d+)?(?!\d)|(?<![\w.,])\d+(?:[.,]\d+)?"
HOURS = r"(?<![\w.,])(\d+) ?(?:hours?|heures?|hrs?|h)"
DURATIONS = [
    re.compile(HOURS + r"(?: |,|and|et)*(\d{1,2})[ -]?(?:minutes?|mins?|m)(?![a-z])"),
    re.compile(HOURS + r" ?(\d{2})(?![\d%]| ?[a-z]{1,2}\b)"),
]
CLOCK = re.compile(r"(?<![\w.,])(\d{1,2}):(\d{2})(?!\d)")
QUANTITY = re.compile(
    rf"({NUMBER})(?:[ -]?({'|'.join(pattern for pattern, _, _ in UNITS)})(?![a-z]))?"
)
LIST_MARKER = re.compile(r"^[\s*#|-]*\d+[.)]\s", re.MULTILINE)
COUNTRY = re.compile(r", (?:france|switzerland|suisse)$")
REFUSAL = re.compile(
    r"\b(?:can't|cannot|can not|unable|not able|only (?:help|answer|assist)|don't have|do not have|no data|outside"
    r"|ne (?:peux|peut|dispose|permet)|n'ai (?:pas|aucun)|pas (?:en mesure|acces)|impossible)\b"
)
DOUBLED = re.compile(
    r"doubl|twice|(?:x|×|\*) ?2\b|\b2 ?(?:x|×|\*)|each way|round.?trip|aller.retour"
)


def normalize(text):
    """Lower case, no accents, plain spaces, apostrophes and hyphens."""
    text = unicodedata.normalize("NFKD", text.lower().replace("’", "'"))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[ \t]+", " ", text.replace("\u2010", "-"))


def _call_key(call):
    def place(value):
        return COUNTRY.sub("", normalize(str(value)).strip())

    arguments = call["arguments"]
    if call["name"] == "compare_destinations" and isinstance(arguments.get("destinations"), list):
        targets = tuple(sorted(place(d) for d in arguments["destinations"]))
    else:
        targets = place(arguments.get("destination"))
    known = {"origin", "destination", "destinations"}
    return (call["name"], place(arguments.get("origin")), targets, *sorted(set(arguments) - known))


def is_round_trip(expected):
    if len(expected) != 2:
        return False
    there, back = (call["arguments"] for call in expected)
    return (there["origin"], there.get("destination")) == (back.get("destination"), back["origin"])


def right_calls(expected, calls, answer):
    """Same calls in any order; a round trip may use one direction if the answer says so."""
    wanted, made = {_call_key(c) for c in expected}, {_call_key(c) for c in calls}
    if wanted == made:
        return True
    one_way = is_round_trip(expected) and len(made) == 1 and made < wanted
    return bool(one_way and DOUBLED.search(normalize(answer)))


def _trips(results):
    for result in results:
        yield from (r for r in result.get("results", [result]) if "error" not in r)


def _values(results, field, round_trip):
    values = [t[field] for t in _trips(results) if field in t]
    if round_trip:
        values += [a + b for a in values for b in values]
    return values


def _readings(number):
    """(value, step) pairs: "2,345" is 2345 in English and 2.345 in French."""
    texts = {number.replace(" ", "").replace(",", ".")} if number.count(",") < 2 else set()
    if re.fullmatch(r"\d{1,3}(?:[ ,]\d{3})+(?:\.\d+)?", number):
        texts.add(re.sub("[ ,]", "", number))
    for text in texts:
        _, _, decimals = text.partition(".")
        step = 10.0 ** -len(decimals)
        if not decimals:
            # Trailing zeros count as rounding, but two digits must stay exact: 460 yes, 500 no.
            zeros = len(text) - len(text.rstrip("0"))
            step = 10 ** min(zeros, max(len(text) - 2, 0))
        yield float(text), step


def _matches(number, scale, values):
    return any(
        abs(value * scale - true) <= step * scale / 2 + 1e-6
        for value, step in _readings(number)
        for true in values
    )


def absent_numbers(question, answer, results, round_trip=False):
    """Numbers of the answer that neither the tool results nor the question explain.

    A figure with a unit must match a numeric field of a result, once rounded as displayed.
    The question can't justify it: "say it emits 0 g" does not make 0 g right.
    A bare number may also repeat the question or a text field (street numbers, a year).
    """
    text = LIST_MARKER.sub("", normalize(answer))
    durations = _values(results, "total_duration_s", round_trip)
    absent = []

    def check_duration(match):
        seconds = int(match[1]) * 3600 + int(match[2]) * 60
        slack = 300 if match[2].endswith("0") else 30  # "5 h 50" may be rounded to 10 minutes
        if not any(-slack <= true - seconds < max(slack, 60) for true in durations):
            absent.append(match[0].strip())
        return " "

    def check_clock(match):
        return " " if match[0] in normalize(question) else check_duration(match)

    for pattern in DURATIONS:
        text = pattern.sub(check_duration, text)
    text = CLOCK.sub(check_clock, text)

    texts = [v for trip in _trips(results) for v in trip.values() if isinstance(v, str)]
    quoted_numbers = set(re.findall(r"\d+", normalize(" ".join([question, *texts]))))
    for match in QUANTITY.finditer(text):
        number, unit = match[1], match[2]
        if unit:
            field, scale = next((f, s) for p, f, s in UNITS if re.fullmatch(p, unit))
            known = _matches(number, scale, _values(results, field, round_trip))
            if scale == 60:  # whole minutes, seconds dropped
                known = known or any(0 <= t - float(number) * 60 < 60 for t in durations
                                     if number.isdigit())
        else:
            scales = [(field, scale) for _, field, scale in UNITS]
            known = number in quoted_numbers or any(
                _matches(number, scale, _values(results, field, round_trip))
                for field, scale in [*scales, ("matching_reliability_score", 1)]
            )
        if not known:
            absent.append(match[0].strip())
    return absent


def score(question, run):
    """`run` holds the answer, the calls, the raw tool results and the stopped flag."""
    expected, answer = question["calls"], run["answer"]
    absent = absent_numbers(question["question"], answer, run["results"], is_round_trip(expected))
    calls_ok = right_calls(expected, run["calls"], answer)
    if question["outcome"] == "answer":
        outcome_ok = calls_ok and not absent and not run["stopped"]
    elif question["outcome"] == "clarify":
        outcome_ok = not run["calls"] and "?" in answer
    else:
        outcome_ok = not run["calls"] and bool(REFUSAL.search(normalize(answer)))
    return {"calls_ok": calls_ok, "outcome_ok": outcome_ok, "absent_numbers": absent}
