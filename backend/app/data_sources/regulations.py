"""
Regulatory / operational knowledge base used to seed the vector store.

Every entry below is a paraphrased summary of a real, publicly published rule or
standard (sources noted per entry) — written in our own words for retrieval,
not reproduced verbatim from the original text. Treat this as a starting
knowledge base to expand, not a legal reference; always confirm current wording
against the primary source before using this in a real operational decision.
"""

REGULATORY_DOCUMENTS = [
    {
        "id": "uk261-notice",
        "title": "UK261/EU261 — passenger notice at 2 hours",
        "text": (
            "Under UK261 and EU261 (Regulation (EC) 261/2004, retained in UK law), "
            "once a departure delay reaches two hours the operating carrier must give "
            "passengers a written notice explaining their rights, regardless of the "
            "cause of the delay or the length of the route."
        ),
        "source": "Regulation (EC) No 261/2004, Art. 14; UK261 (retained EU law)",
    },
    {
        "id": "uk261-compensation",
        "title": "UK261/EU261 — cash compensation at 3 hours",
        "text": (
            "Case law under UK261/EU261 established that passengers arriving three "
            "hours or more later than scheduled are treated the same as a cancellation "
            "for compensation purposes. Compensation bands scale with flight distance: "
            "roughly £220/€250 for short flights, £350/€400 for medium flights, and "
            "£520/€600 for flights over 3,500 km. Compensation does not apply if the "
            "delay was caused by 'extraordinary circumstances' beyond the airline's "
            "control (e.g. severe weather, air traffic control restrictions, security "
            "threats) — but circumstances squarely within the airline's own operational "
            "control, such as most technical/maintenance issues, are generally NOT "
            "considered extraordinary and do not exempt the airline."
        ),
        "source": "Regulation (EC) No 261/2004; CJEU case law (e.g. Sturgeon v Condor)",
    },
    {
        "id": "uk261-care",
        "title": "UK261/EU261 — duty of care obligations",
        "text": (
            "Right to care (meals, refreshments, two free communications, and hotel "
            "accommodation plus transport if an overnight stay is required) begins at "
            "two hours for short flights (<=1500km), three hours for medium flights "
            "(1500-3500km), and four hours for long flights (>3500km)."
        ),
        "source": "Regulation (EC) No 261/2004, Art. 6 and Art. 9",
    },
    {
        "id": "uk261-refund",
        "title": "UK261/EU261 — refund and re-routing rights at 5 hours",
        "text": (
            "If the delay reaches five hours or more, passengers may choose to abandon "
            "the flight altogether and obtain a full refund of the ticket cost, in "
            "addition to any care already provided."
        ),
        "source": "Regulation (EC) No 261/2004, Art. 6 and Art. 8",
    },
    {
        "id": "us-dot-tarmac",
        "title": "US DOT tarmac delay rule",
        "text": (
            "The US does not have a federal cash-compensation mandate for delays. "
            "However, the Department of Transportation's tarmac-delay rule requires "
            "carriers to give passengers the opportunity to deplane after 3 hours for "
            "domestic flights or 4 hours for international flights stuck on the tarmac, "
            "with significant per-passenger civil penalties for non-compliance."
        ),
        "source": "US DOT, 14 CFR 259.4",
    },
    {
        "id": "bts-delay-taxonomy",
        "title": "BTS delay-cause taxonomy",
        "text": (
            "US carriers report every delay under five standard categories: Air Carrier "
            "(within the airline's control — maintenance, crew, cleaning, fueling); "
            "Extreme Weather; National Aviation System (airspace congestion, ATC "
            "restrictions, non-extreme weather affecting the system); Late-Arriving "
            "Aircraft (a knock-on delay from the aircraft's previous flight); and "
            "Security. This taxonomy is the reference standard for delay-cause "
            "reporting even outside the US."
        ),
        "source": "US Bureau of Transportation Statistics, 14 CFR 234.4",
    },
    {
        "id": "mel-concept",
        "title": "Minimum Equipment List (MEL) — dispatch with a deferred fault",
        "text": (
            "An MEL is an aircraft-type-specific, regulator-approved list defining which "
            "items of equipment may be inoperative while still permitting a safe, legal "
            "dispatch, usually subject to conditions (e.g. a redundant system must be "
            "confirmed working, a repeat inspection interval, or an operational "
            "limitation). A fault is only dispatchable under MEL once engineering has "
            "positively verified it against those conditions — it is not an automatic "
            "waiver."
        ),
        "source": "General aviation maintenance practice (ICAO Annex 6 / FAA & EASA MEL frameworks)",
    },
    {
        "id": "crew-duty-limits",
        "title": "Flight and duty time limitations (FTL)",
        "text": (
            "Crew flight and duty time is legally capped (e.g. FAA 14 CFR Part 117, "
            "EASA ORO.FTL) based on report time, number of sectors, and time of day. "
            "Any rescheduling that pushes a departure later must be re-checked against "
            "the operating crew's remaining duty hours before it can be confirmed — a "
            "schedule fix that looks feasible for the aircraft can still be illegal for "
            "the crew."
        ),
        "source": "FAA 14 CFR Part 117; EASA Regulation (EU) No 965/2012, ORO.FTL",
    },
]
