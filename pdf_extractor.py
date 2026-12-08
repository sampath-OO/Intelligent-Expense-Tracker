"""Multi-strategy digital bank & UPI statement PDF parser."""

import os
import re
from datetime import datetime
from ml_engine import categorize_transaction

MONTH_NAMES = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"

DATE_PATTERNS = [
    (rf"^({MONTH_NAMES})[a-z]*\s+(\d{{1,2}}),?\s+(\d{{4}})$", ["%b %d, %Y", "%b %d %Y"]),
    (rf"^(\d{{1,2}})[-\s]({MONTH_NAMES})[a-z]*,?[-\s](\d{{4}})$", ["%d %b %Y", "%d-%b-%Y", "%d %b, %Y"]),
    (r"^\d{4}[-/]\d{1,2}[-/]\d{1,2}$", ["%Y-%m-%d", "%Y/%m/%d"]),
    (r"^\d{1,2}[/-]\d{1,2}[/-]\d{4}$", ["%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y"]),
    (r"^\d{1,2}[/-]\d{1,2}[/-]\d{2}$", ["%d/%m/%y", "%d-%m-%y"]),
    (rf"^(\d{{1,2}})[-\s]({MONTH_NAMES})[a-z]*[-\s](\d{{2}})$", ["%d-%b-%y", "%d %b %y"]),
]

INLINE_DATE_PATTERNS = [
    (rf"\b(({MONTH_NAMES})[a-z]*\s+\d{{1,2}},?\s+\d{{4}})\b", ["%b %d, %Y", "%b %d %Y"]),
    (rf"\b(\d{{1,2}}[-\s]({MONTH_NAMES})[a-z]*,?[-\s]\d{{4}})\b", ["%d %b %Y", "%d-%b-%Y", "%d %b, %Y"]),
    (r"\b(\d{4}[-/]\d{1,2}[-/]\d{1,2})\b", ["%Y-%m-%d", "%Y/%m/%d"]),
    (r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{4})\b", ["%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y"]),
    (r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2})\b", ["%d/%m/%y", "%d-%m-%y"]),
]

LEADING_DATE_PATTERNS = [
    (rf"^((?:{MONTH_NAMES})[a-z]*\s+\d{{1,2}},?\s+\d{{4}})\b(.*)$", ["%b %d, %Y", "%b %d %Y"]),
    (rf"^(\d{{1,2}}[-\s](?:{MONTH_NAMES})[a-z]*,?[-\s]\d{{4}})\b(.*)$", ["%d %b %Y", "%d-%b-%Y", "%d %b, %Y"]),
    (r"^(\d{4}[-/]\d{1,2}[-/]\d{1,2})\b(.*)$", ["%Y-%m-%d", "%Y/%m/%d"]),
    (r"^(\d{1,2}[/-]\d{1,2}[/-]\d{4})\b(.*)$", ["%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y"]),
]

DISCARD_LINE_PREFIXES = (
    "Transaction ID", "UTR No", "Paid by", "Credited to", "XXXX", "Page ",
    "Date", "Transaction Details", "Type", "Amount", "This is a system",
    "This is an automatically", "Disclaimer", "Customer(s)", "terms-conditions",
    "Transaction Statement", "For any queries", "contact us at", "Balance",
    "Statement Period", "Account Holder", "Branch", "Currency",
)


def parse_date_str(date_str, is_exact=True):
    """Parses a standalone or inline date string into YYYY-MM-DD."""
    cleaned = (date_str or "").strip()
    patterns = DATE_PATTERNS if is_exact else INLINE_DATE_PATTERNS
    for pat, formats in patterns:
        m = re.match(pat, cleaned, re.IGNORECASE) if is_exact else re.search(pat, cleaned, re.IGNORECASE)
        if m:
            val = m.group(0) if is_exact else m.group(1)
            val = val.replace(".", "/").replace(",", " ")
            val = re.sub(r"\s+", " ", val).strip()
            for fmt in formats:
                try:
                    dt = datetime.strptime(val, fmt.replace(",", " "))
                    if dt.year > 2090:
                        dt = dt.replace(year=dt.year - 100)
                    return dt.strftime("%Y-%m-%d")
                except ValueError:
                    continue
    return None


def split_leading_date(line):
    """Extracts a leading date and any remainder text from a line (e.g. 'Nov 21, 2026 07:28 AM ...')."""
    cleaned = (line or "").strip()
    for pat, _ in LEADING_DATE_PATTERNS:
        m = re.match(pat, cleaned, re.IGNORECASE)
        if m:
            d_raw = m.group(1)
            rest = m.group(2).strip()
            parsed = parse_date_str(d_raw, is_exact=True)
            if parsed:
                return parsed, rest
    return None, ""


def clean_amount_str(val):
    """Converts currency-formatted string to float."""
    if not val or val == "-":
        return 0.0
    val_str = str(val).replace(",", "").replace("₹", "").replace("$", "").replace("€", "").replace("£", "").strip()
    val_str = re.sub(r"(?i)\b(?:rs\.?|inr|cr|dr|credit|debit)\b", "", val_str).strip()
    val_str = re.sub(r"[a-zA-Z]", "", val_str).strip()
    try:
        return float(val_str)
    except ValueError:
        return 0.0


def clean_description(desc):
    """Strips boilerplate statement footers, UTRs, and extra punctuation from descriptions."""
    if not desc:
        return "Transaction"
    d = desc
    d = re.sub(r"https?://\S+", "", d)
    d = re.sub(r"This is a (?:system|automatically) generated statement.*", "", d, flags=re.IGNORECASE)
    d = re.sub(r"Customer\(s\) are requested.*", "", d, flags=re.IGNORECASE)
    d = re.sub(r"of any errors in the statement.*", "", d, flags=re.IGNORECASE)
    d = re.sub(r"terms-conditions/.*", "", d, flags=re.IGNORECASE)
    d = re.sub(r"Disclaimer.*", "", d, flags=re.IGNORECASE)
    d = re.sub(r"Do not fall prey.*", "", d, flags=re.IGNORECASE)
    d = re.sub(r"Transaction ID.*", "", d, flags=re.IGNORECASE)
    d = re.sub(r"UTR No.*", "", d, flags=re.IGNORECASE)
    d = re.sub(r"[\-\_\*\|\#\:]+$", "", d).strip()
    d = re.sub(r"\s+", " ", d).strip()
    return d if d else "Transaction"


def detect_statement_metadata(text):
    """Identifies bank/UPI provider, masked account, and statement period from document text."""
    meta = {
        "provider": "Digital Statement",
        "account": "N/A",
        "period": "Current Cycle",
    }
    text_lower = text.lower()

    if "phonepe" in text_lower or ("transaction statement for" in text_lower and "utr no." in text_lower):
        meta["provider"] = "PhonePe UPI Statement"
    elif "google pay" in text_lower or "gpay" in text_lower:
        meta["provider"] = "Google Pay UPI Statement"
    elif "paytm" in text_lower:
        meta["provider"] = "Paytm Statement"
    elif "state bank of india" in text_lower or "sbi" in text_lower:
        meta["provider"] = "State Bank of India (SBI)"
    elif "hdfc" in text_lower:
        meta["provider"] = "HDFC Bank Statement"
    elif "icici" in text_lower:
        meta["provider"] = "ICICI Bank Statement"
    elif "axis bank" in text_lower:
        meta["provider"] = "Axis Bank Statement"
    elif "apex bank" in text_lower:
        meta["provider"] = "Apex Bank Statement"

    m_acc = re.search(r"(?:statement for|account no\.?|a/c no\.?|account number:?)\s*([0-9xX]{6,16})", text, re.IGNORECASE)
    if m_acc:
        meta["account"] = m_acc.group(1).strip()

    m_per = re.search(r"(\d{1,2}\s+[A-Za-z]{3},?\s+\d{4}\s*-\s*\d{1,2}\s+[A-Za-z]{3},?\s+\d{4})", text)
    if not m_per:
        m_per = re.search(r"Statement Period:?\s*([0-9A-Za-z\s,-]+(?:to|-)[0-9A-Za-z\s,-]+)", text, re.IGNORECASE)
    if m_per:
        meta["period"] = m_per.group(1).strip()

    return meta


def _extract_inline_type_and_amount(line):
    """
    Handles both standalone lines ('CREDIT', '₹500') and merged horizontal PhonePe/pdfplumber lines
    such as 'Received from Daddy CREDIT ₹500' or 'Paid to DEBIT ₹19'.
    Returns (entry_type_or_None, amount_float, leftover_description_text).
    """
    working = (line or "").strip()
    entry_type = None
    amt_val = 0.0

    # 1. Detect CREDIT / DEBIT / CR / DR anywhere as whole token
    m_type = re.search(r"(?:^|\s)(CREDIT|DEBIT|CR|DR)(?=\s|$)", working, re.IGNORECASE)
    if m_type:
        tok = m_type.group(1).upper()
        entry_type = "income" if tok in ("CREDIT", "CR") else "expense"
        working = (working[:m_type.start()] + " " + working[m_type.end():]).strip()

    # 2. Detect explicit currency amount (₹500, Rs. 500, INR 1,250.00) or standalone number line
    m_curr = re.search(r"(?:₹|Rs\.?|INR|\$|€|£)\s*([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)", working, re.IGNORECASE)
    if m_curr:
        amt_val = clean_amount_str(m_curr.group(1))
        working = (working[:m_curr.start()] + " " + working[m_curr.end():]).strip()
    elif re.match(r"^[0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?$", working) or re.match(r"^[0-9]+(?:\.[0-9]{1,2})?$", working):
        if not working.startswith("XXXX") and len(working) <= 12:
            amt_val = clean_amount_str(working)
            working = ""

    return entry_type, amt_val, re.sub(r"\s+", " ", working).strip()


def _parse_text_strategies(extracted_text):
    """Runs Strategy A (Block/PhonePe), Strategy B (Tabular), and Strategy C (Single-line) on extracted text."""
    lines = [line.strip() for line in extracted_text.split("\n") if line.strip()]
    metadata = detect_statement_metadata(extracted_text)

    # -------------------------------------------------------------
    # Strategy A: PhonePe / UPI & Block Parser (supports both split-cell and inline horizontal lines)
    # -------------------------------------------------------------
    i = 0
    phonepe_txs = []
    while i < len(lines):
        parsed_date, same_line_rest = split_leading_date(lines[i])
        if parsed_date and i + 1 < len(lines):
            entry_type = None
            amount = 0.0
            debit_empty = False
            desc_parts = []
            skip = 1

            # Process any remainder text on the date line itself (e.g., "07:28 AM Received from Daddy CREDIT ₹500")
            if same_line_rest:
                rem = re.sub(r"^\d{1,2}:\d{2}\s*(?:AM|PM|am|pm)?\s*", "", same_line_rest).strip()
                if rem:
                    t_in, a_in, d_in = _extract_inline_type_and_amount(rem)
                    if t_in and not entry_type:
                        entry_type = t_in
                    if a_in > 0 and amount == 0:
                        amount = a_in
                    if d_in and not any(d_in.startswith(x) for x in DISCARD_LINE_PREFIXES):
                        desc_parts.append(d_in)

            # Skip standalone time line immediately after date
            offset = 1
            if i + 1 < len(lines) and re.match(r"^\d{1,2}:\d{2}\s*(?:AM|PM|am|pm)?$", lines[i + 1]):
                offset = 2
                skip = 2

            for k in range(i + offset, min(i + offset + 11, len(lines))):
                cand = lines[k]
                next_d, _ = split_leading_date(cand)
                if next_d:
                    break

                if cand == "-":
                    debit_empty = True
                    skip = max(skip, k - i + 1)
                    continue

                if any(cand.startswith(x) for x in DISCARD_LINE_PREFIXES):
                    skip = max(skip, k - i + 1)
                    continue

                t_in, a_in, d_in = _extract_inline_type_and_amount(cand)
                if t_in and not entry_type:
                    entry_type = t_in
                if a_in > 0 and amount == 0:
                    amount = a_in
                    if debit_empty and not entry_type:
                        entry_type = "income"
                if d_in and not any(d_in.startswith(x) for x in DISCARD_LINE_PREFIXES):
                    desc_parts.append(d_in)

                skip = max(skip, k - i + 1)

            if amount > 0:
                final_desc = clean_description(" ".join(desc_parts))
                if not entry_type:
                    desc_l = final_desc.lower()
                    if any(k in desc_l for k in ["salary", "received from", "upi received", "deposit", "credit", "refund"]):
                        final_type = "income"
                    else:
                        final_type = "expense"
                else:
                    final_type = entry_type

                phonepe_txs.append({
                    "date": parsed_date,
                    "description": final_desc,
                    "amount": round(amount, 2),
                    "type": final_type,
                    "category": categorize_transaction(final_desc, final_type),
                })

            i += max(1, skip)
        else:
            i += 1

    if len(phonepe_txs) >= 2:
        return {
            "success": True,
            "transactions": phonepe_txs,
            "metadata": metadata,
            "is_scanned": False,
            "message": f"Successfully extracted {len(phonepe_txs)} transactions from {metadata['provider']}.",
        }

    # -------------------------------------------------------------
    # Strategy B: Standard Tabular Statement Parser
    # -------------------------------------------------------------
    i = 0
    table_txs = []
    while i < len(lines):
        parsed_date = parse_date_str(lines[i], is_exact=True)
        if parsed_date and i + 1 < len(lines):
            desc = lines[i + 1]
            amounts = []
            skip = 2

            for j in range(i + 2, min(i + 8, len(lines))):
                next_l = lines[j]
                if parse_date_str(next_l, is_exact=True):
                    break
                is_amt = next_l == "-" or bool(re.match(r"^[0-9,]+(?:\.[0-9]{1,2})?$", next_l.replace("₹", "").replace("$", "").strip()))
                if is_amt:
                    amounts.append(next_l)
                    skip = j - i + 1
                elif not amounts and not any(next_l.startswith(x) for x in DISCARD_LINE_PREFIXES):
                    desc += " " + next_l
                    skip = j - i + 1

            if amounts:
                tx_type = "expense"
                amount = 0.0
                if len(amounts) >= 2:
                    debit_val = clean_amount_str(amounts[0])
                    credit_val = clean_amount_str(amounts[1])
                    if credit_val > 0 and debit_val == 0:
                        tx_type = "income"
                        amount = credit_val
                    elif debit_val > 0:
                        tx_type = "expense"
                        amount = debit_val
                    else:
                        amount = max(debit_val, credit_val)
                elif len(amounts) == 1:
                    amount = clean_amount_str(amounts[0])
                    if any(k in desc.lower() for k in ["salary", "credit", "deposit", "refund"]):
                        tx_type = "income"

                if amount > 0:
                    clean_desc = clean_description(desc)
                    table_txs.append({
                        "date": parsed_date,
                        "description": clean_desc,
                        "amount": round(amount, 2),
                        "type": tx_type,
                        "category": categorize_transaction(clean_desc, tx_type),
                    })
            i += max(1, skip)
        else:
            i += 1

    if table_txs:
        return {
            "success": True,
            "transactions": table_txs,
            "metadata": metadata,
            "is_scanned": False,
            "message": f"Successfully extracted {len(table_txs)} transactions from {metadata['provider']} tables.",
        }

    # -------------------------------------------------------------
    # Strategy C: Single-line Free-form Parser (supports integer + decimal amounts)
    # -------------------------------------------------------------
    single_line_txs = []
    for line in lines:
        if any(line.startswith(x) for x in DISCARD_LINE_PREFIXES):
            continue

        parsed_date = None
        date_raw = None
        for pat, _ in INLINE_DATE_PATTERNS:
            m = re.search(pat, line, re.IGNORECASE)
            if m:
                p_date = parse_date_str(m.group(1), is_exact=False)
                if p_date:
                    parsed_date = p_date
                    date_raw = m.group(1)
                    break

        if not parsed_date:
            continue

        amounts = re.findall(r"(?:₹|Rs\.?|INR|\$|€|£)\s*([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)", line, re.IGNORECASE)
        if not amounts:
            amounts = re.findall(r"([0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{1,2}|[0-9]+\.[0-9]{1,2})", line)
        if not amounts:
            continue

        float_amts = [clean_amount_str(a) for a in amounts if clean_amount_str(a) > 0]
        if not float_amts:
            continue

        tx_amount = float_amts[0]
        line_lower = line.lower()
        is_credit = bool(re.search(r"\b(cr|credit|deposit|salary|refund|interest|stipend|received)\b", line_lower))
        is_debit = bool(re.search(r"\b(dr|debit|withdrawal|paid|payment|upi|pos|atm|purchase)\b", line_lower))
        tx_type = "income" if (is_credit and not is_debit) else "expense"

        desc_clean = line.replace(date_raw, "")
        for a in amounts:
            desc_clean = desc_clean.replace(a, "")
        desc_clean = re.sub(r"(?:₹|Rs\.?|INR|\$|€|£)", "", desc_clean, flags=re.IGNORECASE)
        desc_clean = re.sub(r"\b(cr|dr|credit|debit|inr|usd|eur)\b", "", desc_clean, flags=re.IGNORECASE)
        desc_clean = re.sub(r"[\/,\|\:\-\*\#]+", " ", desc_clean)
        desc_clean = clean_description(desc_clean)

        single_line_txs.append({
            "date": parsed_date,
            "description": desc_clean[:100],
            "amount": round(tx_amount, 2),
            "type": tx_type,
            "category": categorize_transaction(desc_clean, tx_type),
        })

    if single_line_txs:
        return {
            "success": True,
            "transactions": single_line_txs,
            "metadata": metadata,
            "is_scanned": False,
            "message": f"Successfully extracted {len(single_line_txs)} transactions.",
        }

    return None


def _read_with_pdfplumber(file_path):
    """Extracts text cleanly using pdfplumber if installed."""
    text = ""
    try:
        import pdfplumber
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text += "\n" + (page.extract_text() or "")
    except Exception:
        pass
    return text


def _read_with_pypdf(file_path):
    """Extracts text cleanly using pypdf fallback."""
    text = ""
    try:
        import pypdf
        reader = pypdf.PdfReader(file_path)
        for page in reader.pages:
            text += "\n" + (page.extract_text() or "")
    except Exception:
        pass
    return text


def extract_from_pdf(file_path):
    """
    Extracts transactions from bank or UPI statement PDFs (PhonePe, GPay, Paytm, SBI, HDFC, ICICI, etc.).
    Tries both pdfplumber and pypdf text engines to maximize format compatibility.
    """
    if not os.path.exists(file_path):
        return {
            "success": False,
            "transactions": [],
            "is_scanned": False,
            "message": "File not found.",
        }

    texts = []
    t_plumber = _read_with_pdfplumber(file_path)
    if t_plumber.strip():
        texts.append(t_plumber)
    t_pypdf = _read_with_pypdf(file_path)
    if t_pypdf.strip() and t_pypdf != t_plumber:
        texts.append(t_pypdf)

    if not texts:
        return {
            "success": False,
            "transactions": [],
            "is_scanned": True,
            "message": "This PDF appears to be a scanned image or contains no selectable digital text. Please upload a digital bank statement with selectable text.",
        }

    combined_len = max(len(re.sub(r"\s+", "", t)) for t in texts)
    if combined_len < 25:
        return {
            "success": False,
            "transactions": [],
            "is_scanned": True,
            "message": "This PDF appears to be a scanned image or contains no selectable digital text. Please upload a digital bank statement with selectable text.",
        }

    best_result = None
    for txt in texts:
        res = _parse_text_strategies(txt)
        if res and res.get("success"):
            if not best_result or len(res["transactions"]) > len(best_result["transactions"]):
                best_result = res

    if best_result:
        return best_result

    return {
        "success": False,
        "transactions": [],
        "is_scanned": False,
        "message": "No structured transactions could be detected in this PDF. Please verify the file format or enter transactions manually.",
    }
