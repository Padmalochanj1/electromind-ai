"""Transformer DGA (Duval Triangle 1) and rotating-machine insulation checks."""

FAULTS = {
    "PD": ("Partial discharge", "Check moisture and gas bubbles; consider a partial discharge test."),
    "T1": ("Thermal fault below 300 °C", "Check loading and cooling; resample to see the trend."),
    "T2": ("Thermal fault 300 to 700 °C", "Check connections, tap changer contacts and circulating currents."),
    "T3": ("Thermal fault above 700 °C", "Urgent review: check core earthing, joints and contacts."),
    "D1": ("Low-energy discharge", "Look for sparking, floating parts or tap changer leakage into the main tank."),
    "D2": ("High-energy discharge (arcing)", "Urgent: get a specialist decision on keeping it in service."),
    "DT": ("Mixed thermal and electrical fault", "Resample soon and investigate both causes."),
}


def duval1(ch4, c2h4, c2h2):
    total = ch4 + c2h4 + c2h2
    if total <= 0:
        return None
    m, e, a = (100 * g / total for g in (ch4, c2h4, c2h2))
    if m >= 98:
        return "PD"
    if a < 4:
        return "T1" if e < 20 else "T2" if e < 50 else "T3"
    if e >= 50 and a < 15:
        return "T3"
    if a < 13:
        return "DT"
    if e < 23:
        return "D1"
    if e < 40 or a >= 29:
        return "D2"
    return "DT"


def insulation(r1, temp_c, minimum, r10=None):
    r40 = r1 * 0.5 ** ((40 - temp_c) / 10)
    pi = r10 / r1 if r10 and r1 > 0 else None
    problems = []
    if r40 < minimum:
        problems.append(f"Corrected IR is below the {minimum:g} MΩ minimum.")
    # PI is not meaningful when insulation resistance is already very high
    if pi is not None and r40 <= 5000 and pi < 2:
        problems.append("Polarisation index is below 2 (class B, F, H windings): check moisture and contamination.")
    return {"r40": r40, "pi": pi, "problems": problems}
