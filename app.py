"""Valid Till: search Delhi hospital registration and fire certificate records.

Run the website:       streamlit run app.py
Add new certificates:  python app.py build certs_pdf
"""
import re
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz

HERE = Path(__file__).parent
DGHS_CSV = HERE / "dghs_cleaned.csv"
FIRE_CSV = HERE / "fire_certificates.csv"
FIRE_COLS = ["name", "address", "occupancy", "effective_date", "validity_years",
             "expiry_date", "issue_date", "application_id"]
GENERIC = {"the", "m", "s", "ms", "dr", "and", "pvt", "private", "ltd", "limited", "hospital",
           "hospitals", "nursing", "home", "clinic", "centre", "center", "medical", "health",
           "care", "healthcare", "unit", "of", "a"}


# ---------- Text helpers ----------
def clean_ws(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def norm(text):
    text = str(text or "").lower().replace("&", " and ")
    return clean_ws(re.sub(r"[^a-z0-9\s]", " ", text))


def squash(text):
    """Ignores spaces, so 'Cloudnine' finds 'Cloud Nine'."""
    return norm(text).replace(" ", "")


def core_name(text):
    return " ".join(w for w in norm(text).split() if w not in GENERIC) or norm(text)


def extract_pin(text):
    found = re.search(r"\b(1[1]\d{4})\b", str(text or ""))
    return found.group(1) if found else ""


# ---------- Reading certificate PDFs (used by "build") ----------
DATE_RE = r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})"
WORD_NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}


def find_date(label, text):
    m = re.search(label + r"\s*" + DATE_RE, text, re.I)
    if not m:
        return None
    try:
        return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    except ValueError:
        return None


def parse_certificate(text):
    """Returns a record, or None if the wording is not a fire safety certificate.
    Names of people present at the inspection are not stored."""
    t = clean_ws(text)
    if not (re.search("FIRE SAFETY CERTIFICATE", t, re.I) and re.search("Certified that", t, re.I)):
        return None
    rec = dict.fromkeys(FIRE_COLS)
    m = re.search(r"Certified that\s+(?:the\s+)?(.+?)\s+(?:comprised of|comprising|consisting of)\b", t, re.I)
    if m:
        parts = re.split(r"\s+at\s+", m.group(1), maxsplit=1, flags=re.I)
        rec["name"] = parts[0].strip(" ,-")
        rec["address"] = parts[1].strip(" ,") if len(parts) > 1 else ""
    m = re.search(r"occupancy class\s*(.*?)\s*with effect from", t, re.I)
    rec["occupancy"] = m.group(1) if m else None
    rec["effective_date"] = find_date("with effect from", t)
    rec["issue_date"] = find_date("Issued on", t)
    m = re.search(r"for a period of\s*(\d+|one|two|three|four|five)\s*(?:\(\d+\)\s*)?(?:years?|yrs?)", t, re.I)
    if m:
        v = m.group(1).lower()
        rec["validity_years"] = int(v) if v.isdigit() else WORD_NUM[v]
    m = re.search(r"Application ID\.?\s*(\d{8,})", t, re.I)
    rec["application_id"] = m.group(1) if m else None
    if rec["effective_date"] and rec["validity_years"]:
        # Assumed convention: effective date + N years - 1 day
        end = pd.Timestamp(rec["effective_date"]) + pd.DateOffset(years=rec["validity_years"])
        rec["expiry_date"] = end.date() - timedelta(days=1)
    return rec


def build(folder):
    """Adds certificates from a folder of PDFs to fire_certificates.csv."""
    import pdfplumber

    new = []
    for path in sorted(Path(folder).rglob("*.pdf")):
        if path.name.startswith("._") or "__MACOSX" in path.parts:
            continue
        with pdfplumber.open(path) as pdf:
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
            scanned = not text.strip()
            if scanned:  # a picture of a page, so read it with OCR
                import pytesseract
                text = "\n".join(
                    pytesseract.image_to_string(page.to_image(resolution=300).original)
                    for page in pdf.pages)
        rec = parse_certificate(text)
        if rec and rec["name"]:
            new.append(rec)
            note = " (read by OCR, check against the PDF)" if scanned else ""
            print(f"ADDED    {path.name}: {rec['name']} | ends {rec['expiry_date']}{note}")
        else:
            print(f"SKIPPED  {path.name}: wording did not match a fire safety certificate")
    if not new:
        print("Nothing new. fire_certificates.csv was not changed.")
        return
    old = pd.read_csv(FIRE_CSV, dtype=str) if FIRE_CSV.exists() else pd.DataFrame(columns=FIRE_COLS)
    both = pd.concat([old, pd.DataFrame(new).astype("string")], ignore_index=True)
    key = both["application_id"].fillna(both["name"] + both["address"])
    both = both[~key.duplicated(keep="last")]
    both.reindex(columns=FIRE_COLS).to_csv(FIRE_CSV, index=False)
    print(f"fire_certificates.csv now has {len(both)} records.")


# ---------- Search and matching ----------
def search(df, query):
    """Returns (matching rows, True if only close spellings were found)."""
    q = norm(query)
    if df.empty or not q:
        return df.iloc[0:0], False
    pins = df["pin"] if "pin" in df else df["address"].map(extract_pin)
    if re.fullmatch(r"\d{6}", q):
        return df[pins == q], False
    hay = (df["name"] + " " + df["address"] + " " + pins).map(norm)
    exact = hay.map(lambda h: all(w in h.split() or (len(w) > 2 and w in h) for w in q.split())
                    or squash(q) in h.replace(" ", ""))
    if exact.any():
        return df[exact], False
    if len(squash(q)) < 4:
        return df.iloc[0:0], False
    scores = df["name"].map(lambda n: fuzz.partial_ratio(squash(q), squash(n)))
    return df.loc[scores[scores >= 80].sort_values(ascending=False).index], True


def same_premises(cert, reg):
    """Strict on purpose: same PIN AND similar name AND similar address."""
    pin = extract_pin(cert["address"])
    return (pin != "" and pin == reg["pin"]
            and fuzz.token_set_ratio(core_name(cert["name"]), core_name(reg["name"])) >= 70
            and fuzz.token_set_ratio(norm(cert["address"]), norm(reg["address"])) >= 75)


# ---------- Website ----------
def read_csv(path, columns):
    if not path.exists():
        return pd.DataFrame(columns=columns)
    df = pd.read_csv(path, dtype=str).fillna("")
    for col in columns:
        if col not in df:
            df[col] = ""
    return df


def nice_date(value):
    d = pd.to_datetime(value, errors="coerce")
    return None if pd.isna(d) else d.date()


def plain(text):
    """Stops characters in the data being read as formatting."""
    return re.sub(r"([\\`*_\[\]<>#$~|])", r"\\\1", clean_ws(text).lstrip("* "))


def show_certificate(st, cert):
    end = nice_date(cert["expiry_date"])
    if end is None:
        st.info("Fire certificate found. End date could not be read.")
    elif end < date.today():
        st.warning(f"Fire certificate in our dataset: calculated end date {end:%d %b %Y} has passed. "
                   "A newer certificate may exist.")
    else:
        st.info(f"Fire certificate in our dataset: calculated end date {end:%d %b %Y}.")


def website():
    import streamlit as st

    st.set_page_config(page_title="Valid Till", page_icon="🏥")
    st.title("Valid Till")
    st.write("Look up Delhi hospital registration and fire safety certificate records.")
    st.caption("Our data is incomplete and may be out of date. It is not proof that a hospital "
               "does or does not comply. Confirm with DGHS Delhi and Delhi Fire Service.")

    regs = read_csv(DGHS_CSV, ["name", "address", "pin", "beds", "reg_no", "valid_till"])
    certs = read_csv(FIRE_CSV, FIRE_COLS)
    if regs.empty:
        st.error("dghs_cleaned.csv is missing or empty. Put it in the same folder as app.py.")
        st.stop()

    query = st.text_input("Hospital name, area or PIN code", placeholder="e.g. Cloudnine or 110048")
    if not query.strip():
        st.write(f"Searching {len(regs):,} registration records and {len(certs):,} fire certificate(s).")
        return

    found, fuzzy = search(regs, query)
    st.subheader("Registration records")
    if found.empty:
        st.write("Not found in our dataset. This does not mean the hospital is unregistered. "
                 "Try a shorter name or the PIN code.")
    else:
        if fuzzy:
            st.write("No exact result. These names are spelled similarly.")
        st.write(f"{len(found)} result(s)" + (", showing the first 20." if len(found) > 20 else "."))
    for _, reg in found.head(20).iterrows():
        with st.container(border=True):
            st.markdown(f"**{plain(reg['name'])}**")
            st.write(plain(f"{reg['address']} (PIN {reg['pin']})"))
            st.write(plain(f"Registration no. {reg['reg_no']}, {reg['beds']} beds"))
            till = nice_date(reg["valid_till"])
            if till is None:
                st.info("Registration validity date not available.")
            elif till < date.today():
                st.warning(f"Listed registration validity ended {till:%d %b %Y}. "
                           "It may have been renewed after this list was published.")
            else:
                st.info(f"Listed registration validity runs to {till:%d %b %Y}.")
            linked = [c for _, c in certs.iterrows() if same_premises(c, reg)]
            for cert in linked:
                st.caption("Possible certificate match (similar name and address, same PIN). Check both.")
                st.caption(plain(f"{cert['name']}, {cert['address']}"))
                show_certificate(st, cert)
            if not linked:
                st.caption("Fire certificate: not found in our dataset for this address.")

    st.subheader("Fire certificate records")
    fire, _ = search(certs, query)
    if fire.empty:
        st.write("Not found in our dataset. This does not mean there is no certificate.")
    for _, cert in fire.head(20).iterrows():
        with st.container(border=True):
            st.markdown(f"**{plain(cert['name'])}**")
            st.write(plain(cert["address"]))
            st.write(plain(f"Application ID {cert['application_id']}"))
            show_certificate(st, cert)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "build":
        build(sys.argv[2] if len(sys.argv) > 2 else "certs_pdf")
    else:
        website()
