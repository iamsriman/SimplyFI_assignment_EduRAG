"""Resolve AISHE questions to catalog-backed constraints. No query examples or answer data."""

import re
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache

from src.aishe_catalog import TERRITORIES, Catalog
from src.config import REFUSE, STORE, clean, read, suspicious
from src.ingestion.loader import ALL, BOTH, FIELDS


@dataclass
class Plan:
    filters: dict = field(default_factory=dict)
    required: dict = field(default_factory=dict)
    operation: str = ""
    message: str = ""
    standalone: str = ""
    rewritten: bool = False
    axis: str = ""
    limit: int = 0
    ascending: bool = False
    headline: bool = False
    social_total: bool = False
    reason: str = ""


def fold(s):
    return (
        clean(s)
        .casefold()
        .replace("&", " and ")
        .replace("’", "'")
        .translate(str.maketrans("–—−‑", "----"))
    )


GEO = {
    "All India": r"all india|india(?:n)?|national(?:ly)?|nationwide|country(?: ?wide)?|pan india",
    "Uttar Pradesh": r"u ?p",
    "Tamil Nadu": r"tamilnadu|tn",
    "Madhya Pradesh": r"mp",
    "Andhra Pradesh": r"ap",
    "West Bengal": "wb",
    "Himachal Pradesh": "hp",
    "Jammu & Kashmir": r"j and k|jammu kashmir|jk",
    "Delhi": r"nct of delhi|delhi nct",
    "Odisha": "orissa",
    "Puducherry": "pondicherry",
    "Uttarakhand": "uttaranchal",
    "Telangana": "telengana",
    "Andaman & Nicobar Islands": "andaman and nicobar",
}
GROUPS = {
    "social": {
        ALL: r"all (?:social )?(?:categories|groups)|overall categories",
        "Scheduled Castes": r"scheduled castes?|scs?",
        "Scheduled Tribes": r"scheduled tribes?|sts?",
        "Other Backward Classes": r"other backward class(?:es)?|obcs?",
    },
    "level": {
        "All levels": "all (?:education )?levels",
        "Under Graduate": r"under ?graduates?|ug|bachelor(?:s)?",
        "Post Graduate": r"post ?graduates?|pg|masters?",
        "Ph.D.": r"ph ?d(?:s)?|doctorates?|doctoral|doctorate level",
        "M.Phil.": r"m ?phil",
        "PG Diploma": r"(?:pg|post ?graduate) diplomas?",
        "Diploma": r"diplomas?",
        "Certificate": r"certificates?",
    },
    "gender": {
        BOTH: "both (?:sexes|genders)|all genders",
        "women": r"females?|women|woman|girls|ladies",
        "men": r"males?|men|boys",
    },
    "rank": {
        "all teachers": r"all (?:teachers|faculty)",
        "professors": "professors?",
        "readers and associate professors": r"readers? and associate professors?|associate professors? and readers?",
        "lecturers and assistant professors": r"lecturers? and assistant professors?|assistant professors? and lecturers?",
        "temporary teachers": r"temporary (?:teachers?|faculty|teaching staff)",
        "visiting teachers": r"visiting (?:teachers?|faculty|teaching staff)",
        "demonstrators and tutors": r"demonstrators? and tutors?|tutors? and demonstrators?",
    },
    "scope": {
        "universities and colleges": r"universities and colleges|colleges and universities",
        "universities and their own units": r"universities and (?:their )?own units",
        "all institutions": r"all (?:higher education )?institutions",
    },
    "attendance": {
        "regular only students": r"(?:only regular|regular only)(?: (?:students|mode|learners))?|regular (?:students|mode|learners) only",
        "regular and distance students": r"regular and distance(?: (?:learners|students|mode))?|regular students and distance students|distance and regular(?: students)?",
    },
}
PTR = r"(?:pupils?|students?|learners?) (?:to )?teacher ratio|(?:pupils?|students?|learners?) (?:were there |were |are there )?(?:per|for (?:each|every|one)) teacher|ratio of (?:students|pupils) to teachers|ptr"
GER = r"gross enrol+ment (?:ratios?|rates?)|gers?"
IND = {
    "GPI": "gender parity (?:index|indices|ratios?)|gpis?",
    "GER": GER,
    "PTR": PTR,
    "Teachers": r"teachers?|teaching (?:staff|personnel|faculty)|faculty(?: members?)?|educators?",
    "Universities": r"universit(?:ies|y)|varsities|varsity",
    "Colleges": "colleges?",
    "Enrolment": r"enrol+(?:ments?|ed|ing)?|students?|registrations?|learners?|studying|pursuing",
}
# These words cannot introduce a geography, a measurement or a category on their own.
# Unconsumed content (including numbers or unknown modifiers) never disappears.
NEUTRAL = set(
    """a about absolute academic according across against aishe all among amount an and annual are as
ascending at attend attended attending available ay back based been being between bottom break breakdown by
calculate can categories category change changed changes combined compare compared comparing comparison compute
corresponding could count counts course courses data dataset decline declined decrease decreased descending detail
details did differ difference differences display displayed do does down during each earliest education educational
employed estimate estimated every evolution evolved exact expressed fall fewer fewest figure figures find first five
following for found from fy gap gender genders get give given greater grew group groups grow growth had has have
headline headlines help high higher highest historical hosted how in increase increased individuals information
is it kindly know larger largest last latest leading least less level levels like list listed look looking low
lower lowest many maximum me metrics minimum more most much national nationwide need number numbers of on or order
out over overall particular past people per percent percentage period persons please plot point points program
programme programmes programs provide provided published pursued pursuing rank ranked ranking ranks read record
recorded registered relative report reported reports requested respective respectively result results return rise
round rounds s said same say sector see separate separately series session sex share show side since size smallest
social sort sorted specifically split stand state states statistic statistics stats stood strength studied study
supplied survey table taken taking tally taught teach tell terms territories territory than that the their then
there this those through throughout till time to together top total track trend trends two under union until us
ut uts value values variation varied vary versus visualise visualize vs want was were what where which wise with
within working would year yearly years you snapshot pertaining body large small big i we our my its these their interested
interested please check pull fetch retrieve tell show supply display summarize summarise national dataset
shown found reported listed detail could thanks thank understand looking summary overall exactly dataset""".split()
)


def phrase(pattern):
    return r"(?<!\w)(?:" + pattern + r")(?!\w)"


def norm(s):
    s = fold(s)
    s = re.sub(
        r"\b(?:national|countrywide|all[- ]india) (?:average|figure|benchmark)\b",
        "all india",
        s,
    )
    s = re.sub(
        r"\b(?:p\.?p\.?s?|pct\.? (?:pts?|points?)|percent(?:age)? pts?)\b|%\s*(?:pts?|points?)\b",
        "percentage points",
        s,
    )
    s = re.sub(r"\bpct\b|%", "percent", s)
    s = re.sub(
        r"\b(?:exceed(?:ed|s)?|surpass(?:ed|es)?|outstrip(?:ped|s)?|ahead of)\b",
        "above",
        s,
    )
    s = re.sub(r"\b(?:trail(?:ed|s)?|fall short of|fell short of|behind)\b", "below", s)
    s = re.sub(r"\b(?:vis[- ]a[- ]vis|against|versus)\b", "vs", s)
    s = re.sub(r"\b(?:compared (?:with|to)|in comparison (?:with|to))\b", "vs", s)
    s = re.sub(r"\b(?:outpace[ds]?|outperform(?:ed|s)?)\b", "above", s)
    s = re.sub(r"\b(?:lead|led) (?=\w)", "above ", s)
    s = re.sub(r"\b(?:margin|spread|differential)\b", "gap", s)
    s = re.sub(r"\b(?:pupil|student)s?[- ](?:to[- ])?teachers? ratios\b", "ptr", s)
    # Normalize request framing and verb inflections only. Never drop
    # unknown modifiers merely because a nearby statistic was recognized.
    s = re.sub(r"\b(i|we|you)'d\b", r"\1 would", s)
    s = re.sub(r"\b(i'm|we're)\b", "i", s)
    s = re.sub(
        r"\b(?:operat(?:e|es|ed|ing)|exist(?:s|ed|ing)?|function(?:s|ed|ing)?)\b",
        "reported",
        s,
    )
    s = re.sub(r"\b(?:evolv(?:e|es|ed|ing)|var(?:y|ies|ied|ying))\b", "trend", s)
    s = re.sub(r"\b(?:totall?ed|amounted to|added up to)\b", "total", s)
    s = re.sub(
        r"\b(?:according to|as per) (?:the )?all india survey on higher education\b",
        "aishe",
        s,
    )
    s = re.sub(r"(?<=\w)'s\b", "", s)
    s = re.sub(r"\b(?:look up|look-up)\b", "find", s)
    s = re.sub(
        r"\b(?:ph\.?d|m\.?phil|g\.e\.r|p\.t\.r|g\.p\.i|s\.c|s\.t|o\.b\.c|u\.g|p\.g|u\.p)\.?",
        lambda m: m[0].replace(".", ""),
        s,
    )
    s = re.sub(r"\b(?:states?\s*/\s*uts?)\b", "states and uts", s)
    s = re.sub(r"\b(?:undergraduate|ug)\s*/\s*(?:postgraduate|pg)\b", "ug and pg", s)
    return re.sub(r"\s+", " ", re.sub(r"[.,?:;()'!\-]+", " ", s)).strip()


@lru_cache(maxsize=1)
def default_catalog():
    info = read(STORE / "aishe/manifest.json")
    return Catalog(info, read(STORE / "aishe" / info["collection"] / "chunks.json"))


def capture(q, patterns):
    """Longest matching span first, then restore mention order for signed arithmetic."""
    spans = []
    for value, pattern in patterns.items():
        spans.extend(
            (m.start(), m.end(), value) for m in re.finditer(phrase(pattern), q)
        )
    hits = []
    for a, b, value in sorted(spans, key=lambda x: x[0] - x[1]):
        if any(a < d and b > c for c, d, _ in hits):
            continue
        hits.append((a, b, value))
        q = q[:a] + " " * (b - a) + q[b:]
    return clean(q), list(dict.fromkeys(v for a, b, v in sorted(hits)))


def decline(reason="unsupported"):
    return Plan(message=REFUSE, reason=reason)


def clarify(message):
    return Plan(message=message, reason="ambiguous")


def dates(s):
    years = []

    def sub(m):
        start = int(m[1])
        if m[2] and m[2] not in (str(start + 1), str(start + 1)[-2:]):
            raise ValueError
        years.append(f"{start}-{(start + 1) % 100:02d}")
        return " "

    s = re.sub(
        r"(?<!\d)(?:ay|fy)?\s*((?:19|20)\d\d)(?:\s*[-/]\s*(\d{4}|\d\d))?\b", sub, s
    )
    return s, list(dict.fromkeys(years))


def process(question, geos, previous=None):
    cat = geos if isinstance(geos, Catalog) else default_catalog()
    source = fold(question)
    if not source or len(source) > 400 or suspicious(source):
        return decline("unsafe")
    source = re.sub(
        r"^(?:(?:question|q)\s*#?\s*)?(?:\(\d{1,3}\)|\d{1,3}[.):])\s+", "", source
    )
    try:
        unyear, years = dates(source)
    except ValueError:
        return decline()
    if any(y not in cat.years for y in years):
        return decline("missing_year")
    q = norm(unyear)
    original = q

    def has(pattern):
        return bool(re.search(phrase(pattern), original))

    if has(
        "what share|what fraction|what proportion|how large a share|share of"
    ) and not has("college age"):
        return decline()
    if has(
        "current|today|now|present|forecast|predict|why|cause|future|projected|excluding|except|not|without|private|public|government|foreign"
    ):
        return decline()
    if has(
        "which (?:college|university|teacher)|list (?:of |the )?(?:all )?(?:universities|colleges|teachers)|name of|who|per capita"
    ):
        return decline()
    if has("enrol+ment rate|enrol+ment ratio") and not has(GER):
        return clarify(
            "Do you mean the gross enrolment ratio (GER) or a count of enrolments?"
        )
    headline = has("headlines?")
    rank = has(
        "rank(?:s|ing|ed)?|top|bottom|highest|lowest|most|least|largest|smallest|fewest|maximum|minimum"
    )
    asc = has("lowest|bottom|least|fewest|smallest|minimum|ascending")
    limit = 0
    if rank:
        m = re.search(
            r"\b(?:top|bottom|highest|lowest|first|which|the)\s+(\d+|one|two|three|four|five|ten)\b",
            q,
        )
        if m:
            limit = (
                int(m[1])
                if m[1].isdigit()
                else dict(one=1, two=2, three=3, four=4, five=5, ten=10)[m[1]]
            )
            if not 1 <= limit <= 50:
                return decline()
            q = q[: m.start(1)] + q[m.end(1) :]
        elif has("highest|lowest|most|least|largest|smallest|fewest|maximum|minimum"):
            limit = 1
        if asc and has("highest|largest|most|top|descending"):
            return clarify(
                "Should the ranking start with the highest or the lowest value?"
            )
    if has("latest|last available|earliest|first available"):
        if years:
            return clarify("Which single survey year should I use?")
        years = [cat.years[0 if has("earliest|first available") else -1]]
    # The subject can intervene between the comparative adjective and 'than'.
    # Do not let the word 'higher' in 'higher education' trigger a comparison.
    adjective = r"higher(?! education)|lower|larger|greater|smaller|more|less|fewer"
    directional = has("above|below|minus|relative to") or (
        has(adjective) and has("than|vs|how much|how many|percent|percentage")
    )
    points = has("percent(?:age)? points?")
    compare = (
        directional
        or points
        or has(
            "compare|comparing|comparison|compared|versus|vs|gap|difference|differ|higher than|more|less|fewer|by gender|gender wise|split|separately|breakdown"
        )
    )
    change = has(
        "change|changes|changed|increase|increased|decrease|decreased|grow|grew|growth|rise|fall|decline|declined"
    )
    if change and has("from") and len(years) == 1:
        compare = True
    pct = has("percent(?:age)?") or "%" in source
    trend = has(
        "trends?|year wise|year by year|annual|yearly|each (?:survey )?year|every (?:survey )?year|over time|evolved|all (?:five )?(?:survey )?years|over (?:the )?(?:five|past five) years|by year|time series|throughout|since"
    )
    total = has("sum|combined|together")
    if has("gender split|gender breakdown|split by gender|by sex"):
        compare = True
    if has("sum"):
        q = re.sub(r"\bsum\b", "", q)
    found = {}
    names = {v: re.escape(norm(v)) + "|" + GEO.get(v, r"(?!)") for v in cat.geos}
    q, locations = capture(q, names)
    if headline:
        if locations and locations != ["All India"]:
            return decline()
        locations = ["All India"]
    if locations:
        found["geo"] = locations
    if years:
        found["year"] = years
    is_ptr = has(PTR)
    if is_ptr:
        q = re.sub(phrase(PTR), " ptr ", q)
        q = clean(q)
        if has("regular") and not has("only|distance"):
            return clarify(
                "Should PTR cover regular students only or regular and distance students?"
            )
        if has("distance") and not has("regular"):
            return decline()
    gender_split = has(
        "by gender|gender wise|each gender|gender gap|gender split|gender breakdown|by sex|split by sex"
    )
    if not (compare or change or has("separately|respectively")) and has(
        "combined|together|both|total"
    ):
        q = re.sub(
            phrase(
                "women and men|men and women|male and female|female and male|males and females|females and males"
            ),
            "both genders",
            q,
        )
    for axis, patterns in GROUPS.items():
        if axis in ("attendance", "scope") and not is_ptr:
            continue
        opts = {
            v: re.escape(norm(v)) + "|" + patterns.get(v, r"(?!)")
            for v in cat.values[axis]
        }
        if axis == "gender":
            # A label such as "women and men" can denote two operands.
            # Only consume it as a total after resolving the operation.
            opts[BOTH] = patterns[BOTH]
        q, values = capture(q, opts)
        if values:
            found[axis] = values
    if gender_split and "gender" not in found:
        found["gender"] = ["men", "women"]
    if (
        "gender" in found
        and len(found["gender"]) > 1
        and not (gender_split or compare or total or has("separately|respectively"))
    ):
        return clarify(
            "Should I show separate figures by gender or the combined total?"
        )
    # The college-age population describes a GER denominator, not colleges.
    cohort = has(
        r"college age(?:d)? (?:population|people|group|youth)|population aged 18 (?:to )?23|18 (?:to )?23 (?:year olds|age group|population)"
    )
    if cohort and pct and has("enrol+ed|enrol+ment|studying|attending"):
        q = re.sub(
            r"college age(?:d)? (?:population|people|group|youth)|population aged 18 (?:to )?23|18 (?:to )?23 (?:year olds|age group|population)",
            "ger",
            q,
        )
    if has("student teacher ratio|pupil teacher ratio") and not is_ptr:
        return decline()
    q, inds = capture(q, {k: p for k, p in IND.items() if k in cat.units})
    if (
        "GER" in inds
        and "Enrolment" in inds
        and (cohort or has("for (?:female |male )?students"))
    ):
        inds.remove("Enrolment")
    if not inds and "rank" in found:
        inds = ["Teachers"]
    if not inds and (
        "level" in found
        or (has("people|individuals") and has("attending|pursued|pursuing"))
    ):
        inds = ["Enrolment"]
    if has(r"institutions?") and not is_ptr and not inds:
        return clarify("Do you mean universities or colleges?")
    if len(inds) > 1:
        return clarify("Which measure should I use: " + " or ".join(inds) + "?")
    if inds:
        found["indicator"] = inds
    # A request to split a series must never fall back to its total.
    if (
        has(
            r"(?:social |by )(?:categor(?:y|ies)|groups?)|categor(?:y|ies) wise|by caste"
        )
        and "social" not in found
    ):
        return clarify("Which social category should I use?")
    if (
        has(r"by (?:education )?levels?|education levels|level wise|by programmes?")
        and "level" not in found
    ):
        return clarify("Which education levels should I compare?")
    if has(r"by (?:faculty )?ranks?|rank wise|by designation") and "rank" not in found:
        return clarify("Which teaching rank should I use?")
    if has(r"by (?:institution|attendance) (?:type|mode)|by mode") and is_ptr:
        return clarify("Which institutional scope and attendance mode should I use?")
    if (
        has(r"(?:state|location) wise|by (?:state|location)|each state|all states")
        and not rank
    ):
        return clarify("Which states should I compare, or do you want a ranking?")
    if inds == ["GER"] and "gender" in found:
        q = re.sub(phrase("population"), " ", q)
    if inds == ["Enrolment"] and has("enrol+ments?"):
        q = re.sub(phrase("participation"), " ", q)
    if re.search(
        phrase("assistant|associate|lecturers?|readers?|tutors?|demonstrators?"), q
    ):
        return clarify(
            "Do you mean the combined faculty rank reported by AISHE? Please specify the full rank."
        )
    if compare or change:
        q = re.sub(
            phrase(
                "above|below|minus|both|each|far|smaller|apart|benchmark|respectively"
            ),
            " ",
            q,
        )
        if inds == ["GER"]:
            q = re.sub(phrase("rates?|ratios?"), " ", q)
    if set(re.findall(r"\w+", q)) - NEUTRAL:
        return decline("unrecognized_terms")
    rewritten = False
    if previous and not inds and found:
        for k, v in previous.items():
            if k not in found and len(v) == 1 and k in FIELDS:
                found[k] = v
        rewritten = True
    if not found:
        return decline()
    if "indicator" not in found:
        return clarify("Please specify indicator.")
    ind = found["indicator"][0]
    if any(not set(found[k]) <= cat.domains[ind, k] for k in FIELDS[3:] if k in found):
        return decline("unsupported_dimensions")
    if points and cat.units[ind] != "%":
        return decline()
    if points and has("relative|percentage change|percent change"):
        return clarify(
            "Do you want a percentage-point gap or a relative percentage change?"
        )
    if pct and compare and not change and not points and not directional:
        return clarify(
            "Do you want the absolute difference or the percentage change from the first value?"
        )
    if (
        pct
        and not change
        and not directional
        and not (compare and len(years) == 2)
        and ind != "GER"
    ):
        return decline()
    if (
        has("either|or")
        and any(len(v) > 1 for v in found.values())
        and not (rank or compare)
    ):
        return clarify(
            "Which of the alternatives should I use, or should I compare them?"
        )
    if rank and change:
        return decline()
    if (
        trend
        and change
        and len(years) == 2
        and not has("trend|year wise|each year|yearly")
    ):
        trend = False
    if trend:
        if not years:
            found["year"] = cat.years
        elif len(years) <= 2 and ("since" in original or len(years) == 2):
            end = years[-1] if len(years) == 2 else cat.years[-1]
            found["year"] = [y for y in cat.years if years[0] <= y <= end]
            if len(found["year"]) < 2:
                return clarify("Which start and end years should I use?")
        elif len(years) < 2:
            return clarify("Which survey years should the trend cover?")
    if rank:
        if has("which year|which survey year|rank years"):
            found.setdefault("year", cat.years)
        elif "geo" not in found or (
            locations == ["All India"] and has("states?|territories|uts")
        ):
            pool = cat.geos - {"All India"}
            if has("states?") and not has("uts?|territor(?:y|ies)"):
                pool = pool - TERRITORIES
            elif has("uts?|territor(?:y|ies)") and not has("states?"):
                pool = pool & TERRITORIES
            found["geo"] = sorted(pool)
    if "geo" not in found:
        return clarify(
            "Please specify state or All India"
            + (", survey year" if "year" not in found else "")
            + "."
        )
    if "year" not in found:
        return clarify("Please specify survey year.")
    if is_ptr and has("regular") and not found.get("attendance"):
        return clarify(
            "Should PTR include regular students only or regular and distance students?"
        )
    if ind == "Enrolment" and found.get("social") == [ALL]:
        found.pop("social")
        social_total = "level" not in found
    else:
        social_total = False
    defaults = cat.defaults(ind, found)
    if defaults is None:
        return decline("unsupported_dimensions")
    if headline and any(k in found and found[k] != v for k, v in defaults.items()):
        return decline("unsupported_dimensions")
    required = defaults | found | {"unit": [cat.units[ind]]}
    varying = [k for k, v in required.items() if len(v) > 1]
    if len(varying) > 1:
        labels = {
            "geo": "location",
            "year": "survey year",
            "rank": "faculty rank",
            "social": "social group",
            "level": "education level",
        }
        return clarify(
            "Should I compare by "
            + " or ".join(labels.get(k, k) for k in varying)
            + "?"
        )
    axis = varying[0] if varying else ""
    if (
        axis == "year"
        and len(years) == 2
        and not (trend or compare or change or rank)
        and has("through|till|until|from")
    ):
        return clarify(
            "Do you want each year's figures or the change between the endpoints?"
        )
    if len(found["geo"]) > 1 and "All India" in found["geo"] and (total or not compare):
        return decline()
    if (rank or compare or change or total) and not axis:
        if total and not change and not compare and not rank and not has("sum"):
            total = False
        else:
            return clarify("Which two groups, places or years should I compare?")
    if trend and axis != "year":
        return decline()
    if directional or (change and axis != "year" and pct and has("from|relative to")):
        if rank or trend or total or len(required[axis]) != 2:
            return clarify("Which two values should I compare?")
        # Locate the reference phrase independently of mention order. In
        # 'above B was A' the first mention is the baseline, unlike 'A above B'.
        relation = re.search(
            phrase("above|below|minus|than|relative to|compared with|compared to|vs"),
            original,
        )
        if axis == "year":
            relation = re.search(
                phrase(
                    "above|below|minus|than|relative to|compared with|compared to|vs"
                ),
                source,
            )
            before = dates(source[: relation.start()])[1] if relation else years
        else:
            patterns = names if axis == "geo" else GROUPS[axis]
            before = (
                capture(original[: relation.start()], patterns)[1]
                if relation
                else required[axis]
            )
        if (relation and not before) or (
            axis != "year"
            and not relation
            and has("from")
            and change
            and not capture(original.split("from", 1)[0], patterns)[1]
        ):
            required[axis] = required[axis][::-1]
        operation = "relative" if pct and not points else "directed"
        return Plan(
            found,
            required,
            operation,
            standalone=question,
            axis=axis,
            headline=headline,
            social_total=social_total,
        )
    if change and (axis != "year" or len(years) != 2):
        return decline()
    if total and (
        axis not in ("geo", "gender", "level")
        or ind in ("GER", "GPI", "PTR")
        or any(x in required[axis] for x in (BOTH, "All levels", "All India"))
    ):
        return decline("non_additive")
    operation = "compare" if axis else ""
    if rank:
        operation = "rank"
    elif trend:
        operation = "trend"
    elif total:
        operation = "sum"
    elif pct and (change or compare) and not points:
        operation = "percent"
    elif change:
        operation = "change"
    elif has("difference|gap"):
        operation = "difference"
    if operation in ("percent", "change") and years != sorted(years):
        return clarify("Which survey year is the starting year?")
    standalone = (
        " ".join([operation, *(v for vs in required.values() for v in vs)]).strip()
        if rewritten
        else question
    )
    return Plan(
        found,
        required,
        operation,
        "",
        standalone,
        rewritten,
        axis,
        limit,
        asc,
        headline,
        social_total,
    )


def matches(row, filters):
    return all(row.get(k) in values for k, values in filters.items())


def calculate(rows, op):
    if not op or op in ("rank", "trend"):
        return ""
    different = [k for k in FIELDS if len({r.get(k) for r in rows}) > 1]
    if (
        len(rows) < 2
        or len(different) != 1
        or different[0] == "indicator"
        or len({r["unit"] for r in rows}) != 1
    ):
        raise ValueError("Incompatible inputs")
    axis = different[0]
    if len(set(r[axis] for r in rows)) != len(rows):
        raise ValueError("Duplicate operands")
    a = rows[0]
    values = [Decimal(r["value"]) for r in rows]
    unit = "percentage points" if a["unit"] == "%" else a["unit"]
    if op == "sum":
        if (
            axis not in ("geo", "level", "gender")
            or a["indicator"] in ("GER", "GPI", "PTR")
            or any(r[axis] in ("All India", BOTH, "All levels") for r in rows)
        ):
            raise ValueError("Non-additive")
        return f"Sum: {sum(values)} {unit}."
    if len(rows) != 2:
        if op == "compare":
            return ""
        raise ValueError("Expected two operands")
    x, y = values
    if op in ("relative", "directed"):
        delta = x - y
        if op == "relative":
            if not y:
                raise ValueError("Zero baseline")
            delta = (100 * delta / y).quantize(Decimal(".01"), rounding=ROUND_HALF_UP)
            unit = "%"
        title = "Relative difference" if op == "relative" else "Difference"
        direction = "above" if x > y else "below" if x < y else "equal to"
        gap = f"{abs(delta)}{'' if unit == '%' else ' '}{unit}"
        return f"{title}: {gap}. {a[axis]} was {direction} {rows[1][axis]}."
    if op in ("change", "percent"):
        if axis != "year" or rows[0]["year"] >= rows[1]["year"]:
            raise ValueError("Invalid direction")
        if op == "percent":
            if x == 0:
                raise ValueError("Zero baseline")
            pct = ((y - x) * 100 / x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            return f"Percentage change: {pct}%."
        return f"Change: {y - x} {unit}."
    if op in ("compare", "difference"):
        return f"Difference: {abs(x - y)} {unit}."
    raise ValueError("Unknown operation")
