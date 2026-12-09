#!/usr/bin/env python3
"""Working days by state (the Case Room, Phase 2): the public holidays a state notified for a year, so that a clock
counted in working days - the Code on Wages, 2019, s.17(2): wages within two working days - moves where a holiday
falls. Standard library only.

A working day is Monday to Friday, as shared/cases.py's working_days_after counts it, less the public holidays of the
state the employee works in. Saturdays never count, whatever a state does with its second and fourth Saturdays.

    CALENDARS   each state of the case set (Karnataka, Maharashtra, Tamil Nadu, Delhi, Gujarat) and Uttar Pradesh (the
                report's fixed-term contrast), for 2026 and 2027: the holidays as the official list prints them (the
                date, the day the list writes beside it, the name), what the list leaves out and why, and its source
    SOURCES     each list's source: the state government's notification or gazette of public holidays for the year,
                or for Delhi the Government of India's list (DoPT) for its offices at Delhi; the URL, and the day it
                was read (READ). A list not yet published names the page that was checked instead

A YEAR NOT YET PUBLISHED counts the three national holidays alone (26 January, 15 August, 2 October), and says so: a
state holiday it cannot see makes the true date later, never earlier. The same holds for a state with no list here, or
a case that names no state. The national holidays count in every state and every year.

WHAT A LIST LEAVES OUT. A holiday for banks alone (the annual closing of accounts on 1 April), a district's own
holidays (Kodagu's), a holiday for state offices only that is not among the public holidays the notification declares
(Maharashtra's Bhaubeej), and a holiday a later order is reported to have added but no official copy of which was read
(Karnataka's 26 October 2026): each is named in left_out, never counted. Counting fewer holidays can only make a due
date earlier than the true one, which is the safe side of a wage clock.

    python shared/ff_calendar.py --selftest        (from deploy/; standard library only)
    python shared/ff_calendar.py --table           every list as a person reviews it
"""
from __future__ import annotations

import re
import sys
from datetime import date, timedelta

READ = "2026-10-26"                     # the day every list and page below was read
NATIONAL = (("01-26", "Republic Day"), ("08-15", "Independence Day"), ("10-02", "Mahatma Gandhi's Birthday"))
PUBLISHED, UNPUBLISHED, NO_LIST = "published", "not published", "no list"
YEARS = (2026, 2027)

SOURCES: dict[str, dict] = {
    "ka_2026": {"by": "the Government of Karnataka",
                "who": "Government of Karnataka, Department of Personnel and Administrative Reforms (State Protocol), "
                       "Notification-I No. ಸಿಆಸುಇ 16 ಹೆಚ್ ಹೆಚ್ಎಲ್ 2025 of 17 November 2025, the general holidays of "
                       "2026",
                "url": "https://ksrsac.karnataka.gov.in/pluggins/2026%20GoK%20Holidays.pdf",
                "where": "the copy the Karnataka State Remote Sensing Applications Centre, a Government of Karnataka "
                         "body, publishes: dpar.karnataka.gov.in served an expired certificate on the day it was read"},
    "ka_2027": {"who": "the page that carries Karnataka's 2026 notification, checked for a 2027 one",
                "url": "https://ksrsac.karnataka.gov.in/calendar.aspx"},
    "mh_2026": {"by": "the Government of Maharashtra",
                "who": "Maharashtra Government Gazette Extraordinary, Part I-M, No. 184 of 8 December 2025: General "
                       "Administration Department notification No. PHD-1125/C.R.199/Japuk (29) of 5 December 2025, "
                       "Public Holidays, 2026",
                "url": "https://cdnbbsr.s3waas.gov.in/s3429755aee8315d65da3f92a3b22f6246/uploads/2025/12/"
                       "20251226646428133.pdf",
                "where": "the gazette as the Divisional Commissioner, Nagpur publishes it"},
    "mh_2027": {"who": "the Divisional Commissioner, Nagpur's holiday page, checked for a 2027 notification",
                "url": "https://divcomnagpur.maharashtra.gov.in/en/notice/local-holidays-2025/"},
    "tn_2026": {"by": "the Government of Tamil Nadu",
                "who": "Government of Tamil Nadu, G.O.(Ms.) No.708, Public (Miscellaneous) Department, 11 November "
                       "2025: public holidays under the Negotiable Instruments Act, 1881 for 2026",
                "url": "https://www.tn.gov.in/sites/default/holidays/public_e_708_2025.pdf"},
    "tn_2027": {"who": "the Government of Tamil Nadu's holiday page, checked for a 2027 order",
                "url": "https://www.tn.gov.in/holiday.php"},
    "dl_2026": {"by": "the Government of India for its offices at Delhi",
                "who": "Government of India, Department of Personnel and Training, O.M. F. No. 12/2/2023-JCA of 3 July "
                       "2025, Annexure-I: the holidays of the Central Government's administrative offices at Delhi and "
                       "New Delhi in 2026",
                "url": "https://cgca.gov.in/ccadl/list-of-holiday",
                "where": "the list as the Principal Controller of Communication Accounts, Delhi, a Government of India "
                         "office, publishes it: the DoPT site's search no longer finds the O.M. of July 2025"},
    "dl_2027": {"by": "the Government of India for its offices at Delhi",
                "who": "Government of India, Department of Personnel and Training, O.M. F. No. 12/2/2023-JCA of July "
                       "2026 (published on dopt.gov.in on 17 July 2026), Annexure-I: the holidays of the Central "
                       "Government's administrative offices at Delhi and New Delhi in 2027",
                "url": "https://master-dopt.digifootprint.gov.in/static/uploads/2026/08/"
                       "2ffd159748162a48c025f7e6ca5807d5.pdf"},
    "gj_2026": {"by": "the Government of Gujarat",
                "who": "Government of Gujarat, General Administration Department, notification No. "
                       "GS/22/2025/JSR/2025/509/GH of 27 November 2025, Part I, Public Holidays, 2026",
                "url": "https://gad.gujarat.gov.in/personnel/Images/pdf/general_holidays_2026.pdf"},
    "gj_2026_bakrid": {"who": "Government of Gujarat, General Administration Department, notification No. "
                              "GS/22/2025/JSR/2025/509/GH of 22 May 2026: Eid-Ul-Adha moved to 28 May 2026",
                       "url": "https://gad.gujarat.gov.in/personnel/Images/pdf/"
                              "change_in_eid-ul-adha_bakri_eid_to_28th_may_onwards.pdf"},
    "gj_2027": {"who": "the Government of Gujarat's holiday page, checked for a 2027 notification",
                "url": "https://gad.gujarat.gov.in/personnel/holiday"},
    "up_2026": {"by": "the Government of Uttar Pradesh",
                "who": "Government of Uttar Pradesh, Secretariat Administration Section-3: the public (gazetted) and "
                       "restricted holidays of 2026, printed 20 December 2025",
                "url": "https://up.gov.in/downloadmedia/siteContent/202603311653593952HOLIDAY-2026.pdf",
                "where": "the list the state portal's holiday calendar page carries"},
    "up_2027": {"who": "the Uttar Pradesh state portal's holiday calendar page, checked for a 2027 list",
                "url": "https://up.gov.in/en/page/holiday-calendar"},
}
for _s in SOURCES.values():
    _s["read"] = READ


def _published(source: str, days, left_out=(), note: str = "") -> dict:
    """A year's list as the source prints it: each holiday (YYYY-MM-DD, the day the list writes, the name)."""
    return {"status": PUBLISHED, "source": source, "holidays": tuple(days), "left_out": tuple(left_out), "note": note}


def _unpublished(source: str, note: str) -> dict:
    """A year whose list was not published when READ: source is the page checked."""
    return {"status": UNPUBLISHED, "source": source, "holidays": (), "left_out": (), "note": note}


BANKS_ONLY = "1 April 2026, the annual closing of accounts: a bank holiday only"
CALENDARS: dict[str, dict[int, dict]] = {
    "Karnataka": {
        2026: _published("ka_2026", (
            ("2026-01-15", "Thursday", "Uttarayana Punyakala, Makara Sankranti"),
            ("2026-01-26", "Monday", "Republic Day"),
            ("2026-03-19", "Thursday", "Ugadi"),
            ("2026-03-21", "Saturday", "Khutub-e-Ramzan"),
            ("2026-03-31", "Tuesday", "Mahaveera Jayanti"),
            ("2026-04-03", "Friday", "Good Friday"),
            ("2026-04-14", "Tuesday", "Dr B. R. Ambedkar Jayanti"),
            ("2026-04-20", "Monday", "Basava Jayanti, Akshaya Tritiya"),
            ("2026-05-01", "Friday", "Labour Day"),
            ("2026-05-28", "Thursday", "Bakrid"),
            ("2026-06-26", "Friday", "Last day of Moharram"),
            ("2026-08-15", "Saturday", "Independence Day"),
            ("2026-08-26", "Wednesday", "Eid-Milad"),
            ("2026-09-14", "Monday", "Varasiddhi Vinayaka Vrata"),
            ("2026-10-02", "Friday", "Gandhi Jayanti"),
            ("2026-10-20", "Tuesday", "Mahanavami, Ayudha Puja"),
            ("2026-10-21", "Wednesday", "Vijayadashami"),
            ("2026-11-10", "Tuesday", "Balipadyami, Deepavali"),
            ("2026-11-27", "Friday", "Kanakadasa Jayanti"),
            ("2026-12-25", "Friday", "Christmas")),
            left_out=("festivals on a Sunday, which the notification does not list: Maha Shivaratri (15 February), "
                      "Maharshi Valmiki Jayanti (25 October), Kannada Rajyotsava (1 November), Naraka Chaturdashi "
                      "(8 November); Mahalaya Amavasya (10 October) falls on a second Saturday",
                      "Kodagu district's own holidays (3 September, 18 October, 26 November)",
                      "26 October 2026: a later order is reported to make it a holiday in place of Valmiki Jayanti, "
                      "but no official copy of it was read")),
        2027: _unpublished("ka_2027", "no notification for 2027 was found; the 2026 one came out on 17 November 2025"),
    },
    "Maharashtra": {
        2026: _published("mh_2026", (
            ("2026-01-26", "Monday", "Republic Day"),
            ("2026-02-15", "Sunday", "Mahashivratri"),
            ("2026-02-19", "Thursday", "Chhatrapati Shivaji Maharaj Jayanti"),
            ("2026-03-03", "Tuesday", "Holi (second day)"),
            ("2026-03-19", "Thursday", "Gudhi Padwa"),
            ("2026-03-21", "Saturday", "Ramzan Id (Id-ul-Fitr)"),
            ("2026-03-26", "Thursday", "Ram Navami"),
            ("2026-03-31", "Tuesday", "Mahavir Janmakalyanak"),
            ("2026-04-03", "Friday", "Good Friday"),
            ("2026-04-14", "Tuesday", "Dr. Babasaheb Ambedkar Jayanti"),
            ("2026-05-01", "Friday", "Maharashtra Din; Buddha Pournima"),
            ("2026-05-28", "Thursday", "Bakri Id (Id-uz-Zuha)"),
            ("2026-06-26", "Friday", "Moharum"),
            ("2026-08-15", "Saturday", "Independence Day; Parsi New Year (Shahenshahi)"),
            ("2026-08-26", "Wednesday", "Id-e-Milad"),
            ("2026-09-14", "Monday", "Ganesh Chaturthi"),
            ("2026-10-02", "Friday", "Mahatma Gandhi Jayanti"),
            ("2026-10-20", "Tuesday", "Dasara"),
            ("2026-11-08", "Sunday", "Diwali Amavasya (Laxmi Pujan)"),
            ("2026-11-10", "Tuesday", "Diwali (Bali Pratipada)"),
            ("2026-11-24", "Tuesday", "Guru Nanak Jayanti"),
            ("2026-12-25", "Friday", "Christmas")),
            left_out=(BANKS_ONLY,
                      "Bhaubeej (11 November 2026): an additional holiday the same day's second notification gives "
                      "state offices and local bodies, not one of the public holidays declared")),
        2027: _unpublished("mh_2027", "no notification for 2027 was found; the 2026 one came out on 5 December 2025"),
    },
    "Tamil Nadu": {
        2026: _published("tn_2026", (
            ("2026-01-01", "Thursday", "New Year's Day"),
            ("2026-01-15", "Thursday", "Pongal"),
            ("2026-01-16", "Friday", "Thiruvalluvar Day"),
            ("2026-01-17", "Saturday", "Uzhavar Thirunal"),
            ("2026-01-26", "Monday", "Republic Day"),
            ("2026-02-01", "Sunday", "Thai Poosam"),
            ("2026-03-19", "Thursday", "Telugu New Year's Day"),
            ("2026-03-21", "Saturday", "Ramzan (Idu'l Fitr)"),
            ("2026-03-31", "Tuesday", "Mahaveer Jayanthi"),
            ("2026-04-03", "Friday", "Good Friday"),
            ("2026-04-14", "Tuesday", "Tamil New Year's Day; Dr. B. R. Ambedkar's Birthday"),
            ("2026-05-01", "Friday", "May Day"),
            ("2026-05-28", "Thursday", "Bakrid (Idul Azha)"),
            ("2026-06-26", "Friday", "Muharram (Yaom-E-Shahadath)"),
            ("2026-08-15", "Saturday", "Independence Day"),
            ("2026-08-26", "Wednesday", "Milad-un-Nabi (Prophet's Birthday)"),
            ("2026-09-04", "Friday", "Krishna Jayanthi"),
            ("2026-09-14", "Monday", "Vinayakar Chathurthi"),
            ("2026-10-02", "Friday", "Gandhi Jayanthi"),
            ("2026-10-19", "Monday", "Ayutha Pooja"),
            ("2026-10-20", "Tuesday", "Vijaya Dasami"),
            ("2026-11-08", "Sunday", "Deepavali"),
            ("2026-12-25", "Friday", "Christmas")),
            left_out=(BANKS_ONLY,)),
        2027: _unpublished("tn_2027", "the holiday page lists 2026 as its newest; the 2026 order came out on 11 "
                                      "November 2025"),
    },
    "Delhi": {
        2026: _published("dl_2026", (
            ("2026-01-26", "Monday", "Republic Day"),
            ("2026-03-04", "Wednesday", "Holi"),
            ("2026-03-21", "Saturday", "Id-ul-Fitr"),
            ("2026-03-26", "Thursday", "Ram Navami"),
            ("2026-03-31", "Tuesday", "Mahavir Jayanti"),
            ("2026-04-03", "Friday", "Good Friday"),
            ("2026-05-01", "Friday", "Buddha Purnima"),
            ("2026-05-27", "Wednesday", "Id-ul-Zuha (Bakrid)"),
            ("2026-06-26", "Friday", "Muharram"),
            ("2026-08-15", "Saturday", "Independence Day"),
            ("2026-08-26", "Wednesday", "Milad-un-Nabi or Id-e-Milad"),
            ("2026-09-04", "Friday", "Janmashtami (Vaishnava)"),
            ("2026-10-02", "Friday", "Mahatma Gandhi's Birthday"),
            ("2026-10-20", "Tuesday", "Dussehra"),
            ("2026-11-08", "Sunday", "Diwali (Deepavali)"),
            ("2026-11-24", "Tuesday", "Guru Nanak's Birthday"),
            ("2026-12-25", "Friday", "Christmas Day")),
            note="The Government of India's list for its offices at Delhi, as the case set's Delhi rule. The dates of "
                 "Id-ul-Fitr, Id-ul-Zuha, Muharram and Id-e-Milad may be moved by a later order on the sighting of "
                 "the moon (para 5.1 of the O.M.); the list holds the O.M.'s own."),
        2027: _published("dl_2027", (
            ("2027-01-26", "Tuesday", "Republic Day"),
            ("2027-03-10", "Wednesday", "Id-ul-Fitr"),
            ("2027-03-23", "Tuesday", "Holi"),
            ("2027-03-26", "Friday", "Good Friday"),
            ("2027-04-15", "Thursday", "Ram Navami"),
            ("2027-04-19", "Monday", "Mahavir Jayanti"),
            ("2027-05-17", "Monday", "Id-ul-Zuha (Bakrid)"),
            ("2027-05-20", "Thursday", "Budha Purnima"),
            ("2027-06-16", "Wednesday", "Muharram"),
            ("2027-08-15", "Sunday", "Independence Day; Milad-un-Nabi or Id-e-Milad"),
            ("2027-08-25", "Wednesday", "Janmashtami (Vaishnav)"),
            ("2027-10-02", "Saturday", "Mahatma Gandhi's Birthday"),
            ("2027-10-09", "Saturday", "Dussehra (Vijaya Dashmi)"),
            ("2027-10-29", "Friday", "Diwali (Deepavali)"),
            ("2027-11-14", "Sunday", "Guru Nanak's Birthday"),
            ("2027-12-25", "Saturday", "Christmas Day")),
            note="The Government of India's list for its offices at Delhi. The O.M. allows no substitute for a "
                 "holiday that falls on a weekly off (para 3.2)."),
    },
    "Gujarat": {
        2026: _published("gj_2026", (
            ("2026-01-14", "Wednesday", "Makar Sankranti"),
            ("2026-01-26", "Monday", "Republic Day"),
            ("2026-03-04", "Wednesday", "Holi 2nd Day - Dhuleti"),
            ("2026-03-19", "Thursday", "Chetichand"),
            ("2026-03-21", "Saturday", "Ramjan-Eid (Eid-Ul-Fitra)"),
            ("2026-03-26", "Thursday", "Shree Ram Navmi"),
            ("2026-03-31", "Tuesday", "Mahavir Janma Kalyanak"),
            ("2026-04-03", "Friday", "Good Friday"),
            ("2026-04-14", "Tuesday", "Dr. Baba Saheb Ambedkar's Birthday"),
            ("2026-05-28", "Thursday", "Eid-Ul-Adha (Bakri-Eid), moved from 27 May by the notification of 22 May 2026"),
            ("2026-06-26", "Friday", "Muharram (Ashoora)"),
            ("2026-08-15", "Saturday", "Independence Day; Parsi New Year Day - Pateti"),
            ("2026-08-26", "Wednesday", "Eid-e-Meeladunnabi"),
            ("2026-08-28", "Friday", "Raksha Bandhan"),
            ("2026-09-04", "Friday", "Janmashtami (Shravan Vad-8)"),
            ("2026-09-15", "Tuesday", "Samvatsari (Chaturthi Paksha)"),
            ("2026-10-02", "Friday", "Mahatma Gandhi's Birthday"),
            ("2026-10-20", "Tuesday", "Dusshera (Vijaya Dashmi)"),
            ("2026-10-31", "Saturday", "Sardar Vallabhbhai Patel's Birthday"),
            ("2026-11-10", "Tuesday", "Vikram Samvant New Year Day"),
            ("2026-11-11", "Wednesday", "Bhai Bij"),
            ("2026-11-24", "Tuesday", "Guru Nanak's Birthday"),
            ("2026-12-25", "Friday", "Christmas")),
            left_out=("festivals on a Sunday, which the notification does not list: Maha Shivratri (15 February), "
                      "Bhagvan Shree Parshuram Jayanti (19 April), Diwali (8 November)",),
            note="Amended by gj_2026_bakrid: Eid-Ul-Adha on 28 May 2026, and offices open on 27 May."),
        2027: _unpublished("gj_2027", "the holiday page lists 2026 as its newest; the 2026 notification came out on "
                                      "27 November 2025"),
    },
    "Uttar Pradesh": {
        2026: _published("up_2026", (
            ("2026-01-03", "Saturday", "Hazrat Ali's Birthday"),
            ("2026-01-26", "Monday", "Republic Day"),
            ("2026-02-15", "Sunday", "Mahashivratri"),
            ("2026-03-02", "Monday", "Holika Dahan"),
            ("2026-03-04", "Wednesday", "Holi"),
            ("2026-03-21", "Saturday", "Id-ul-Fitr"),
            ("2026-03-26", "Thursday", "Ram Navami"),
            ("2026-03-31", "Tuesday", "Mahavir Jayanti"),
            ("2026-04-03", "Friday", "Good Friday"),
            ("2026-04-14", "Tuesday", "Dr. Bhimrao Ambedkar's Birthday"),
            ("2026-05-01", "Friday", "Buddha Purnima"),
            ("2026-05-27", "Wednesday", "Id-uz-Zuha (Bakrid)"),
            ("2026-06-26", "Friday", "Muharram"),
            ("2026-08-15", "Saturday", "Independence Day"),
            ("2026-08-26", "Wednesday", "Id-e-Milad / Barawafat"),
            ("2026-08-28", "Friday", "Raksha Bandhan"),
            ("2026-09-04", "Friday", "Janmashtami"),
            ("2026-10-02", "Friday", "Mahatma Gandhi Jayanti"),
            ("2026-10-20", "Tuesday", "Dussehra (Mahanavami / Vijayadashami)"),
            ("2026-11-08", "Sunday", "Deepawali"),
            ("2026-11-09", "Monday", "Govardhan Puja"),
            ("2026-11-11", "Wednesday", "Bhaiyadooj / Chitragupt Jayanti"),
            ("2026-11-24", "Tuesday", "Guru Nanak Jayanti / Kartik Purnima"),
            ("2026-12-25", "Friday", "Christmas Day")),
            left_out=("1 April 2026, the annual closing of commercial banks' accounts: for banks and treasuries only",),
            note="The dates of the holidays the list marks with a star follow the local sighting of the moon."),
        2027: _unpublished("up_2027", "the holiday calendar page lists 2026 as its newest"),
    },
}
STATES = tuple(CALENDARS)


# ---------------------------------------------------------------------------------------------- reading the lists
def state_of(name) -> str | None:
    """The calendar's own spelling of a state's name, matched without regard to case or spacing; None when no list
    is held for it (or no state is named)."""
    key = " ".join(str(name or "").split()).lower()
    return next((s for s in CALENDARS if s.lower() == key), None)


def entry(state, year: int) -> dict | None:
    """A state's entry for a year, or None when the calendar holds none."""
    s = state_of(state)
    return CALENDARS[s].get(year) if s else None


def status(state, year: int) -> str:
    """published, not published, or no list (a state the calendar does not hold, or none named)."""
    e = entry(state, year)
    return e["status"] if e else NO_LIST


def national(year: int) -> dict[date, str]:
    """The three national holidays of a year, which count in every state."""
    return {date.fromisoformat(f"{year}-{md}"): name for md, name in NATIONAL}


def holidays(state, year: int) -> dict[date, str]:
    """The days a count skips in a year besides Saturdays and Sundays: the state's published list, and always the
    three national holidays. A year not yet published, or a state with no list, counts the national holidays alone."""
    out = national(year)
    e = entry(state, year)
    if e and e["status"] == PUBLISHED:
        out.update({date.fromisoformat(d): name for d, _, name in e["holidays"]})
    return out


def is_working_day(day: date, state=None) -> bool:
    return day.weekday() < 5 and day not in holidays(state, day.year)


def counted(day: date, n: int, state=None) -> dict:
    """The n-th working day after `day` (Monday to Friday, less the state's holidays), with what the count skipped:
    {due, skipped: [(date, name)] for each holiday that fell on a weekday in between, years: {year: status}}."""
    d, left, skipped, years = day, n, [], {}
    while left:
        d += timedelta(days=1)
        years.setdefault(d.year, status(state, d.year))
        if d.weekday() >= 5:
            continue
        name = holidays(state, d.year).get(d)
        if name:
            skipped.append((d, name))
            continue
        left -= 1
    return {"due": d, "skipped": skipped, "years": years}


def working_days_after(day: date, n: int, state=None) -> date:
    """The n-th working day after `day` in the state: shared/cases.py's count, less the state's public holidays."""
    return counted(day, n, state)["due"]


def _when(d: date) -> str:
    return f"{d.day} {d:%B %Y}"


def cite(state, got: dict) -> str:
    """One line a clock carries: the calendar its working days were counted on, and the holidays it skipped."""
    s = state_of(state)
    if s is None:
        line = "counted on the national holidays alone: " + (f"no holiday list is held for {state}" if state else
                                                             "the case names no state")
    else:
        years = sorted(got["years"])
        mine = [str(y) for y in years if got["years"][y] == PUBLISHED]
        line = f"counted on {s}'s public holidays for {', '.join(mine)}" if mine else \
            f"counted on the national holidays alone for {s}"
        late = [str(y) for y in years if got["years"][y] == UNPUBLISHED]
        if late:
            line += f"; its list for {', '.join(late)} is not yet published, so the national holidays alone"
    if got["skipped"]:
        line += "; skipped: " + ", ".join(f"{_when(d)}, {name}" for d, name in got["skipped"])
    return line


def notes(state, got: dict) -> list[str]:
    """What a result says about its count: each year's list, by whom it was notified, or why the national holidays
    alone were counted; then the holidays skipped. A note names no URL, notification number or reading date (SOURCES
    holds them): a statement prints its notes, and a figure there must be one the reader needs."""
    s, out = state_of(state), []
    for year in sorted(got["years"]):
        e = entry(state, year)
        if s is None:
            out.append(f"No holiday list is held for {state or 'a case that names no state'}: only the three national "
                       f"holidays are counted, so a state holiday in between makes the true date later, never "
                       f"earlier.")
        elif e["status"] == PUBLISHED:
            out.append(f"Working days are Monday to Friday less {s}'s public holidays for {year}, as "
                       f"{SOURCES[e['source']]['by']} notified them (shared/ff_calendar.py holds the list and its "
                       f"source).")
        else:
            out.append(f"{s}'s list for {year} was not published when it was looked for: only the three national "
                       f"holidays are counted for {year}, so a state holiday in between makes the true date later, "
                       f"never earlier.")
    if got["skipped"]:
        out.append("Skipped as holidays: " + "; ".join(f"{_when(d)} ({name})" for d, name in got["skipped"]) + ".")
    return list(dict.fromkeys(out))


def table() -> str:
    """Every list as a person reviews it: its source, its holidays on a weekday, and what it leaves out."""
    out = [f"Working days by state: Monday to Friday less the public holidays below, each list read on {READ}.", ""]
    for state, years in CALENDARS.items():
        for year, e in years.items():
            src = SOURCES[e["source"]]
            out.append(f"{state} {year}: {e['status']}. {src['who']}")
            out.append(f"    {src['url']}" + (f" ({src['where']})" if src.get("where") else ""))
            if e["status"] == UNPUBLISHED:
                out.append(f"    {e['note']}: the national holidays alone are counted")
                continue
            week = [f"{d} {name}" for d, day, name in e["holidays"] if day not in ("Saturday", "Sunday")]
            out.append(f"    {len(e['holidays'])} holidays, {len(week)} on a weekday: " + "; ".join(week))
            out += [f"    left out: {x}" for x in e["left_out"]]
            if e["note"]:
                out.append(f"    note: {e['note']}")
    return "\n".join(out)


# ---------------------------------------------------------------------------------------------- the selftest
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def selftest() -> int:
    failures = []

    def check(ok: bool, what: str) -> None:
        print(("ok    " if ok else "FAIL  ") + what)
        if not ok:
            failures.append(what)

    url = re.compile(r"^https://[^\s]+$")
    for key, s in SOURCES.items():
        check(bool(url.match(s["url"])) and bool(s["who"]) and s["read"] == READ, f"source {key}: who, https URL, read")
    for state in ("Karnataka", "Maharashtra", "Tamil Nadu", "Delhi", "Gujarat", "Uttar Pradesh"):
        check(set(CALENDARS.get(state, {})) == set(YEARS), f"{state}: an entry for 2026 and for 2027")
    for state, years in CALENDARS.items():
        for year, e in years.items():
            where = f"{state} {year}"
            check(e["status"] in (PUBLISHED, UNPUBLISHED) and e["source"] in SOURCES, f"{where}: a status and a source")
            if e["status"] == UNPUBLISHED:
                check(not e["holidays"] and bool(e["note"]), f"{where}: not published, and says why")
                continue
            days = [d for d, _, _ in e["holidays"]]
            check(len(days) == len(set(days)) and bool(SOURCES[e["source"]].get("by")),
                  f"{where}: no date twice, and who notified it named for the notes")
            wrong = [(d, day) for d, day, _ in e["holidays"]
                     if date.fromisoformat(d).year != year or DAYS[date.fromisoformat(d).weekday()] != day]
            check(not wrong, f"{where}: every date is in {year} and on the day the list writes beside it {wrong or ''}")
            missing = [d for d in national(year) if d.weekday() < 5 and d.isoformat() not in days]
            check(not missing, f"{where}: the national holidays that fall on a weekday are listed")
    d = date.fromisoformat
    check(working_days_after(d("2026-12-24"), 2, "Karnataka") == d("2026-12-29"),
          "Karnataka: Thursday 24 December 2026 + 2 working days = Tuesday 29 December (Christmas skipped)")
    check(working_days_after(d("2026-12-24"), 2, "Maharashtra") == d("2026-12-29"), "Maharashtra: Christmas too")
    check(working_days_after(d("2026-10-19"), 2, "Karnataka") == d("2026-10-23"),
          "Karnataka: Monday 19 October 2026 + 2 = Friday 23 October (Mahanavami and Vijayadashami skipped)")
    check(working_days_after(d("2026-10-19"), 2, "Tamil Nadu") == d("2026-10-22"),
          "Tamil Nadu: 19 October 2026 + 2 = 22 October (Vijaya Dasami on 20 October skipped)")
    check(working_days_after(d("2026-11-09"), 2, "Gujarat") == d("2026-11-13"),
          "Gujarat: 9 November 2026 + 2 = 13 November (the new year and Bhai Bij skipped)")
    check(working_days_after(d("2027-03-22"), 2, "Delhi") == d("2027-03-25"), "Delhi 2027: Holi on 23 March skipped")
    k27 = counted(d("2027-01-25"), 2, "Karnataka")
    check(k27["due"] == d("2027-01-28") and k27["years"] == {2027: UNPUBLISHED}
          and "not published" in " ".join(notes("Karnataka", k27)),
          "Karnataka 2027 is not published: the national holidays alone (26 January skipped), and the note says so")
    check(working_days_after(d("2026-12-04"), 2, "Kerala") == d("2026-12-08") and state_of("Kerala") is None
          and "No holiday list is held for Kerala" in notes("Kerala", counted(d("2026-12-04"), 2, "Kerala"))[0],
          "a state with no list: the national holidays alone, and said")
    check(working_days_after(d("2026-12-31"), 2, "Karnataka") == d("2027-01-04")
          and counted(d("2026-12-31"), 2, "Karnataka")["years"] == {2027: UNPUBLISHED},
          "a count across the year counts each day on its own year's list")
    check(state_of(" tamil  nadu ") == "Tamil Nadu" and status("Delhi", 2027) == PUBLISHED, "names matched loosely")
    christmas = counted(d("2026-12-24"), 2, "Karnataka")
    check("Christmas" in cite("Karnataka", christmas), "the clock's line names the holiday it skipped")
    said = " ".join(notes("Karnataka", christmas) + [cite("Karnataka", christmas)])
    check("http" not in said and READ not in said and "16" not in said,
          "the notes name no URL, reading date or notification number: a statement prints them")
    print(f"{len(failures)} failed" if failures else
          f"{sum(len(y) for y in CALENDARS.values())} lists for {len(CALENDARS)} states, each with its source; "
          f"{sum(e['status'] == UNPUBLISHED for y in CALENDARS.values() for e in y.values())} not yet published")
    return 1 if failures else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--table"]:
        sys.stdout.reconfigure(encoding="utf-8")
        print(table())
        sys.exit(0)
    if sys.argv[1:] != ["--selftest"]:
        print("usage: python shared/ff_calendar.py --selftest | --table", file=sys.stderr)
        sys.exit(2)
    sys.exit(selftest())
