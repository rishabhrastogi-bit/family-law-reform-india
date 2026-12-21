#!/usr/bin/env python3
"""Build every page of the FLRN website from the files in content/.

    python3 scripts/build_site.py                 build the site into the repo root
    python3 scripts/build_site.py --check         check the content files, write nothing
    python3 scripts/build_site.py --out DIR --ext build a copy whose links end in .html

Edit the files in content/, then run this. Never edit the .html files in the root:
they are overwritten. Run it a second time and it must print "changed: nothing".

    content/judgments.json   every ruling (the only source for ruling cards)
    content/timeline.json, petitions.json, coalition.json, advocates.json, updates.json
    content/home.json        the climb, the "what do you need" chooser, the reforms table
    content/pages/*.html     the text of the other pages

Text in the content files can use these short codes:
    {{r:ruling-id}}  link to a ruling      {{n}}       how many rulings there are
    {{i:icon-name}}  an icon               {{n:498a}}  how many rulings on one topic
    {{sig}}          total signatures      {{pet}}     how many petitions

Standard library only.
"""
import argparse
import datetime
import hashlib
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content")
TODAY = datetime.date.today().isoformat()
MONTHS = "January February March April May June July August September October November December".split()


def load(name):
    with open(os.path.join(CONTENT, name), encoding="utf-8") as f:
        return f.read() if name.endswith(".html") else json.load(f)


SITE = load("site.json")
URL = SITE["url"]
RULINGS = load("judgments.json")
TIMELINE = load("timeline.json")
PETITIONS = load("petitions.json")
COALITION = load("coalition.json")
ADVOCATES = load("advocates.json")
UPDATES = load("updates.json")
HOME = load("home.json")
BY_ID = {r["id"]: r for r in RULINGS}

TOPICS = [
    {"key": "498a", "slug": "498a-judgments", "nav": "498A and false cases",
     "title": "498A & False Case Judgments — Supreme Court and High Courts",
     "h1": "498A, domestic violence and false case judgments",
     "desc": "Supreme Court and High Court judgments on misuse of Section 498A (now Section 85 BNS), vague dowry FIRs, "
             "quashing, and Domestic Violence Act limits.",
     "lead": "Vague dowry complaints against a whole family, quashing of FIRs and chargesheets, and the limits of the "
             "Domestic Violence Act.",
     "body": ["Section 498A of the Indian Penal Code, now Sections 85 and 86 of the Bharatiya Nyaya Sanhita, punishes "
              "cruelty to a married woman by her husband or his relatives. The Supreme Court has upheld the law, but it "
              "has also warned many times that vague, general allegations against a husband’s whole family can turn a "
              "protective law into a tool for harassment.",
              "These rulings quash FIRs and chargesheets built on sweeping allegations, protect distant and elderly "
              "relatives, set arrest safeguards, mark the limits of the Domestic Violence Act, and hold that a false "
              "criminal complaint can itself be cruelty against the husband."]},
    {"key": "custody", "slug": "child-custody-judgments", "nav": "Child custody",
     "title": "Child Custody & Shared Parenting Judgments in India",
     "h1": "Child custody and shared parenting judgments",
     "desc": "Indian court judgments on child custody, visitation, parenting time, shared parenting and parental "
             "alienation, with links to the full judgments.",
     "lead": "Custody, visits and parenting time, parental alienation, and a child’s right to a relationship with both "
             "parents.",
     "body": ["In Indian custody cases the deciding test is the welfare of the child, not the rights of either parent. "
              "Courts have increasingly said that welfare usually means keeping both parents meaningfully involved: a "
              "parent ‘cannot be a guest in a child’s life’, and anger between the parents is not by itself a reason to "
              "deny access.",
              "These rulings cover custody and visits, shared parenting and parenting-time guidelines, parental "
              "alienation, habeas corpus for children, moving a child abroad, and enforcing visit orders, including "
              "contempt for breaking them."]},
    {"key": "maintenance", "slug": "maintenance-judgments", "nav": "Maintenance and alimony",
     "title": "Maintenance & Alimony Judgments — Supreme Court, High Courts",
     "h1": "Maintenance and alimony judgments",
     "desc": "Judgments on interim maintenance, permanent alimony and Section 125 CrPC (now Section 144 BNSS) claims, "
             "including earning capacity and concealed income.",
     "lead": "How the amount is fixed, and when a claim is cut or refused because of earning capacity, desertion or "
             "hidden income.",
     "body": ["Maintenance claims in India arise under Section 125 of the Code of Criminal Procedure (now Section 144 of "
              "the Bharatiya Nagarik Suraksha Sanhita), Sections 24 and 25 of the Hindu Marriage Act, and the Domestic "
              "Violence Act. In Rajnesh v. Neha (2020) the Supreme Court laid down guidelines that apply across these "
              "laws, including sworn disclosure of income and assets by both sides.",
              "Maintenance is meant to secure a reasonable standard of living, not to punish. These rulings cover how "
              "interim and permanent amounts are fixed, the weight given to a spouse’s qualifications and earning "
              "capacity, the effect of hiding income, maintenance for husbands, and the limits on claims against "
              "in-laws."]},
    {"key": "perjury", "slug": "perjury-340-judgments", "nav": "Perjury and Section 340",
     "title": "Perjury & Section 340 CrPC Judgments — False Affidavits",
     "h1": "Perjury and Section 340 judgments",
     "desc": "Judgments on false affidavits and perjury in family cases, and the procedure under Section 340 CrPC (now "
             "Section 379 BNSS) for prosecuting false evidence.",
     "lead": "False affidavits and false evidence in court, and how to ask for a prosecution under Section 340 CrPC (now "
             "Section 379 BNSS).",
     "body": ["Filing a false affidavit or giving false evidence in court is a criminal offence. Under Section 340 of the "
              "Code of Criminal Procedure, now Section 379 of the Bharatiya Nagarik Suraksha Sanhita, the court where it "
              "happened can make a written complaint to a magistrate, after a preliminary inquiry if it considers one "
              "necessary.",
              "In family cases this most often arises when someone hides income, employment or earlier proceedings to win "
              "or resist maintenance. These rulings cover when a false statement is serious enough to prosecute (a "
              "deliberate false assertion, not a mere contradiction), the order in which a Section 340 application must "
              "be heard, time limits for deciding it, and costs for delay."]},
    {"key": "divorce", "slug": "divorce-cruelty-judgments", "nav": "Divorce and procedure",
     "title": "Divorce, Cruelty & Court Procedure Judgments — India",
     "h1": "Divorce, cruelty and court procedure judgments",
     "desc": "Judgments on divorce for cruelty and desertion, irretrievable breakdown, waiving the cooling-off period, "
             "Arnesh Kumar arrest safeguards and court procedure.",
     "lead": "Divorce for cruelty and desertion, marriages that have broken down, arrest safeguards, and how family "
             "court cases are run.",
     "body": ["These rulings show how family disputes are decided and run: divorce on grounds of cruelty and desertion, "
              "the Supreme Court’s power under Article 142 to dissolve a marriage that has irretrievably broken down, and "
              "when the six-month cooling-off period for mutual consent divorce can be waived.",
              "They also cover arrest safeguards in matrimonial cases (Arnesh Kumar and the cases enforcing it, including "
              "compensation and contempt for illegal arrests), jurisdiction, mediated settlements, evidence such as "
              "recorded calls, and directions to speed up family court cases."]},
]
TOPIC = {t["key"]: t for t in TOPICS}

# slug: (title, description, heading, line under it, view of the artwork, menu group)
# The view is the point of the picture to look at, in its own pixels (1672 x 1020), and how far to zoom in.
PAGES = {
    "index": ("Family Law Reform Network India — 498A & Custody Judgments",
              "Verified Indian court judgments on 498A misuse, child custody, shared parenting and maintenance, plus "
              "petitions, advocates and court VC links.", "", "", None, "home"),
    "judgments": ("Family Law Judgments India: 498A, Custody, Maintenance",
                  "Search {{n}} Supreme Court and High Court rulings on 498A, child custody, maintenance, perjury and "
                  "divorce. Save the ones you need and print them for court.",
                  "{{n}} rulings. Find yours.",
                  "Search by name, court, section or a plain word such as ‘alienation’. Save the ones you need and print "
                  "them.", (1325, 299, 1.7), "judgments"),
    "case-file": ("My case file", "The rulings you saved, with your own notes, ready to print.", "My case file",
                  "The rulings you saved, with your own notes. Kept on this device only.", (1062, 339, 2.4), "judgments"),
    "legal-roadmap": ("Family Court Process in India: Step-by-Step Legal Roadmap",
                      "Each step of a family court case in India, for a husband and for a wife: mediation, custody, "
                      "maintenance, protection and divorce, with time, cost and how to file yourself.",
                      "Know the road before you start",
                      "What each step is, how long it takes, what it costs, and how to do it yourself. One path for a "
                      "husband, one for a wife.", (1065, 484, 1.7), "help"),
    "police-at-your-door": ("Police at Your Door in a 498A Case: Rights and What to Ask",
                            "Five questions to ask if police come about a 498A case, what to say, what to do right now, "
                            "and your rights on arrest, notice, bail and silence.",
                            "If police come to your door",
                            "Stay calm. You have rights, and the police have rules to follow.", "alert", "help"),
    "evidence-in-court": ("Section 63 BSA Certificate & WhatsApp Evidence in Family Court",
                          "How to get WhatsApp chats, recordings and videos accepted in court: the Section 63 "
                          "certificate, hash values, exhibits and cross-examination. Includes a free hash tool.",
                          "Make your proof count",
                          "Good evidence is often rejected because it was handed in the wrong way. This is the right way.",
                          (1062, 339, 2.3), "help"),
    "draft-with-ai": ("Draft a Family Court Petition with AI, Safely (India)",
                      "How to draft a divorce, custody or maintenance petition with AI without filing a fake case. Five "
                      "rules, a prompt builder and tools made for Indian law.",
                      "Draft with AI. Check like a lawyer.",
                      "AI can write a first draft of your petition in minutes. It can also invent cases that do not exist.",
                      (1085, 414, 2.6), "help"),
    "court-tools": ("eCourts Guide: E-Filing, Case Status & Video Hearings",
                    "Use India’s online courts: attend by video, e-file a case, find your judge and track your case "
                    "status on the official eCourts portals.",
                    "India’s courts are online", "Attend by video, file from home, find your judge and follow your case.",
                    (1240, 774, 1.6), "help"),
    "court-vc-links": ("Court VC Links: All-India District Court & Delhi Judges",
                       "Find the official video conferencing link for district courts across India, and for Delhi "
                       "judges by name. Checked every week.",
                       "Find your court’s video link", "Choose your state, then your court. In Delhi, go straight to your "
                       "judge.", (900, 884, 1.25), "vc"),
    "timeline": ("Timeline: 498A and Custody Law Reform in India, 1890 to Today",
                 "How family law reform in India got here: protests and petitions, court rulings, what Parliament did and "
                 "did not do, and the human cost, year by year.",
                 "How we got here", "From an 1890 Act that still decides custody, to the rulings of this year: people, "
                 "courts, Parliament and the cost.", (1075, 774, 1.2), "movement"),
    "petitions": ("Petitions for Family Law Reform in India",
                  "{{pet}} petitions on 498A, shared parenting, maintenance and gender-neutral laws in India, from 2011 to "
                  "today. Sign the open ones.",
                  "{{sig}} signatures so far",
                  "Petitions this movement has filed since 2011. Sign the ones that speak for you.",
                  (1072, 639, 1.9), "movement"),
    "coalition": ("Coalition: Men’s Rights & Shared Parenting Groups in India",
                  "Organisations and pages working on 498A reform, shared parenting and gender-neutral family law in "
                  "India, with links to each one.",
                  "Nobody climbs alone", "{{coal}} organisations and voices working for fair family law in India, with a link "
                  "to each one.", (1088, 914, 1.6), "movement"),
    "advocates": ("Family Law Advocates in India Who Speak Out on Reform",
                  "Advocates and legal voices who speak publicly on 498A misuse, shared parenting and gender-neutral "
                  "family law in India.",
                  "Advocates who speak out", "Lawyers and legal voices who have publicly taken a stand on family law reform.",
                  (1190, 274, 1.25), "movement"),
    "updates": ("Family Law Updates India", "The latest from courts, Parliament and the family law reform movement in "
                "India.", "What has changed", "The latest from the courts, Parliament and the movement.",
                (1540, 724, 1.35), "movement"),
    "about": ("About FLRN: Why This Network Exists",
              "Why the Family Law Reform Network India exists, what it stands for, how it checks what it publishes, and the "
              "numbers behind the need for reform.",
              "So nobody starts from zero", "FLRN keeps petitions, protests, rulings and advocates in one place, and "
              "credits the people behind them.", (1120, 564, 1.0), "movement"),
    "join": ("Join the Family Law Reform Network India",
             "Add your organisation to the coalition, or share a petition, protest, research or ruling.",
             "Add your step", "Everything on this site was built by someone who did one thing and shared it.",
             (1075, 479, 1.5), "join"),
    "thanks": ("Thank you", "Your message has reached FLRN.", "Thank you. We have it.", "", (1540, 724, 1.35), ""),
    "404": ("Page not found", "This page does not exist.", "This page is not here",
            "It may have moved when the site was rebuilt. Try one of these, or search.", (700, 904, 1.25), ""),
}
for _t in TOPICS:
    PAGES[_t["slug"]] = (_t["title"], _t["desc"], _t["h1"], _t["lead"], (1325, 299, 1.7), "judgments")
NOINDEX = {"case-file", "thanks", "404"}
SITEMAP = ["index", "judgments"] + [t["slug"] for t in TOPICS] + [
    "legal-roadmap", "police-at-your-door", "evidence-in-court", "draft-with-ai", "court-tools", "court-vc-links",
    "timeline", "petitions", "coalition", "advocates", "updates", "about", "join"]

HELP_MENU = [("police-at-your-door", "Police at your door", "Five questions to ask, and your rights"),
             ("legal-roadmap", "Legal roadmap", "Every step, for a husband and for a wife"),
             ("evidence-in-court", "Evidence in court", "Get your chats and recordings accepted"),
             ("draft-with-ai", "Draft with AI", "A first draft, without fake cases"),
             ("court-tools", "Court tools", "E-filing, judges, case status, apps"),
             ("legal-roadmap#free-legal-help", "Free legal help", "In every district of India")]
MOVE_MENU = [("timeline", "Timeline", "1890 to today, year by year"),
             ("petitions", "Petitions", "Sign the open ones"),
             ("coalition", "Coalition", "Organisations and voices"),
             ("advocates", "Advocates", "Lawyers who speak out"),
             ("updates", "Updates", "What has changed"),
             ("about", "Why we exist", "And how we check what we publish")]

ICONS = {
    "down": '<path d="m6 9 6 6 6-6"/>',
    "right": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "left": '<path d="M19 12H5M11 18l-6-6 6-6"/>',
    "out": '<path d="M7 17 17 7M9 7h8v8"/>',
    "phone": '<path d="M5 4h4l2 5-2.6 1.6a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2"/>',
    "copy": '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M15 9V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h3"/>',
    "expand": '<path d="M15 4h5v5M9 20H4v-5M20 4l-6 6M4 20l6-6"/>',
    "print": '<path d="M7 9V4h10v5M7 17H5a2 2 0 0 1-2-2v-4a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2h-2"/><rect x="7" y="14" width="10" height="6"/>',
    "share": '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 13.5 6.8 4M15.4 6.5l-6.8 4"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>',
    "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
    "close": '<path d="M6 6l12 12M18 6 6 18"/>',
    "save": '<path d="M6 4h12v17l-6-4.5L6 21z"/>',
    "home": '<path d="m4 11 8-7 8 7v9h-5v-6H9v6H4z"/>',
    "help": '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.4a2.6 2.6 0 1 1 3.8 2.5c-.9.5-1.3 1-1.3 2M12 17h.01"/>',
    "scale": '<path d="M12 4v16M8 20h8M5 7h14M5 7l-3 7a3.4 3.4 0 0 0 6 0zM19 7l-3 7a3.4 3.4 0 0 0 6 0z"/>',
    "video": '<rect x="3" y="6" width="12" height="12" rx="2"/><path d="m15 11 6-3.5v9L15 13"/>',
    "file": '<path d="M14 3H6v18h12V7z"/><path d="M14 3v4h4"/>',
}
LINK_LABEL = {"official": "Official Court Copy (PDF)", "pdf": "Full Judgment (PDF)", "full": "Read Full Judgment",
              "report": "Read Report"}
MARK = ('<svg viewBox="0 0 34 34" aria-hidden="true"><path fill="#f59e0b" d="M2 32v-8h7.5v-7H17v-7h7.5V2H32v30z"/></svg>')


# ---------------------------------------------------------------- small helpers
def esc(s):
    return html.escape(str(s), quote=True)


def icon(name, cls="ic"):
    return '<svg class="%s" viewBox="0 0 24 24" aria-hidden="true">%s</svg>' % (cls, ICONS[name])


def words(n):
    return format(n, ",")


def indian(n):
    """1234567 -> 12,34,567"""
    s = str(n)
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    return re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", head) + "," + tail


def day(iso):
    p = iso.split("-")
    if len(p) == 3:
        return "%d %s %s" % (int(p[2]), MONTHS[int(p[1]) - 1], p[0])
    return "%s %s" % (MONTHS[int(p[1]) - 1], p[0]) if len(p) == 2 else p[0]


def short(r):
    return r["name"].split(" — ")[0]


def count(key):
    return sum(key in r["topics"] for r in RULINGS)


SIGNED = sum(p["signed"] for p in PETITIONS)


def expand(text):
    def one(m):
        kind, _, arg = m.group(1).partition(":")
        if kind == "i":
            return icon(arg)
        if kind == "r":
            return '<a href="judgments#%s">%s</a>' % (arg, esc(short(BY_ID[arg])))
        if kind == "n":
            return str(count(arg) if arg else len(RULINGS))
        if kind == "sig":
            return words(SIGNED // 1000 * 1000) + "+"
        if kind == "pet":
            return str(len(PETITIONS))
        if kind == "coal":
            return str(len(COALITION))
        raise KeyError(m.group(0))
    return re.sub(r"\{\{([^}]+)\}\}", one, text).replace(".</a>.", ".</a>")      # "State of U.P." already has its full stop


def page_file(name):
    return load("pages/%s.html" % name)


# ---------------------------------------------------------------- content checks
def check():
    bad = []
    seen = set()
    for r in RULINGS:
        w = r.get("id", "?")
        if w in seen:
            bad.append("ruling id used twice: " + w)
        seen.add(w)
        for k in ("id", "name", "court", "date", "topics", "summary", "link", "url"):
            if not r.get(k):
                bad.append("ruling %s has no %s" % (w, k))
        if not re.fullmatch(r"\d{4}(-\d\d(-\d\d)?)?", r.get("date", "")):
            bad.append("ruling %s has a strange date" % w)
        if set(r.get("topics", [])) - set(TOPIC):
            bad.append("ruling %s has an unknown topic" % w)
        if r.get("link") not in LINK_LABEL:
            bad.append("ruling %s has an unknown link type" % w)
        if not str(r.get("url", "")).startswith("https://"):
            bad.append("ruling %s does not have an https link" % w)
    for e in TIMELINE:
        if e.get("ruling") and e["ruling"] not in BY_ID:
            bad.append("timeline entry points at a missing ruling: " + e["title"])
        if e["lane"] not in ("people", "courts", "parliament", "cost"):
            bad.append("timeline entry has an unknown lane: " + e["title"])
        when_key(e["when"])
    for n in HOME["needs"]:
        if n.get("ruling") and n["ruling"][0] not in BY_ID:
            bad.append("home chooser points at a missing ruling: " + n["id"])
    for i, _ in HOME["know"]:
        if i not in BY_ID:
            bad.append("home list points at a missing ruling: " + i)
    return bad


# ---------------------------------------------------------------- rulings
def court_group(court):
    return "sc" if court.startswith("Supreme Court") else "hc" if "High Court" in court else "other"


def ruling_html(r, level="h3"):
    name, _, sub = r["name"].partition(" — ")
    when = day(r["date"])
    note = r.get("dateNote")
    if note == "Reported":
        when = "Reported " + when
    elif note:
        when = note
    bits = [x for x in (r.get("cite"), sub, r.get("note")) if x]
    return (
        '<article class="ruling" id="%(id)s" data-t="%(t)s" data-c="%(c)s" data-y="%(y)s"%(l)s>'
        '<div class="ruling-meta"><b>%(court)s</b><time datetime="%(d)s">%(when)s</time>%(lm)s</div>'
        '<div><%(h)s><a href="%(url)s">%(name)s</a></%(h)s>%(cite)s<p class="sum">%(sum)s</p>'
        '<div class="ruling-links"><a href="%(url)s">%(label)s %(out)s</a>'
        '<button class="linkbtn js-only" type="button" data-cite>%(copy)s Copy citation</button></div></div>'
        '<button class="save js-only" type="button" aria-pressed="false">%(save)s<span>Save</span></button></article>'
    ) % {
        "id": r["id"], "t": " ".join(r["topics"]), "c": court_group(r["court"]), "y": r["date"][:4],
        "l": ' data-l="1"' if r.get("landmark") else "", "court": esc(r["court"]), "d": r["date"], "when": esc(when),
        "lm": '<span class="landmark">Landmark</span>' if r.get("landmark") else "", "h": level, "url": esc(r["url"]),
        "name": esc(name), "cite": '<p class="cite">%s</p>' % esc(" · ".join(bits)) if bits else "",
        "sum": esc(r["summary"]), "label": LINK_LABEL[r["link"]], "out": icon("out"), "copy": icon("copy"),
        "save": icon("save")}


def topic_chips(current):
    """Links to the topic pages. On /judgments the script turns them into filters."""
    out = ['<a class="chip" href="judgments" data-topic=""%s>All <span>%d</span></a>'
           % (' aria-current="true"' if not current else "", len(RULINGS))]
    for t in TOPICS:
        out.append('<a class="chip" href="%s" data-topic="%s"%s>%s <span>%d</span></a>'
                   % (t["slug"], t["key"], ' aria-current="page"' if current == t["key"] else "", esc(t["nav"]),
                      count(t["key"])))
    return '<div class="filters" id="topics">%s</div>' % "".join(out)


def rulings_tool(rulings, current=""):
    years = sorted({r["date"][:4] for r in rulings}, reverse=True)
    groups = [g for g in ("sc", "hc", "other") if any(court_group(r["court"]) == g for r in rulings)]
    courts = sorted({r["court"] for r in rulings if court_group(r["court"]) == "hc"})
    opts = ['<option value="">All courts</option>']
    names = {"sc": "Supreme Court", "hc": "All High Courts", "other": "Other courts"}
    opts += ['<option value="%s">%s</option>' % (g, names[g]) for g in groups]
    opts += ['<option value="%s">%s</option>' % (esc(c), esc(c)) for c in courts]
    return (
        '<section class="band tight" style="padding-bottom:0"><div class="in">%s</div></section>'
        '<div class="jtools js-only" id="jtools"><form class="in" role="search" autocomplete="off">'
        '<label class="field wide">Search these rulings<input type="search" name="q" '
        'placeholder="Name, section or word" enterkeyhint="search"></label>'
        '<label class="field">Court<select name="court">%s</select></label>'
        '<label class="field">Year<select name="year"><option value="">Any year</option>%s</select></label>'
        '<label class="check"><input type="checkbox" name="landmark"> Landmark only</label>'
        '<button class="btn btn-line" type="reset">Clear</button></form></div>'
    ) % (topic_chips(current), "".join(opts), "".join("<option>%s</option>" % y for y in years))


HOWTO = ('<h3>Using a ruling in court</h3><p><strong>Official Court Copy</strong> opens the judgment from the court’s own '
         'website. <strong>Full Judgment</strong> opens the complete text, on Indian Kanoon or as a PDF of the order. '
         '<strong>Read Report</strong> opens a news or legal-blog summary, where we have not found the full text yet.</p>'
         '<p>Cite a ruling by its case number or citation. The court’s registry can issue a certified copy. Check that it '
         'has not been overturned or changed on appeal. The summaries here are for information only and are not legal '
         'advice.</p>')


def rulings_list(rulings):
    return ('<section class="band tight"><div class="in"><div class="jcount"><p id="jcount" role="status">%d rulings, '
            'newest first</p><a class="more js-only" href="case-file">Open my case file %s</a></div>'
            '<div class="rulings" id="rulings">%s</div>'
            '<p class="empty" id="jempty" hidden>No ruling matches that. Try fewer words, or <button type="button" '
            'class="linkbtn" id="jclear"><u>clear the filters</u></button>.</p>'
            '<div class="btn-row js-only"><button class="btn btn-ink" type="button" id="jmore">Show 20 more</button></div>'
            '</div></section>') % (len(rulings), icon("right"), "\n".join(ruling_html(r) for r in rulings))


def judgments_page():
    return (rulings_tool(RULINGS) + rulings_list(RULINGS)
            + '<section class="band wash"><div class="in"><div class="cols"><div>%s</div><div><h3>Know a ruling we are '
              'missing?</h3><p>Send us the case name and a link to the judgment. We check it against the court’s copy '
              'before we add it.</p><p><a class="btn btn-ink" href="join#share">Send a ruling</a></p></div></div></div>'
              '</section>' % HOWTO)


def topic_page(t):
    mine = [r for r in RULINGS if t["key"] in r["topics"]]
    body = "".join("<p>%s</p>" % esc(p) for p in t["body"])
    return (rulings_tool(mine, t["key"]) + rulings_list(mine)
            + '<section class="band wash"><div class="in"><div class="cols"><div><h2>%s: the law in short</h2>%s</div>'
              '<div>%s</div></div></div></section>' % (esc(t["nav"]), body, HOWTO))


# ---------------------------------------------------------------- roadmap
def roadmap_page():
    src = page_file("legal-roadmap")
    steps = re.findall(r'<article class="step" ([^>]*)>\n?(.*?)</article>', src, re.S)
    paths = {"husband": [], "wife": []}
    for attrs, body in steps:
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', attrs))
        paths[a["id"].split("-")[0]].append((a, body))
    out = ['<section class="band tight dusk" style="padding-bottom:1.5rem"><div class="in head-row" style="margin-block:0">'
           '<div class="switch js-only" role="tablist" aria-label="Whose path?">'
           '<button type="button" role="tab" id="tab-husband" aria-controls="path-husband" aria-selected="true">Husband’s path</button>'
           '<button type="button" role="tab" id="tab-wife" aria-controls="path-wife" aria-selected="false">Wife’s path</button></div>'
           '<div class="btn-row js-only" style="margin:0"><button class="btn btn-line" type="button" id="all-steps" '
           'aria-pressed="false">Show every step</button><button class="btn btn-line" type="button" data-print>%s Print</button>'
           '</div></div></section>' % icon("print")]
    for who in ("husband", "wife"):
        rail, cards = [], []
        for i, (a, body) in enumerate(paths[who]):
            first = ' aria-current="true"' if i == 0 else ""
            rail.append('<li><a href="#%s"%s><b>%s</b><span>%s<small>%s</small></span></a></li>'
                        % (a["id"], first, a["data-no"], esc(a.get("data-rail", a["data-title"])), esc(a["data-when"])))
            nav = []
            if i:
                p = paths[who][i - 1][0]
                nav.append('<a class="btn btn-line" href="#%s">%s Step %s</a>' % (p["id"], icon("left"), p["data-no"]))
            else:
                nav.append("<span></span>")
            if i + 1 < len(paths[who]):
                n = paths[who][i + 1][0]
                nav.append('<a class="btn btn-ink" href="#%s">Step %s: %s %s</a>'
                           % (n["id"], n["data-no"], esc(n.get("data-rail", n["data-title"])), icon("right")))
            cards.append(
                '<article class="step%s" id="%s"><div class="step-head"><span class="step-no" aria-hidden="true">%s</span>'
                '<div><p>%s</p><h2>%s</h2></div></div><dl class="step-facts"><div><dt>Takes</dt><dd>%s</dd></div>'
                '<div><dt>Costs</dt><dd>%s</dd></div><div><dt>Law</dt><dd>%s</dd></div></dl>%s'
                '<div class="step-nav no-print">%s</div></article>'
                % (" on" if i == 0 else "", a["id"], a["data-no"], esc(a["data-when"]), esc(a["data-title"]),
                   esc(a["data-time"]), esc(a["data-cost"]), esc(a["data-law"]), body, "".join(nav)))
        out.append('<section class="band" id="path-%s" role="tabpanel" aria-labelledby="tab-%s"><div class="in path">'
                   '<nav class="rail no-print" aria-label="%s’s steps"><ul>%s</ul></nav><div class="steps">%s</div></div></section>'
                   % (who, who, who.capitalize(), "".join(rail), "\n".join(cards)))
    return "\n".join(out) + page_file("roadmap-more")


# ---------------------------------------------------------------- timeline
def when_key(w):
    m = re.fullmatch(r"(?:([A-Z][a-z]{2}) )?(\d{4})", w)
    if m:
        return int(m.group(2)), [x[:3] for x in MONTHS].index(m.group(1)) + 1 if m.group(1) else 0
    if w == "1990s":
        return 1990.5, 0
    if w == "Early 2000s":
        return 2000.5, 0
    raise ValueError("timeline date not understood: " + w)


LANES = [("people", "People", "Protests, petitions, support"), ("courts", "Courts", "What judges decided"),
         ("parliament", "Parliament", "What it did, and did not"), ("cost", "The cost", "While nothing changed")]


def timeline_page():
    years = {}
    for e in sorted(TIMELINE, key=lambda e: when_key(e["when"])):
        y = re.sub(r"^[A-Z][a-z]{2} (?=\d{4}$)", "", e["when"])
        years.setdefault(y, []).append(e)
    out = []
    for y, events in years.items():
        lanes = []
        for key, _, _ in LANES:
            items = []
            for e in (x for x in events if x["lane"] == key):
                month = e["when"].split(" ")[0] + " · " if re.match(r"[A-Z][a-z]{2} \d", e["when"]) else ""
                link = ""
                if e.get("ruling"):
                    link = '<p><a href="judgments#%s">Read the ruling</a></p>' % e["ruling"]
                elif e.get("url"):
                    link = '<p><a href="%s">Source</a></p>' % esc(e["url"])
                by = '<p class="mute">%s</p>' % esc(e["by"]) if e.get("by") else ""
                items.append('<details class="ev"><summary><small>%s%s</small><b>%s</b>%s</summary><div><p>%s</p>%s%s</div></details>'
                             % (month, esc(e["kind"]), esc(e["title"]),
                                '<span class="landmark">Landmark</span>' if e.get("landmark") else "", esc(e["desc"]), by, link))
            if items:
                lanes.append('<div class="lane" data-lane="%s">%s</div>' % (key, "".join(items)))
        out.append('<section class="lanes yr" id="y%s"><h2>%s</h2>%s</section>' % (re.sub(r"\D", "", y), esc(y), "".join(lanes)))
    chips = "".join('<button class="chip" type="button" data-lane="%s" aria-pressed="true">%s</button>' % (k, esc(n))
                    for k, n, _ in LANES)
    heads = "".join("<div><b>%s</b><span>%s</span></div>" % (esc(n), esc(s)) for _, n, s in LANES)
    return ('<section class="band tight" style="padding-bottom:0"><div class="in head-row js-only" style="margin-block:0">'
            '<div class="filters" role="group" aria-label="Show these stories" id="lane-filter">%s</div>'
            '<button class="btn btn-line" type="button" id="open-all" aria-pressed="false">Open everything</button></div></section>'
            '<section class="band tight"><div class="in" id="timeline"><div class="lanes lane-heads"><span></span>%s</div>%s</div></section>'
            '<section class="band dusk"><div class="in head-row" style="margin-block:0"><div><h2>The next entry could be yours</h2>'
            '<p class="lede">Filed a petition, won a ruling, held a protest? Send it to us.</p></div>'
            '<a class="btn btn-ink" href="join#share">Add to the timeline</a></div></section>') % (chips, heads, "\n".join(out))


# ---------------------------------------------------------------- petitions, coalition, advocates, updates
FOCUS = [("498a", "498A reform"), ("false-accusations", "False cases"), ("co-parenting", "Shared parenting"),
         ("maintenance", "Maintenance"), ("gender-neutral", "Gender-neutral laws")]


def chips(target, options, label):
    b = ['<button class="chip" type="button" data-f="all" aria-pressed="true">All</button>']
    b += ['<button class="chip" type="button" data-f="%s" aria-pressed="false">%s</button>' % (k, esc(n)) for k, n in options]
    return ('<div class="filters js-only" role="group" aria-label="%s" data-filter="%s">%s</div>' % (label, target, "".join(b)))


def petition_html(p):
    by = []
    if p.get("by"):
        by.append("Started by " + p["by"])
    if p.get("started"):
        by.append(str(p["started"]))
    if p.get("closed"):
        n = "signatures. Closed"
    elif p.get("goal"):
        n = "of %s signatures" % words(p["goal"])
    else:
        n = "signatures"
    bar = ""
    if p.get("goal") and not p.get("closed"):
        bar = '<div class="bar" aria-hidden="true"><i style="width:%d%%"></i></div>' % min(100, round(100 * p["signed"] / p["goal"]))
    note = '<p><strong>%s</strong></p>' % esc(p["note"]) if p.get("note") else ""
    btn = ('<a class="btn btn-line" href="%s">See the petition</a>' if p.get("closed") else '<a class="btn btn-gold" href="%s">Read and sign</a>') % esc(p["url"])
    return ('<article class="pet" data-k="%s"><div><h3>%s</h3>%s<p>%s</p>%s</div><div class="pet-n"><b>%s</b>%s<span>%s</span>%s</div></article>'
            % (" ".join(p["focus"]), esc(p["title"]), '<p class="by">%s</p>' % esc(", ".join(by)) if by else "", esc(p["desc"]),
               note, words(p["signed"]), bar, n, btn))


def petitions_page():
    live = sorted((p for p in PETITIONS if not p.get("closed")), key=lambda p: -p["signed"])
    done = sorted((p for p in PETITIONS if p.get("closed")), key=lambda p: -p["signed"])
    return ('<section class="band"><div class="in" id="pets"><div class="head-row"><h2>Open for your signature</h2>%s</div>%s'
            '<p class="mute" style="margin-top:1rem">Signature counts were checked on %s.</p>'
            '<h2 style="margin:4rem 0 1.5rem">The ones that came before</h2>%s</div></section>'
            % (chips("#pets", FOCUS, "Filter petitions by subject"), "".join(map(petition_html, live)), day(SITE["countsChecked"]),
               "".join(map(petition_html, done))) + page_file("petitions-form"))


KIND = {"ngo": "Organisation", "instagram": "Instagram page", "media": "Media and commentary", "activist": "Activist",
        "chapter": "City chapter"}


def coalition_page():
    cards = []
    for c in COALITION:
        who = " · ".join(x for x in (KIND[c["type"]], c.get("handle")) if x)
        cards.append('<article class="person" data-k="%s"><h3>%s</h3><p class="who">%s</p>%s<p>%s</p><div class="person-links">%s</div></article>'
                     % (c["type"], esc(c["name"]), esc(who), '<p class="reach">%s</p>' % esc(c["reach"]) if c.get("reach") else "",
                        esc(c["desc"]), links(c["links"])))
    kinds = [(k, {"ngo": "Organisations", "instagram": "Instagram pages", "media": "Media", "activist": "Activists",
                  "chapter": "City chapters"}[k]) for k in KIND]
    return ('<section class="band"><div class="in"><div class="head-row"><h2>Find your people</h2>%s</div><div class="people" id="coal">%s</div>'
            '<p class="mute">Follower counts change daily and are a guide only.</p></div></section>'
            '<section class="band dusk"><div class="in head-row" style="margin-block:0"><div><h2>Run a page or an organisation?</h2>'
            '<p class="lede">Join the coalition. FLRN replaces nobody. It connects you with everyone else here.</p></div>'
            '<a class="btn btn-ink" href="join#coalition">Apply to join</a></div></section>'
            % (chips("#coal", kinds, "Filter by kind"), "".join(cards)))


def links(pairs):
    return "".join('<a href="%s">%s %s</a>' % (esc(u), esc(label), icon("out")) for label, u in pairs)


def advocates_page():
    cards = []
    for a in ADVOCATES:
        cards.append('<article class="person" data-k="%s"><h3>%s</h3><p class="who">%s</p>%s<p>%s</p><p><strong>Speaks on:</strong> %s.</p>'
                     '<div class="person-links">%s</div></article>'
                     % (" ".join(a["focus"]), esc(a["name"]), esc(a["city"]), '<p class="reach">%s</p>' % esc(a["reach"]) if a.get("reach") else "",
                        esc(a["bio"]), esc(a["vocal"].rstrip(".")), links(a["links"])))
    opts = [("498a", "498A"), ("co-parenting", "Shared parenting"), ("gender-neutral", "Gender-neutral laws"), ("general", "General family law")]
    return ('<section class="band"><div class="in"><p class="note plain" style="margin:0 0 2.5rem"><strong>A listing here is not a recommendation.</strong> '
            'It means someone has spoken publicly on these issues. Check a lawyer’s enrolment, experience and fees yourself before you hire them.</p>'
            '<div class="head-row"><h2>Who speaks on what</h2>%s</div><div class="people two-up" id="advs">%s</div></div></section>'
            '<section class="band dusk"><div class="in head-row" style="margin-block:0"><div><h2>Can’t afford a lawyer?</h2><p class="lede">Every district '
            'has free legal aid. Women and children qualify whatever their income.</p></div><div class="btn-row" style="margin:0"><a class="btn btn-ink" href="tel:15100">%s Call 15100</a>'
            '<a class="btn btn-line" href="join#share">Suggest an advocate</a></div></div></section>'
            % (chips("#advs", opts, "Filter by subject"), "".join(cards), icon("phone")))


def update_rows(items, level="h3"):
    out = []
    for u in items:
        out.append('<li><time datetime="%s">%s<small>%s</small></time><div><%s>%s</%s><p>%s</p><p><a class="more" href="%s">%s %s</a></p></div></li>'
                   % (u["date"], day(u["date"]), esc(u["type"]), level, esc(u["title"]), level, esc(u["text"]), esc(u["url"]), esc(u["cta"]), icon("right")))
    return '<ul class="rows">%s</ul>' % "".join(out)


def updates_page():
    ours = [u for u in UPDATES if u["who"] == "FLRN"]
    rest = [u for u in UPDATES if u["who"] != "FLRN"]
    for u in rest:
        u.setdefault("shown", u["who"])
    return ('<section class="band"><div class="in"><h2>Courts and Parliament</h2><div style="margin-top:1.75rem">%s</div>'
            '<h2 style="margin-top:4.5rem">From the coalition</h2><div style="margin-top:1.75rem">%s</div></div></section>'
            % (update_rows(ours), update_rows([dict(u, type="%s, %s" % (u["who"], u["type"].lower())) for u in rest])))


# ---------------------------------------------------------------- home
def home_page():
    panels, stairs = [], []
    for i, s in enumerate(HOME["climb"]):
        btns = []
        for label, href, style in s.get("buttons", []):
            if href == "next":
                btns.append('<button class="btn btn-%s js-only" type="button" data-next>%s</button>' % (style, esc(label)))
            else:
                btns.append('<a class="btn btn-%s" href="%s">%s</a>' % (style, href, esc(label)))
        if 0 < i < len(HOME["climb"]) - 1:
            btns.insert(0, '<button class="btn btn-gold js-only" type="button" data-next>Next step</button>')
        head = ("<h1>%s</h1>" % esc(s["title"])) if i == 0 else '<span class="climb-year">%s</span><h2>%s</h2>' % (esc(s["label"]), esc(s["title"]))
        panels.append('<div class="climb-panel%s" data-step="%d"%s>%s<p>%s</p><div class="btn-row">%s</div></div>'
                      % (" on" if i == 0 else "", i, ' data-x="%d" data-y="%d"' % (s["x"], s["y"]) if i else "", head, esc(s["text"]), "".join(btns)))
        stairs.append('<li><button type="button" style="--i:%d"%s><span class="vh">%s</span><span aria-hidden="true">%s</span></button></li>'
                      % (i, ' aria-current="step"' if i == 0 else "", esc("Start" if i == 0 else "%s: %s" % (s["label"], s["title"])), esc(s["label"])))
    hero = ('<section class="climb" id="climb" aria-label="The climb, 1988 to today"><div class="art-frame"><picture>'
            '<source media="(max-width: 760px), (max-width: 1100px) and (orientation: portrait)" srcset="assets/img/climb-m.webp" width="1400" height="2040">'
            '<img src="assets/img/climb.webp" width="3344" height="2040" alt="A human pyramid of ordinary people climbs toward a tall statue of Justice, '
            'who holds a law book and a pair of scales, at sunrise." fetchpriority="high"></picture><div class="shade"></div></div>'
            '<div class="climb-copy" aria-live="polite">%s</div><div class="stairs"><ol>%s</ol><p class="stairs-hint">Tap a step to climb</p></div></section>'
            % ("".join(panels), "".join(stairs)))

    needs = []
    for i, n in enumerate(HOME["needs"]):
        ruling = ""
        if n.get("ruling"):
            ruling = '<p class="need-ruling"><b>%s</b> <a href="judgments#%s">%s</a></p>' % (
                esc(n["ruling"][1]), n["ruling"][0], esc(short(BY_ID[n["ruling"][0]])))
        btns = "".join('<a class="btn btn-%s" href="%s">%s%s</a>' % (s, h, icon("phone") + " " if h.startswith("tel:") else "", t) for t, h, s in n["buttons"])
        needs.append('<div class="need" id="need-%s"><h3><button class="need-btn" type="button" aria-expanded="%s" aria-controls="np-%s">%s %s</button></h3>'
                     '<div class="need-panel" id="np-%s"%s><h4>%s</h4><ol>%s</ol><div class="btn-row">%s</div>%s</div></div>'
                     % (n["id"], "true" if i == 0 else "false", n["id"], esc(n["ask"]), icon("right"), n["id"], "" if i == 0 else " data-closed",
                        esc(n["title"]), "".join("<li><span>%s</span></li>" % s for s in n["steps"]), btns, ruling))
    help_band = ('<section class="band dusk" id="help"><div class="in"><h2>What do you need right now?</h2><p class="lede" style="margin-bottom:2rem">'
                 'Pick what fits. You get the first steps, not a lecture.</p><div class="needs" id="needs">%s</div>'
                 '<div class="help-line"><p><strong>Is it getting too heavy?</strong> Talk to a trained counsellor on Tele-MANAS. It is free, day and night, '
                 'in about 20 languages.</p><a class="btn btn-gold" href="tel:14416">%s Call 14416</a></div></div></section>' % ("".join(needs), icon("phone")))

    topics = "".join('<li><a href="%s">%s <span>%d</span></a></li>' % (t["slug"], esc(t["nav"]), count(t["key"])) for t in TOPICS)
    official = sum(r["link"] in ("official", "pdf", "full") for r in RULINGS)
    find = ('<section class="band find" style="color:#fff"><div class="art-frame"><img src="assets/img/climb.webp" alt="" loading="lazy" width="3344" height="2040" '
            'style="--x:79%%;--y:28%%;--z:1.35;--mx:79%%;--my:28%%;--mz:1.35"></div><div class="in"><h2>%d rulings you can search, save and print</h2>'
            '<p class="lede">%d of them open the full judgment, many from the court’s own website.</p>'
            '<form action="judgments" method="get" role="search"><label class="vh" for="home-q">Search the rulings</label><input id="home-q" name="q" type="search" '
            'placeholder="Try ‘anticipatory bail’" enterkeyhint="search" autocomplete="off"><button class="btn btn-gold" type="submit">Search</button></form>'
            '<ul class="topics">%s</ul></div></section>' % (len(RULINGS), official, topics))

    ours = [u for u in UPDATES if u["who"] == "FLRN"][:4]
    know = "".join('<li><a href="judgments#%s">%s</a><span>%s</span></li>' % (i, esc(short(BY_ID[i])), esc(line)) for i, line in HOME["know"])
    latest = ('<section class="band"><div class="in two"><div><div class="head-row"><h2>Just in</h2><a class="more" href="updates">All updates %s</a></div>%s</div>'
              '<div><div class="vc-card"><h2>Hearing online?</h2><p>Official video links for district courts across India, and for Delhi judges by name. Checked every week.</p>'
              '<form action="court-vc-links" method="get" role="search"><label class="field">Court, district or Delhi judge<input name="q" type="search" '
              'placeholder="Saket" enterkeyhint="search" autocomplete="off"></label><button class="btn btn-ink" type="submit">%s Find the link</button></form></div>'
              '<h2 class="know">Five rulings to know</h2><ul class="link-list">%s</ul></div></div></section>'
              % (icon("right"), update_rows(ours), icon("video"), know))

    rows = "".join('<tr><th scope="row">%s</th><td class="%s"><b class="l">Courts</b>%s</td><td class="%s"><b class="l">Parliament</b>%s</td></tr>'
                   % tuple(expand(x) for x in r) for r in HOME["reforms"])
    versus = ('<section class="band wash"><div class="in"><h2>Courts have moved. Parliament has not.</h2><p class="lede">The six reforms this movement asks for, '
              'and where each one stands today.</p><table class="versus" style="margin-top:2.5rem"><thead><tr><th scope="col"><span class="vh">Reform</span></th>'
              '<th scope="col">The courts</th><th scope="col">Parliament</th></tr></thead><tbody>%s</tbody></table><p class="mute" style="margin-top:1.5rem;max-width:46em">'
              'Parliament did take one step. Since November 2010 police must give notice before most arrests, 498A cases included. '
              '<a href="timeline">See the whole history</a></p></div></section>' % rows)

    active = sum(not p.get("closed") for p in PETITIONS)
    figs = "".join('<div class="fig"><b>%s</b><span>%s</span></div>' % f for f in [
        (words(SIGNED // 1000 * 1000) + "+", "signatures on %d petitions" % len(PETITIONS)), (str(len(RULINGS)), "court rulings, searchable"),
        (str(len(COALITION)), "organisations and voices in the coalition"), ("20+", "years of people refusing to give up")])
    doors = "".join('<a href="%s"><h3>%s</h3><p>%s</p>%s</a>' % (h, t, p, icon("right")) for h, t, p in [
        ("petitions", "Sign a petition", "%d are open right now. It takes a minute." % active),
        ("timeline", "Walk the timeline", "From 1890 to this month: people, courts, Parliament and the cost."),
        ("coalition", "Meet the coalition", "Organisations, pages and helplines across India."),
        ("advocates", "Find an advocate", "Lawyers who have publicly taken a stand.")])
    move = '<section class="band"><div class="in"><h2>You are not the first. That is the point.</h2><div class="figs" style="margin:2.75rem 0 3.5rem">%s</div><div class="doors">%s</div></div></section>' % (figs, doors)
    join = ('<section class="band dusk"><div class="in head-row" style="margin-block:0"><div><h2>Add your step</h2><p class="lede">Run a page, filed a petition, won a ruling? '
            'Put it where the next person can stand on it.</p></div><a class="btn btn-ink" href="join">Join the network</a></div></section>')
    quick_items = [("court-vc-links", "Court video links", "Join your hearing", "video"),
                   ("https://services.ecourts.gov.in/", "Case status", "Official eCourts", "out"),
                   ("tel:15100", "Free legal help", "Call NALSA 15100", "phone"),
                   ("police-at-your-door", "Police at your door", "Your rights, now", "help"),
                   ("judgments", "Judgments", "Search %d rulings" % len(RULINGS), "scale"),
                   ("legal-roadmap", "Legal roadmap", "Every step", "file"),
                   ("court-tools#e-filing", "File online", "eCourts e-filing", "file"),
                   ("court-tools#help-services", "Apps and services", "Mediation, lawyers", "right")]
    quick = ('<section class="band quick-band" aria-labelledby="quick-h"><div class="in"><h2 id="quick-h">Quick links</h2><ul class="quick">%s</ul></div></section>'
             % "".join('<li><a href="%s">%s<span><b>%s</b><small>%s</small></span></a></li>' % (h, icon(ic), esc(t), esc(sub)) for h, t, sub, ic in quick_items))
    return hero + quick + help_band + find + latest + versus + move + join


OLD_HASHES = {"about": "about", "issues": "about#issues", "coalition": "coalition", "updates": "updates", "petitions": "petitions",
              "evidence-room": "judgments", "timeline-hub": "timeline", "advocates": "advocates", "legal-roadmap": "legal-roadmap",
              "police-alert-h": "police-at-your-door", "police-alert-w": "police-at-your-door", "ecourts-tools": "court-tools",
              "vc-finder": "court-vc-links", "roadmap-snapshot": "legal-roadmap", "action": "petitions", "join": "join"}


# ---------------------------------------------------------------- page shell
def nav_links(items, slug, cls=""):
    out = []
    for href, name, sub in items:
        cur = ' aria-current="page"' if href == slug else ""
        out.append('<a href="%s"%s>%s%s</a>' % (href, cur, esc(name), "<small>%s</small>" % esc(sub) if cls == "drop" else ""))
    return out


def header(slug, group):
    def menu(label, key, items):
        return ('<details%s><summary>%s %s</summary><div class="drop">%s</div></details>'
                % (' class="has-current"' if group == key else "", label, icon("down"), "".join(nav_links(items, slug, "drop"))))

    def top(href, label, key):
        cur = ' aria-current="page"' if slug == href else ' class="on"' if group == key else ""
        return '<a href="%s"%s>%s</a>' % (href, cur, label)
    return (
        '<a class="skip" href="#main">Skip to the content</a>'
        '<header class="top"><a class="mark" href="index" aria-label="FLRN home">%s<b>FLRN</b><span>Family Law Reform Network India</span></a>'
        '<nav class="nav" aria-label="Main">%s%s%s%s<a class="btn btn-gold" href="join">Join</a></nav>'
        '<button class="top-btn js-only" type="button" data-open="search" aria-label="Search the site">%s<span class="lbl">Search</span><kbd aria-hidden="true">/</kbd></button>'
        '<a class="top-btn js-only" href="case-file" aria-label="My case file">%s<span class="n" id="cf-n" hidden></span></a></header>'
    ) % (MARK, menu("Get help", "help", HELP_MENU), top("judgments", "Judgments", "judgments"), top("court-vc-links", "Court video links", "vc"),
         menu("The movement", "movement", MOVE_MENU), icon("search"), icon("save"))


def tabbar(group):
    def tab(href, name, ic, key):
        return '<a href="%s"%s>%s%s</a>' % (href, ' aria-current="page"' if group == key else "", icon(ic), name)
    return ('<nav class="tabs" aria-label="Quick links">%s%s%s%s<button type="button" data-open="menu"%s>%sMenu</button></nav>'
            % (tab("index", "Home", "home", "home"), tab("index#help", "Get help", "help", "help"), tab("judgments", "Judgments", "scale", "judgments"),
               tab("court-vc-links", "Court links", "video", "vc"), ' aria-current="true"' if group in ("movement", "join") else "", icon("menu")))


def dialogs(slug):
    def ul(items):
        return "<ul>%s</ul>" % "".join("<li>%s</li>" % a for a in nav_links(items, slug))
    return ('<dialog class="search" id="search" aria-label="Search the site"><div class="search-top">%s<input type="search" aria-label="Search rulings, steps, courts and people" '
            'placeholder="Search the whole site" autocomplete="off" enterkeyhint="search"><button class="iconbtn" type="button" data-close aria-label="Close search">%s</button></div>'
            '<div class="results" id="results"></div></dialog>'
            '<dialog class="sheet" id="menu" aria-label="Menu"><div class="sheet-top"><b>Menu</b><button class="iconbtn" type="button" data-close aria-label="Close menu">%s</button></div>'
            '<h3>Get help</h3>%s<h3>Look it up</h3>%s<h3>The movement</h3>%s</dialog>'
            % (icon("search"), icon("close"), icon("close"), ul(HELP_MENU),
               ul([("judgments", "Judgments", ""), ("case-file", "My case file", ""), ("court-vc-links", "Court video links", "")]),
               ul(MOVE_MENU + [("join", "Join the network", "")])))


def footer():
    def col(title, items):
        return '<div><h2>%s</h2><ul>%s</ul></div>' % (title, "".join('<li><a href="%s">%s</a></li>' % (h, esc(n)) for h, n in items))
    return ('<footer class="foot"><div class="in"><div class="foot-grid"><div><p class="big" style="color:#fff;margin:0">Every step forward builds on the last.</p>'
            '<p>An independent network. Petitions, protests, rulings and advocates, in one place.</p></div>%s%s%s</div>'
            '<div class="foot-end"><p style="margin:0">This site gives general information. It is not legal advice, and no result is promised. Every case is different: please speak to a '
            'qualified advocate, or your <a href="legal-roadmap#free-legal-help">free legal aid office</a>, before you act.</p><p>© 2026 Family Law Reform Network India</p></div></div></footer>'
            % (col("Get help", [(h, n) for h, n, _ in HELP_MENU]),
               col("Judgments", [("judgments", "All rulings")] + [(t["slug"], t["nav"]) for t in TOPICS] + [("court-vc-links", "Court video links")]),
               col("The movement", [(h, n) for h, n, _ in MOVE_MENU] + [("join", "Join the network")])))


def art_style(view):
    x, y, z = view
    return "--x:%.1f%%;--y:%.1f%%;--z:%s;--mx:%.1f%%;--my:%.1f%%;--mz:%s" % (
        x / 16.72, y / 10.2, z, min(100, max(0, (x - 760) / 7.0)), y / 10.2, round(max(1, z * .72), 2))


def banner(slug):
    _, _, h1, sub, view, group = PAGES[slug]
    crumb = '<a class="crumb" href="judgments">%s All judgments</a>' % icon("left") if group == "judgments" and slug not in ("judgments",) else ""
    copy = '<div class="banner-copy">%s<h1>%s</h1>%s</div>' % (crumb, esc(h1), "<p>%s</p>" % esc(sub) if sub else "")
    if view == "alert":
        return '<div class="banner alert">%s</div>' % copy
    slim = " slim" if slug in ("court-vc-links", "case-file", "thanks", "404") or group == "judgments" else ""
    return ('<div class="banner%s"><div class="art-frame"><picture><source media="(max-width: 760px)" srcset="assets/img/climb-m.webp" width="1400" height="2040">'
            '<img src="assets/img/climb.webp" alt="" width="3344" height="2040" fetchpriority="high" style="%s"></picture></div>%s</div>' % (slim, art_style(view), copy))


def json_ld(slug, title, desc, updated):
    org, web = URL + "#organization", URL + "#website"
    if slug == "index":
        graph = [{"@type": "Organization", "@id": org, "url": URL, "name": SITE["name"], "alternateName": "FLRN",
                  "logo": URL + "assets/icon-512.png",
                  "description": "Independent civil-society coalition working for gender-neutral family law reform in India: shared parenting, "
                                 "protection against false cases, and fair maintenance.",
                  "foundingDate": "2026", "areaServed": {"@type": "Country", "name": "India"}},
                 {"@type": "WebSite", "@id": web, "url": URL, "name": SITE["name"], "alternateName": "FLRN", "inLanguage": "en-IN",
                  "publisher": {"@id": org}}]
    else:
        page = URL + slug
        crumbs = [("Home", URL)]
        if slug in {t["slug"] for t in TOPICS}:
            crumbs.append(("Judgments", URL + "judgments"))
        crumbs.append((html.unescape(re.sub(r"<[^>]+>", "", expand(PAGES[slug][2]))), page))
        kind = "CollectionPage" if PAGES[slug][5] == "judgments" else "WebPage"
        graph = [{"@type": kind, "@id": page + "#page", "url": page, "name": title, "description": desc, "inLanguage": "en-IN",
                  "dateModified": updated, "isPartOf": {"@id": web}, "publisher": {"@id": org}},
                 {"@type": "BreadcrumbList", "itemListElement": [
                     {"@type": "ListItem", "position": i, "name": n, "item": u} for i, (n, u) in enumerate(crumbs, 1)]}]
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")


def body_of(slug):
    if slug == "index":
        return home_page()
    special = {"judgments": judgments_page, "legal-roadmap": roadmap_page, "timeline": timeline_page, "petitions": petitions_page,
               "coalition": coalition_page, "advocates": advocates_page, "updates": updates_page}
    for t in TOPICS:
        if slug == t["slug"]:
            return banner(slug) + topic_page(t)
    return banner(slug) + (special[slug]() if slug in special else page_file(slug))


def finish(text, slug, ext):
    """Turn the plain addresses used in this file into real ones, and open other sites in a new tab."""
    base = "/" if slug == "404" and not ext else ""

    def local(m):
        attr, page, rest = m.groups()
        if page == "index":
            page = "index.html" if ext else ("/" if base else "./")
            return '%s="%s%s"' % (attr, page, rest)
        return '%s="%s%s%s%s"' % (attr, base, page, ".html" if ext else "", rest)
    names = "|".join(sorted(map(re.escape, PAGES), key=len, reverse=True))
    text = re.sub(r'(href|action)="(%s)((?:[?#][^"]*)?)"' % names, local, text)
    if ext:
        text = text.replace('action="/thanks"', 'action="thanks.html"')
    if base:
        text = re.sub(r'(href|src|srcset)="assets/', r'\1="/assets/', text)
    return re.sub(r'<a ([^>]*?)href="(https?://[^"]+)"', r'<a \1href="\2" target="_blank" rel="noopener"', text)


def asset_version(*names):
    h = hashlib.sha1()
    for n in names:
        p = os.path.join(ROOT, "assets", n)
        if os.path.exists(p):
            with open(p, "rb") as f:
                h.update(f.read())
    return h.hexdigest()[:8]


def render(slug, updated, ext):
    title, desc, _, _, _, group = PAGES[slug]
    title, desc = expand(title), expand(desc)
    full = title if slug == "index" or len(title) > 52 else title + " | FLRN"
    url = URL + ("" if slug == "index" else slug)
    v = "" if ext else "?v=" + asset_version("site.css", "site.js", "vc.js")
    share = "Family Law Reform Network India (FLRN)" if slug == "index" else title
    head = ['<!DOCTYPE html>', '<html lang="en-IN"%s>' % (' data-ext=".html"' if ext else ""), "<head>", '<meta charset="UTF-8">',
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">', "<title>%s</title>" % esc(full),
            '<meta name="description" content="%s">' % esc(desc),
            '<meta name="robots" content="%s">' % ("noindex, follow" if slug in NOINDEX else "index, follow, max-image-preview:large"),
            '<meta name="theme-color" content="%s">' % ("#b3261e" if slug == "police-at-your-door" else "#17130f")]
    if slug == "index":
        head.append('<meta name="google-site-verification" content="XHwVyaiEHXWvPoKRBDi6GUhpXt4JbdBRJda3-lgkjso">')
    if slug not in NOINDEX:
        head += ['<link rel="canonical" href="%s">' % url, '<meta property="og:type" content="website">', '<meta property="og:url" content="%s">' % url,
                 '<meta property="og:site_name" content="%s">' % SITE["name"], '<meta property="og:locale" content="en_IN">',
                 '<meta property="og:title" content="%s">' % esc(share), '<meta property="og:description" content="%s">' % esc(desc),
                 '<meta property="og:image" content="%sog-image.jpg?v=%s">' % (URL, asset_version("../og-image.jpg")), '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">',
                 '<meta property="og:image:alt" content="Family Law Reform Network India: every step forward builds on the last">',
                 '<meta name="twitter:card" content="summary_large_image">']
    head += ['<link rel="icon" href="assets/icon.svg" type="image/svg+xml">', '<link rel="apple-touch-icon" href="assets/icon-180.png">',
             '<link rel="preload" href="assets/fonts/anek-latin.woff2" as="font" type="font/woff2" crossorigin>',
             '<link rel="stylesheet" href="assets/site.css%s">' % v]
    boot = "document.documentElement.classList.add('js')"
    if slug == "index":
        boot += ";(function(m,e){var h=location.hash.slice(1);if(h&&m[h]){var p=m[h].split('#');location.replace(p[0]+e+(p[1]?'#'+p[1]:''))}})(%s,%s)" % (
            json.dumps(OLD_HASHES, separators=(",", ":")), json.dumps(".html" if ext else ""))
    head += ["<script>%s</script>" % boot, '<script src="assets/site.js%s" defer></script>' % v]
    if slug == "court-vc-links":
        head.append('<script src="assets/vc.js%s" defer></script>' % v)
    if slug not in NOINDEX:
        head.append('<script type="application/ld+json">%s</script>' % json_ld(slug, title, desc, updated))
    head.append("</head>")
    body = expand(body_of(slug))
    out = "\n".join(head) + '\n<body class="p-%s">\n' % slug + header(slug, group) + '\n<main id="main">\n' + body + "\n</main>\n" + footer() + "\n" + tabbar(group) + "\n" + dialogs(slug) + "\n</body>\n</html>\n"
    return finish(out, slug, ext)


# ---------------------------------------------------------------- search index and sitemap
def plain(s):
    s = re.sub(r"<[^>]+>", " ", expand(s))
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def search_index():
    out = []
    for slug in SITEMAP:
        _, desc, h1, sub, _, _ = PAGES[slug]
        if slug != "index":
            out.append({"t": "Page", "n": plain(h1), "s": plain(sub), "u": slug, "k": plain(desc)})
    for n in HOME["needs"]:
        out.append({"t": "Help", "n": n["ask"], "s": n["title"], "u": "index#need-" + n["id"], "k": plain(" ".join(n["steps"]))})
    for m in re.finditer(r'<article class="step" id="(\w+)-(\w+)" data-no="(\w+)" data-title="([^"]+)"(.*?)>(.*?)</article>', page_file("legal-roadmap"), re.S):
        law = re.search(r'data-law="([^"]+)"', m.group(5)).group(1)
        out.append({"t": "Step", "n": m.group(4), "s": "%s’s path, step %s. %s" % (m.group(1).capitalize(), m.group(3), law),
                    "u": "legal-roadmap#%s-%s" % (m.group(1), m.group(2)), "k": plain(m.group(6))[:500]})
    for name, slug in (("roadmap-more", "legal-roadmap"), ("police-at-your-door",) * 2, ("evidence-in-court",) * 2, ("draft-with-ai",) * 2, ("court-tools",) * 2):
        for m in re.finditer(r'<section class="band[^"]*" id="([\w-]+)">(.*?)</section>', page_file(name), re.S):
            h = re.search(r"<h2[^>]*>(.*?)</h2>", m.group(2), re.S)
            if h:
                out.append({"t": "Help", "n": plain(h.group(1)), "s": plain(PAGES[slug][2]), "u": "%s#%s" % (slug, m.group(1)), "k": plain(m.group(2))[:500]})
    for r in RULINGS:
        out.append({"t": "Ruling", "n": short(r), "s": "%s, %s" % (r["court"], r["date"][:4]), "u": "judgments#" + r["id"],
                    "k": " ".join(filter(None, [r.get("cite"), r["name"].partition(" — ")[2], r["summary"]]))})
    for p in PETITIONS:
        out.append({"t": "Petition", "n": p["title"], "s": "%s signatures%s" % (words(p["signed"]), ", closed" if p.get("closed") else ""), "u": "petitions", "k": p["desc"]})
    for c in COALITION:
        out.append({"t": "Coalition", "n": c["name"], "s": c["tagline"], "u": "coalition", "k": " ".join(c["tags"])})
    for a in ADVOCATES:
        out.append({"t": "Advocate", "n": a["name"], "s": a["city"], "u": "advocates", "k": " ".join(a["tags"]) + " " + a["vocal"]})
    for e in TIMELINE:
        out.append({"t": "Timeline", "n": e["title"], "s": "%s, %s" % (e["when"], e["kind"]), "u": "timeline#y" + re.sub(r"\D", "", e["when"]), "k": e["desc"]})
    return "[\n" + ",\n".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")) for x in out) + "\n]\n"


def main_of(text):
    m = re.search(r'<main id="main">(.*?)</main>', text, re.S)
    return m.group(1) if m else ""


def main():
    ap = argparse.ArgumentParser(description="Build the FLRN website from content/.")
    ap.add_argument("--out", default=ROOT, help="folder to write to (default: the repo root)")
    ap.add_argument("--ext", action="store_true", help="write links that end in .html")
    ap.add_argument("--check", action="store_true", help="check the content files and stop")
    a = ap.parse_args()
    bad = check()
    if bad:
        print("\n".join("PROBLEM: " + b for b in bad))
        return 1
    if a.check:
        print("content is fine: %d rulings, %d timeline entries, %d petitions" % (len(RULINGS), len(TIMELINE), len(PETITIONS)))
        return 0
    changed, dates = [], {}

    def write(rel, text):
        path = os.path.join(a.out, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
        if old != text:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            changed.append(rel)

    # A page keeps its "updated" date until the words on it change.
    sitemap = os.path.join(a.out, "sitemap.xml")
    old_map = open(sitemap, encoding="utf-8").read() if os.path.exists(sitemap) else ""
    for slug in PAGES:
        path = os.path.join(a.out, slug + ".html")
        old = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
        m = re.search(r"<loc>%s</loc>\s*<lastmod>([\d-]+)" % re.escape(URL + ("" if slug == "index" else slug)), old_map)
        date = m.group(1) if m else TODAY
        page = render(slug, date, a.ext)
        if plain_text(main_of(page)) != plain_text(main_of(old)):
            date = TODAY
            page = render(slug, date, a.ext)
        dates[slug] = date
        write(slug + ".html", page)
    write("assets/search.json", search_index())
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        "  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n  </url>\n" % (URL + ("" if s == "index" else s), dates[s]) for s in SITEMAP) + "</urlset>\n")
    print("%d pages, %d rulings" % (len(PAGES), len(RULINGS)))
    print("changed: " + (", ".join(changed) if changed else "nothing"))
    return 0


def plain_text(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


if __name__ == "__main__":
    sys.exit(main())
