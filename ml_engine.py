import re
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest

CATEGORY_KEYWORDS = {
    "Food & Dining": [
        "swiggy", "zomato", "restaurant", "cafe", "mcdonald", "kfc", "starbucks",
        "domino", "pizza", "burger", "dine", "food", "bakery", "bar", "kitchen",
        "grocery", "supermarket", "super market", "instamart", "blinkit", "zepto", "bigbasket",
        "meat", "dairy", "subway", "dunkin", "coffee", "bistro", "eats", "hotel",
        "tiffin", "mess", "canteen", "tea", "bakes", "juices", "sweets", "palkavva",
        "provisions", "mart", "rice", "veg", "fruits", "dhaba", "bhavan", "fast food"
    ],
    "Shopping & Retail": [
        "amazon", "flipkart", "myntra", "zara", "h&m", "cloth", "apparel", "retail",
        "mall", "store", "electronics", "croma", "reliance digital", "shopping",
        "shoes", "footwear", "fashion", "ikea", "decathlon", "ajio", "nykaa",
        "lifestyle", "shoppers stop", "tatacliq", "aliexpress", "boutique", "textiles",
        "silks", "readymade", "jewellers", "fancy", "traders", "agencies", "enterprises"
    ],
    "Travel & Transport": [
        "uber", "ola", "rapido", "metro", "irctc", "rail", "flight", "indigo",
        "air india", "fuel", "petrol", "diesel", "hpcl", "bpcl", "ioccl", "shell",
        "toll", "fastag", "bus", "redbus", "transport", "cab", "auto", "parking",
        "airlines", "makemytrip", "goibibo", "yatra", "cleartrip", "apsrtc", "ksrtc",
        "msrtc", "corporation", "travels", "railway", "ticket", "chennai transport",
        "state transport", "villupuram transport"
    ],
    "Entertainment & Recreation": [
        "netflix", "spotify", "hotstar", "prime video", "cinema", "pvr", "inox",
        "movie", "theatre", "gaming", "steam", "playstation", "concert", "event",
        "bookmyshow", "youtube", "disney", "apple music", "audible", "game", "multiplex", "resort"
    ],
    "Healthcare & Medical": [
        "hospital", "clinic", "pharmacy", "apollo", "medplus", "1mg", "pharmeasy",
        "doctor", "dental", "diagnostic", "pathology", "lab", "medicine", "health",
        "opticals", "wellness", "therapist", "dr.", "chemist", "medical", "nursing",
        "healthcare", "drugs", "saveetha institute of medical"
    ],
    "Bills & Utilities": [
        "electricity", "water bill", "bescom", "cesc", "gas", "indane", "hp gas",
        "broadband", "wifi", "airtel", "jio", "vi", "vodafone", "bill payment",
        "recharge", "dth", "tata sky", "maintenance", "rent", "tax", "insurance",
        "lic", "utility", "postpaid", "cylinder", "bescom", "tneb"
    ],
    "Education & Learning": [
        "school", "college", "university", "tuition", "course", "udemy", "coursera",
        "books", "stationery", "academy", "institute", "exam fee", "coaching",
        "skillshare", "edx", "tutor", "training", "polytechnic", "sciences", "vidyalaya", "library"
    ],
    "Allowances & Gifts": [
        "daddy", "father", "mom", "mother", "family", "parents", "brother", "sister", "allowance", "pocket money"
    ],
    "Salary & Income": [
        "salary", "payroll", "dividend", "interest", "stipend", "bonus",
        "freelance", "cashback", "credit interest", "consulting", "reimbursement",
        "incentive", "neft credit", "imps credit", "ach credit", "neft", "imps"
    ]
}

def categorize_transaction(description, tx_type="expense"):
    """
    Intelligent transaction classifier.
    Eliminates generic 'Others' by recognizing UPI P2P transfers, commercial entities, and family support.
    """
    if not description:
        return "General Expenses" if tx_type == "expense" else "Salary & Income"

    desc_lower = description.lower()

    # 1. Income categorization
    if tx_type == "income":
        for kw in CATEGORY_KEYWORDS["Allowances & Gifts"]:
            if kw in desc_lower:
                return "Allowances & Gifts"
        for kw in CATEGORY_KEYWORDS["Salary & Income"]:
            if kw in desc_lower:
                return "Salary & Income"
        if "received from" in desc_lower or "upi received" in desc_lower:
            return "Salary & Income"
        return "Salary & Income"

    # 2. Expense: Check specific commercial and vendor keywords first
    for category, keywords in CATEGORY_KEYWORDS.items():
        if category in ("Salary & Income", "Allowances & Gifts"):
            continue
        for kw in keywords:
            if " " in kw:
                if kw in desc_lower:
                    return category
            else:
                if re.search(r"\b" + re.escape(kw) + r"\b", desc_lower):
                    return category

    # 3. Smart UPI Person vs Merchant detection
    # If the transaction is "Paid to <Contact/Person Name>", classify as Personal & P2P Transfers
    if desc_lower.startswith("paid to"):
        recipient = desc_lower.replace("paid to", "").strip()
        # Check if recipient has commercial keywords
        commercial_terms = [
            "store", "shop", "centre", "center", "mart", "super", "market", "hotel", "bhavan",
            "mess", "tiffin", "canteen", "transport", "travels", "medical", "pharmacy", "agency",
            "enterprises", "traders", "bakery", "sweets", "dairy", "fuel", "petrol", "auto"
        ]
        if any(term in recipient for term in commercial_terms):
            for category, keywords in CATEGORY_KEYWORDS.items():
                if category in ("Salary & Income", "Allowances & Gifts"):
                    continue
                if any(kw in recipient for kw in keywords):
                    return category
            return "Shopping & Retail"
        else:
            # Person-to-person transfer (e.g. Paid to Khadeer, Paid to Varun, Paid to Naga Sai)
            return "Personal & P2P Transfers"

    return "General Expenses"

def analyze_spending_patterns(transactions_df):
    if transactions_df.empty or len(transactions_df[transactions_df["type"] == "expense"]) == 0:
        return {
            "has_data": False,
            "message": "Insufficient expense data available for spending pattern analysis. Please upload or add more transactions."
        }

    expenses_df = transactions_df[transactions_df["type"] == "expense"].copy()
    expenses_df["amount"] = pd.to_numeric(expenses_df["amount"], errors="coerce").fillna(0)
    expenses_df["date"] = pd.to_datetime(expenses_df["date"], errors="coerce")
    expenses_df = expenses_df.dropna(subset=["date"])

    if expenses_df.empty:
        return {"has_data": False, "message": "Invalid date or amount formats in transactions."}

    total_spent = float(expenses_df["amount"].sum())
    tx_count = len(expenses_df)
    avg_per_tx = float(expenses_df["amount"].mean())
    max_tx = expenses_df.loc[expenses_df["amount"].idxmax()]

    # Micro-transactions audit (< ₹50)
    micro_txs = expenses_df[expenses_df["amount"] <= 50.0]
    micro_count = len(micro_txs)
    micro_total = float(micro_txs["amount"].sum())

    min_date = expenses_df["date"].min()
    max_date = expenses_df["date"].max()
    days_active = max(1, (max_date - min_date).days + 1)
    daily_avg = total_spent / days_active

    cat_group = expenses_df.groupby("category")["amount"].agg(["sum", "count"]).reset_index()
    cat_group["percentage"] = (cat_group["sum"] / total_spent * 100).round(1)
    cat_group = cat_group.sort_values(by="sum", ascending=False)
    top_category = cat_group.iloc[0]["category"] if not cat_group.empty else "N/A"
    top_cat_amount = float(cat_group.iloc[0]["sum"]) if not cat_group.empty else 0.0

    expenses_df["day_name"] = expenses_df["date"].dt.day_name()
    day_group = expenses_df.groupby("day_name")["amount"].sum()
    top_spending_day = day_group.idxmax() if not day_group.empty else "N/A"

    expenses_df["is_weekend"] = expenses_df["date"].dt.dayofweek.isin([5, 6])
    weekend_spent = float(expenses_df[expenses_df["is_weekend"]]["amount"].sum())
    weekday_spent = float(expenses_df[~expenses_df["is_weekend"]]["amount"].sum())

    return {
        "has_data": True,
        "total_spent": round(total_spent, 2),
        "tx_count": tx_count,
        "avg_per_tx": round(avg_per_tx, 2),
        "daily_avg": round(daily_avg, 2),
        "days_active": days_active,
        "micro_count": micro_count,
        "micro_total": round(micro_total, 2),
        "top_category": top_category,
        "top_cat_amount": round(top_cat_amount, 2),
        "top_spending_day": top_spending_day,
        "weekend_spent": round(weekend_spent, 2),
        "weekday_spent": round(weekday_spent, 2),
        "max_tx": {
            "description": str(max_tx["description"]),
            "amount": float(max_tx["amount"]),
            "date": max_tx["date"].strftime("%Y-%m-%d"),
            "category": str(max_tx["category"])
        },
        "category_summary": cat_group.to_dict(orient="records")
    }

def detect_unusual_transactions(transactions_df, contamination=0.05):
    if transactions_df.empty:
        return []

    expenses = transactions_df[transactions_df["type"] == "expense"].copy()
    if len(expenses) < 5:
        return []

    expenses["amount"] = pd.to_numeric(expenses["amount"], errors="coerce").fillna(0)
    expenses["date"] = pd.to_datetime(expenses["date"], errors="coerce")
    expenses = expenses.dropna(subset=["date"])

    if len(expenses) < 5:
        return []

    features = pd.DataFrame({
        "amount": expenses["amount"],
        "day": expenses["date"].dt.day
    })

    effective_contamination = min(0.15, max(0.02, 1.0 / len(expenses)))

    try:
        model = IsolationForest(
            contamination=effective_contamination,
            random_state=42,
            n_estimators=100
        )
        model.fit(features)
        predictions = model.predict(features)
        decision_scores = model.decision_function(features)

        expenses["is_unusual"] = predictions == -1
        expenses["anomaly_score"] = decision_scores

        flagged = expenses[expenses["is_unusual"]].sort_values(by="amount", ascending=False)
        mean_amount = float(expenses["amount"].mean())
        std_amount = float(expenses["amount"].std()) if len(expenses) > 1 else 1.0

        unusual_list = []
        for _, row in flagged.iterrows():
            amt = float(row["amount"])
            deviation = (amt - mean_amount) / std_amount if std_amount > 0 else 0
            reason = f"₹{amt:,.2f} deviates significantly from your average expense of ₹{mean_amount:,.2f}" if amt > mean_amount else f"Unusual spending timing pattern on {row['date'].strftime('%b %d')}"

            unusual_list.append({
                "id": int(row.get("id", 0)),
                "date": row["date"].strftime("%Y-%m-%d"),
                "description": str(row["description"]),
                "category": str(row["category"]),
                "amount": amt,
                "deviation_ratio": round(deviation, 2),
                "reason": reason,
                "disclaimer": "Statistically unusual transaction flag based on your spending history. This is an informational anomaly, not a confirmed fraudulent transaction."
            })

        return unusual_list
    except Exception as e:
        print("Anomaly detection error:", e)
        return []

def compare_monthly_spending(transactions_df):
    if transactions_df.empty:
        return {"has_comparison": False, "message": "No transaction data available."}

    df = transactions_df[transactions_df["type"] == "expense"].copy()
    if df.empty:
        return {"has_comparison": False, "message": "No expense transactions recorded."}

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
    df = df.dropna(subset=["date"])
    df["month_year"] = df["date"].dt.strftime("%Y-%m")

    unique_months = sorted(df["month_year"].unique())
    if len(unique_months) < 2:
        current_mth = unique_months[0] if unique_months else "N/A"
        current_spent = float(df[df["month_year"] == current_mth]["amount"].sum())
        return {
            "has_comparison": False,
            "message": f"Only one month of data ({current_mth}) is available. Upload additional statements to enable Month-over-Month comparative analysis.",
            "current_month": current_mth,
            "current_total": round(current_spent, 2)
        }

    latest_month = unique_months[-1]
    prev_month = unique_months[-2]

    curr_df = df[df["month_year"] == latest_month]
    prev_df = df[df["month_year"] == prev_month]

    curr_total = float(curr_df["amount"].sum())
    prev_total = float(prev_df["amount"].sum())

    diff_amount = curr_total - prev_total
    percent_change = ((diff_amount / prev_total) * 100) if prev_total > 0 else 0.0

    curr_cat = curr_df.groupby("category")["amount"].sum().to_dict()
    prev_cat = prev_df.groupby("category")["amount"].sum().to_dict()

    category_changes = []
    all_cats = set(curr_cat.keys()).union(set(prev_cat.keys()))

    for cat in all_cats:
        c_val = float(curr_cat.get(cat, 0.0))
        p_val = float(prev_cat.get(cat, 0.0))
        c_diff = c_val - p_val
        c_pct = ((c_diff / p_val) * 100) if p_val > 0 else (100.0 if c_val > 0 else 0.0)

        category_changes.append({
            "category": cat,
            "current": round(c_val, 2),
            "latest": round(c_val, 2),
            "previous": round(p_val, 2),
            "prev": round(p_val, 2),
            "difference": round(c_diff, 2),
            "diff": round(c_diff, 2),
            "percent_change": round(c_pct, 1),
            "increased": c_diff > 0
        })

    category_changes.sort(key=lambda x: abs(x["difference"]), reverse=True)

    return {
        "has_comparison": True,
        "latest_month": latest_month,
        "prev_month": prev_month,
        "curr_total": round(curr_total, 2),
        "latest_total": round(curr_total, 2),
        "prev_total": round(prev_total, 2),
        "diff_amount": round(diff_amount, 2),
        "percent_change": round(percent_change, 1),
        "increased": diff_amount > 0,
        "category_changes": category_changes,
        "category_comparison": category_changes
    }

def compute_financial_health_audit(transactions_df, budget_utilization=None):
    """
    Computes an executive-grade AI Financial Health Audit & Diagnosis.
    Returns comprehensive spending health metrics, 50/30/20 breakdown,
    category surge analysis, micro-leakage analysis, anomaly reviews, and a 30-day recovery roadmap.
    """
    if transactions_df.empty:
        return {
            "has_data": False,
            "total_income": 0.0,
            "total_expense": 0.0,
            "balance": 0.0,
            "savings_rate": 0.0,
            "health_grade": "Grade A — Baseline Standby",
            "grade_code": "A",
            "health_status": "No transaction records found for this period.",
            "executive_summary": "No transaction records found for this evaluation period. Ingest bank statements to activate automated AI diagnostics.",
            "rule_50_30_20": {
                "needs_amount": 0.0, "needs_pct": 0.0, "needs_benchmark": 50.0, "needs_variance": 0.0, "needs_status": "Optimal",
                "wants_amount": 0.0, "wants_pct": 0.0, "wants_benchmark": 30.0, "wants_variance": 0.0, "wants_status": "Optimal",
                "savings_amount": 0.0, "savings_pct": 0.0, "savings_benchmark": 20.0, "savings_variance": 0.0, "savings_status": "Optimal",
                "ai_commentary": "Awaiting expense ingestion to diagnose 50/30/20 budget alignment."
            },
            "category_surges": [],
            "micro_leakage": {"count": 0, "total_amount": 0.0, "pct_of_total": 0.0, "annualized_projection": 0.0, "detected": False, "explanation": "No micro-expense leakage detected.", "prescription": "Maintain vigilance on recurring UPI taps."},
            "anomalies": [],
            "recovery_roadmap": [],
            "solutions": [],
            "forecast": {"has_forecast": False, "projected_spend": 0.0, "daily_burn_rate": 0.0, "breach_warnings": []},
            "recurring_commitments": {"items": [], "monthly_total": 0.0, "annual_total": 0.0},
            "has_overspending": False,
            "total_overspend_amount": 0.0,
            "overspent_categories": []
        }

    expenses_df = transactions_df[transactions_df["type"] == "expense"].copy()
    income_df = transactions_df[transactions_df["type"] == "income"].copy()

    total_income = float(income_df["amount"].sum()) if not income_df.empty else 0.0
    total_expense = float(expenses_df["amount"].sum()) if not expenses_df.empty else 0.0
    balance = total_income - total_expense
    savings_rate = (balance / total_income * 100.0) if total_income > 0 else 0.0

    # Overspent budget items
    overspent_items = []
    total_overspend = 0.0
    if budget_utilization and budget_utilization.get("items"):
        for b in budget_utilization["items"]:
            if b.get("status") == "exceeded" and b.get("allocated", 0) > 0:
                surplus = b["spent"] - b["allocated"]
                total_overspend += surplus
                overspent_items.append({
                    "category": b["category"],
                    "allocated": b["allocated"],
                    "spent": b["spent"],
                    "overspent_by": surplus,
                    "percentage": b["percentage"]
                })

    # Health Grade Determination
    if total_income > 0:
        net_ratio = balance / total_income
        if total_overspend > 0 or net_ratio < 0:
            health_grade = "Grade D — Critical Overspending Deficit"
            grade_code = "D"
        elif net_ratio < 0.10:
            health_grade = "Grade C — Borderline Reserves (High Volatility)"
            grade_code = "C"
        elif net_ratio < 0.25:
            health_grade = "Grade B — Stable Financial Equilibrium"
            grade_code = "B"
        elif net_ratio < 0.40:
            health_grade = "Grade A — High Capital Efficiency"
            grade_code = "A"
        else:
            health_grade = "Grade A+ — Pristine Financial Discipline"
            grade_code = "A+"
    else:
        health_grade = "Grade B — Baseline Operating Mode (Unlinked Salary Inflow)"
        grade_code = "B"

    # Executive Summary Narrative
    if total_income > 0:
        if balance > 0:
            if savings_rate >= 20.0:
                summary_narrative = (
                    f"Your current cash flow demonstrates strong financial resilience with a net savings rate of {savings_rate:.1f}%, "
                    f"exceeding the standard 20% benchmark. Liquid retained capital stands at ₹{balance:,.2f}. Continued discipline in "
                    f"maintaining discretionary expenditure within established bounds will compound your capital growth."
                )
            else:
                summary_narrative = (
                    f"Your monthly net savings rate is currently {savings_rate:.1f}%, falling below the recommended 20% capital preservation standard. "
                    f"While cash flow remains positive (+₹{balance:,.2f}), discretionary spending represents an elevated proportion of your total income, "
                    f"increasing vulnerability to unexpected financial shocks."
                )
        else:
            summary_narrative = (
                f"Critical Financial Alert: Total expenses exceed recognized income by ₹{abs(balance):,.2f}, resulting in an active cash flow deficit "
                f"(-{abs(savings_rate):.1f}%). Immediate expenditure rationing and debt avoidance measures are strongly advised to restore capital equilibrium."
            )
    else:
        summary_narrative = (
            f"Expenses totaling ₹{total_expense:,.2f} have been recorded across {len(expenses_df)} debits without corresponding recorded salary or income credits. "
            f"Ensure digital statement deposits are ingested to unlock complete ratio benchmarking."
        )

    # 50/30/20 Rule Analysis
    needs_cats = ["Bills & Utilities", "Healthcare & Medical", "Travel & Transport", "Education & Learning", "Groceries & Supermarket", "General Expenses"]
    wants_cats = ["Food & Dining", "Shopping & Retail", "Entertainment & Recreation", "Personal & P2P Transfers", "Personal Transfers", "Others"]

    needs_spent = float(expenses_df[expenses_df["category"].isin(needs_cats)]["amount"].sum()) if not expenses_df.empty else 0.0
    wants_spent = float(expenses_df[expenses_df["category"].isin(wants_cats)]["amount"].sum()) if not expenses_df.empty else 0.0
    retained_savings = max(0.0, balance)

    base_flow = total_income if total_income > 0 else (total_expense or 1.0)
    needs_pct = (needs_spent / base_flow) * 100.0
    wants_pct = (wants_spent / base_flow) * 100.0
    savings_pct = (retained_savings / base_flow) * 100.0

    needs_variance = needs_pct - 50.0
    wants_variance = wants_pct - 30.0
    savings_variance = savings_pct - 20.0

    if wants_pct > 35.0:
        wants_commentary = (
            f"Discretionary spending ('Wants') consumes {wants_pct:.1f}% of resources (exceeding the optimal 30% ceiling). "
            f"Trimming discretionary lifestyle outlays by ₹{(wants_spent - base_flow * 0.30):,.2f}/month will directly restore your target 20% savings velocity."
        )
    elif wants_pct <= 30.0:
        wants_commentary = f"Discretionary spending is well calibrated at {wants_pct:.1f}% of income, comfortably below the 30% upper ceiling."
    else:
        wants_commentary = f"Discretionary spending is slightly elevated at {wants_pct:.1f}%. Minor adjustments to dining and entertainment will keep it under control."

    rule_50_30_20 = {
        "needs_amount": round(needs_spent, 2),
        "needs_pct": round(needs_pct, 1),
        "needs_benchmark": 50.0,
        "needs_variance": round(needs_variance, 1),
        "needs_status": "Over (+%.1f%%)" % needs_variance if needs_variance > 2 else ("Under (%.1f%%)" % needs_variance if needs_variance < -2 else "Optimal"),
        "wants_amount": round(wants_spent, 2),
        "wants_pct": round(wants_pct, 1),
        "wants_benchmark": 30.0,
        "wants_variance": round(wants_variance, 1),
        "wants_status": "Over (+%.1f%%)" % wants_variance if wants_variance > 2 else ("Under (%.1f%%)" % wants_variance if wants_variance < -2 else "Optimal"),
        "savings_amount": round(retained_savings, 2),
        "savings_pct": round(savings_pct, 1),
        "savings_benchmark": 20.0,
        "savings_variance": round(savings_variance, 1),
        "savings_status": "Surplus (+%.1f%%)" % savings_variance if savings_variance > 2 else ("Deficit (%.1f%%)" % savings_variance if savings_variance < -2 else "Optimal"),
        "ai_commentary": wants_commentary
    }

    # Micro-Expense Leakage (< ₹50)
    micro_df = expenses_df[expenses_df["amount"] <= 50.0]
    micro_count = len(micro_df)
    micro_total = float(micro_df["amount"].sum()) if not micro_df.empty else 0.0
    micro_pct = (micro_total / total_expense * 100.0) if total_expense > 0 else 0.0
    annualized_leakage = micro_total * 12.0

    micro_leakage = {
        "count": micro_count,
        "total_amount": round(micro_total, 2),
        "pct_of_total": round(micro_pct, 1),
        "annualized_projection": round(annualized_leakage, 2),
        "detected": micro_count >= 5,
        "explanation": f"Identified {micro_count} micro-payments of ₹50 or less totaling ₹{micro_total:,.2f}. High-frequency UPI payments for tea, snacks, and convenience purchases compound into an estimated ₹{annualized_leakage:,.2f} in unseen annual outflow.",
        "prescription": f"Allocate a fixed weekly cash envelope or separate pre-funded digital wallet (e.g. ₹{max(200.0, micro_total/4):,.0f}/week) to enforce an automated ceiling on micro-leakage."
    }

    # Anomaly Analysis (Isolation Forest)
    anomalies = detect_unusual_transactions(transactions_df)

    # Category Surges & Solutions
    category_surges = []
    solutions = []
    if overspent_items:
        for item in overspent_items:
            cat = item["category"]
            over = item["overspent_by"]
            pct = item["percentage"]
            sol = {
                "category": cat,
                "title": f"Freeze & Cap {cat} Discretionary Spending",
                "severity": "danger",
                "impact": f"Save ₹{over:,.2f}/mo",
                "description": f"Actual spend of ₹{item['spent']:,.2f} exceeded your allocated limit of ₹{item['allocated']:,.2f} by ₹{over:,.2f} ({pct:.0f}% utilization). Enforce an immediate expenditure freeze on {cat} for the remainder of the billing period.",
                "root_cause": f"Concentration of discretionary purchases and lack of real-time mid-month spend alerts led to exceeding the {cat} limit."
            }
            category_surges.append(sol)
            solutions.append(sol)

    # P2P Transfer check
    p2p_df = expenses_df[expenses_df["category"].isin(["Personal & P2P Transfers", "Personal Transfers"])]
    if not p2p_df.empty and len(p2p_df) >= 6:
        p2p_sum = float(p2p_df["amount"].sum())
        p2p_sol = {
            "category": "Personal & P2P Transfers",
            "title": "Consolidate High-Frequency P2P Transfers",
            "severity": "warning",
            "impact": f"Target Savings: ₹{p2p_sum * 0.20:,.2f}/mo",
            "description": f"Recorded {len(p2p_df)} individual peer transfers aggregating to ₹{p2p_sum:,.2f}. Unbudgeted peer-to-peer transfers create significant cash drift.",
            "root_cause": "Frequent informal digital transfers without strict monthly caps."
        }
        solutions.append(p2p_sol)

    # Micro-transaction solution
    if micro_count >= 8:
        solutions.append({
            "category": "Micro-Expenses",
            "title": "Plug Sub-₹50 Micro-Expense Drain",
            "severity": "info",
            "impact": f"Prevent Leakage: ₹{micro_total:,.2f}/mo",
            "description": micro_leakage["explanation"],
            "root_cause": "Frictionless instant UPI micro-payments escaping conscious budgeting."
        })

    # 50/30/20 Discretionary Realignment solution
    if wants_pct > 35.0:
        surplus_wants = wants_spent - (base_flow * 0.30)
        solutions.append({
            "category": "Discretionary Lifestyle",
            "title": "50/30/20 Discretionary Capital Rebalancing",
            "severity": "warning",
            "impact": f"Recapture: ₹{surplus_wants:,.2f}/mo",
            "description": f"Wants currently consume {wants_pct:.1f}% of income (ideal: 30%). Trimming discretionary outlays by ₹{surplus_wants:,.2f} will elevate net savings to 20%.",
            "root_cause": "Elevated dining out, shopping retail, and entertainment expenditure."
        })

    # Prescriptive 30-Day Recovery Roadmap
    roadmap = [
        {
            "week": "Week 1 (Days 1–7)",
            "phase": "Immediate Triage & Budget Freeze",
            "action": "Halt discretionary outlays in overspent categories. Audit all pending recurring payments.",
            "target_savings": f"₹{max(500.0, total_overspend * 0.50):,.2f}" if total_overspend > 0 else "₹1,000.00"
        },
        {
            "week": "Week 2 (Days 8–14)",
            "phase": "Micro-Leakage & Subscription Audit",
            "action": "Review digital subscriptions; switch high-frequency small UPI taps to a pre-funded weekly pocket allowance.",
            "target_savings": f"₹{max(300.0, micro_total):,.2f}"
        },
        {
            "week": "Week 3 (Days 15–21)",
            "phase": "Impulse Cooling Guardrail",
            "action": "Implement a strict 48-hour cooling-off rule on any non-essential purchase exceeding ₹500.",
            "target_savings": f"₹{max(750.0, wants_spent * 0.15):,.2f}" if wants_spent > 0 else "₹1,200.00"
        },
        {
            "week": "Week 4 (Days 22–30)",
            "phase": "Automated Pay-Yourself-First System",
            "action": "Schedule an automatic recurring transfer of 20% of income directly into high-yield savings on salary day.",
            "target_savings": f"₹{max(2000.0, total_income * 0.20):,.2f}" if total_income > 0 else "₹2,500.00"
        }
    ]

    # Forecast and Recurring Commitments for holistic audit
    forecast_data = forecast_month_end(transactions_df, budget_utilization=budget_utilization)
    recurring_data = detect_recurring_commitments(transactions_df)

    return {
        "has_data": True,
        "total_income": round(total_income, 2),
        "total_expense": round(total_expense, 2),
        "balance": round(balance, 2),
        "savings_rate": round(savings_rate, 1),
        "health_grade": health_grade,
        "grade_code": grade_code,
        "health_status": summary_narrative,
        "executive_summary": summary_narrative,
        "rule_50_30_20": rule_50_30_20,
        "category_surges": category_surges,
        "micro_leakage": micro_leakage,
        "anomalies": anomalies,
        "recovery_roadmap": roadmap,
        "solutions": solutions,
        "forecast": forecast_data,
        "recurring_commitments": recurring_data,
        "has_overspending": len(overspent_items) > 0 or total_expense > total_income,
        "total_overspend_amount": round(total_overspend, 2),
        "overspent_categories": overspent_items
    }

def generate_overspending_solutions(transactions_df, budget_utilization=None):
    """
    Diagnoses budget overspending and calculates concrete, actionable solutions.
    Leverages compute_financial_health_audit for unified diagnosis.
    """
    return compute_financial_health_audit(transactions_df, budget_utilization)

def generate_personalized_recommendations(transactions_df, budget_utilization=None):
    recommendations = []

    if transactions_df.empty:
        return [
            {
                "type": "starter",
                "severity": "info",
                "title": "Welcome to Intelligent Insights",
                "message": "Upload your monthly bank statement or add transactions to receive personalized AI spending insights."
            }
        ]

    expenses_df = transactions_df[transactions_df["type"] == "expense"].copy()
    income_df = transactions_df[transactions_df["type"] == "income"].copy()

    total_income = float(income_df["amount"].sum()) if not income_df.empty else 0.0
    total_expense = float(expenses_df["amount"].sum()) if not expenses_df.empty else 0.0

    # Overspending solutions
    overspend_analysis = generate_overspending_solutions(transactions_df, budget_utilization)
    for sol in overspend_analysis["solutions"]:
        recommendations.append({
            "type": "solution",
            "severity": sol["severity"],
            "title": sol["title"],
            "message": f"{sol['description']} ({sol['impact']})"
        })

    # Monthly Comparative Recommendation
    comparison = compare_monthly_spending(transactions_df)
    if comparison.get("has_comparison"):
        curr_mth = comparison["latest_month"]
        prev_mth = comparison["prev_month"]
        pct = comparison["percent_change"]
        diff = comparison["diff_amount"]

        if pct > 10:
            recommendations.append({
                "type": "trend",
                "severity": "warning",
                "title": f"Spending Spike in {curr_mth}",
                "message": f"Your overall expenses increased by {pct:.1f}% (+₹{diff:,.2f}) compared to {prev_mth}."
            })
        elif pct < -5:
            recommendations.append({
                "type": "trend",
                "severity": "success",
                "title": f"Disciplined Spending in {curr_mth}",
                "message": f"Well done! You spent {abs(pct):.1f}% less (-₹{abs(diff):,.2f}) in {curr_mth} compared to {prev_mth}."
            })

    if not recommendations:
        recommendations.append({
            "type": "healthy",
            "severity": "success",
            "title": "Financial Habits On Track",
            "message": "Your current spending shows balanced patterns across categories without abnormal surges."
        })

    return recommendations

# =============================================================
# Predictive Analytics & AI Wealth Copilot Engines
# =============================================================

def forecast_month_end(transactions_df, target_month=None, budget_utilization=None):
    """
    Projects end-of-month total outflow based on current burn rate and calendar pace,
    and flags categories projected to exceed their allocated budgets.
    """
    import calendar
    from datetime import datetime

    if transactions_df.empty:
        return {"has_forecast": False, "projected_spend": 0.0, "daily_burn_rate": 0.0, "breach_warnings": []}

    df = transactions_df.copy()
    df["date_dt"] = pd.to_datetime(df["date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)
    df = df.dropna(subset=["date_dt"])

    expenses = df[df["type"] == "expense"].copy()
    if expenses.empty:
        return {"has_forecast": False, "projected_spend": 0.0, "daily_burn_rate": 0.0, "breach_warnings": []}

    expenses["month_str"] = expenses["date_dt"].dt.strftime("%Y-%m")
    if not target_month:
        target_month = sorted(expenses["month_str"].unique())[-1]

    m_exp = expenses[expenses["month_str"] == target_month]
    if m_exp.empty:
        target_month = sorted(expenses["month_str"].unique())[-1]
        m_exp = expenses[expenses["month_str"] == target_month]

    try:
        year_int, month_int = map(int, target_month.split("-"))
    except Exception:
        now = datetime.now()
        year_int, month_int = now.year, now.month

    _, total_days = calendar.monthrange(year_int, month_int)
    now = datetime.now()
    if year_int == now.year and month_int == now.month:
        elapsed_days = max(1, now.day)
    else:
        elapsed_days = max(1, int(m_exp["date_dt"].dt.day.max()))

    current_spend = float(m_exp["amount"].sum())
    daily_burn = current_spend / elapsed_days
    projected_spend = daily_burn * total_days
    days_remaining = max(0, total_days - elapsed_days)

    m_inc = df[(df["type"] == "income") & (df["date_dt"].dt.strftime("%Y-%m") == target_month)]
    month_income = float(m_inc["amount"].sum()) if not m_inc.empty else 0.0
    projected_net = month_income - projected_spend if month_income > 0 else 0.0

    # Early warning for categories trending toward budget breach
    breach_warnings = []
    if budget_utilization and budget_utilization.get("items"):
        cat_spend = m_exp.groupby("category")["amount"].sum().to_dict()
        for b in budget_utilization["items"]:
            alloc = float(b.get("allocated", 0.0))
            cat = b.get("category", "")
            if alloc > 0:
                spent_so_far = float(cat_spend.get(cat, b.get("spent", 0.0)))
                proj_cat = (spent_so_far / elapsed_days) * total_days
                if proj_cat > alloc and spent_so_far <= alloc:
                    breach_warnings.append({
                        "category": cat,
                        "allocated": round(alloc, 2),
                        "current_spent": round(spent_so_far, 2),
                        "projected_spend": round(proj_cat, 2),
                        "projected_overrun": round(proj_cat - alloc, 2)
                    })

    return {
        "has_forecast": True,
        "target_month": target_month,
        "elapsed_days": elapsed_days,
        "total_days": total_days,
        "days_remaining": days_remaining,
        "current_spend": round(current_spend, 2),
        "daily_burn_rate": round(daily_burn, 2),
        "projected_spend": round(projected_spend, 2),
        "month_income": round(month_income, 2),
        "projected_net": round(projected_net, 2),
        "breach_warnings": breach_warnings
    }

def detect_recurring_commitments(transactions_df):
    """
    Detects recurring bills, subscriptions, and periodic merchant transfers
    across transaction history and estimates monthly & annualized run-rates.
    """
    if transactions_df.empty:
        return {"items": [], "monthly_total": 0.0, "annual_total": 0.0}

    expenses = transactions_df[transactions_df["type"] == "expense"].copy()
    if expenses.empty:
        return {"items": [], "monthly_total": 0.0, "annual_total": 0.0}

    expenses["amount"] = pd.to_numeric(expenses["amount"], errors="coerce").fillna(0.0)
    expenses["date_dt"] = pd.to_datetime(expenses["date"], errors="coerce")
    expenses = expenses.dropna(subset=["date_dt"])

    # Normalize merchant descriptions (strip trailing numbers/punctuation)
    expenses["norm_desc"] = expenses["description"].astype(str).apply(
        lambda s: re.sub(r"[^a-zA-Z0-9\s]", "", s).strip().lower()
    )

    known_sub_keywords = [
        "netflix", "spotify", "prime", "hotstar", "youtube", "apple", "airtel",
        "jio", "broadband", "wifi", "rent", "electricity", "lic", "insurance",
        "gym", "fitness", "milk", "newspaper", "maid", "maintenance", "sip", "emi"
    ]

    recurring_items = []
    grouped = expenses.groupby("norm_desc")
    for norm_name, grp in grouped:
        if not norm_name:
            continue
        cnt = len(grp)
        distinct_days = grp["date_dt"].dt.strftime("%Y-%m-%d").nunique()
        avg_amt = float(grp["amount"].mean())
        std_amt = float(grp["amount"].std()) if cnt > 1 else 0.0
        cv = (std_amt / avg_amt) if avg_amt > 0 else 1.0

        is_known_sub = any(kw in norm_name for kw in known_sub_keywords)
        is_consistent_repeat = distinct_days >= 2 and (cv <= 0.35 or cnt >= 3)

        if (is_known_sub and cnt >= 1) or is_consistent_repeat:
            sample_desc = str(grp.iloc[0]["description"])
            cat = str(grp.iloc[0]["category"])
            months_spanned = max(1, grp["date_dt"].dt.strftime("%Y-%m").nunique())
            est_monthly = float(grp["amount"].sum()) / months_spanned
            # For fixed monthly subs appearing once, monthly = avg_amt
            if is_known_sub and cnt == 1:
                est_monthly = avg_amt
            cadence = "Fixed Subscription / Bill" if cv <= 0.10 else "Habitual Recurring Payee"
            recurring_items.append({
                "merchant": sample_desc,
                "category": cat,
                "occurrences": int(cnt),
                "avg_amount": round(avg_amt, 2),
                "monthly_estimate": round(est_monthly, 2),
                "annual_estimate": round(est_monthly * 12.0, 2),
                "cadence": cadence,
                "last_date": grp["date_dt"].max().strftime("%Y-%m-%d")
            })

    recurring_items.sort(key=lambda x: x["annual_estimate"], reverse=True)
    monthly_total = sum(x["monthly_estimate"] for x in recurring_items)
    annual_total = sum(x["annual_estimate"] for x in recurring_items)

    return {
        "items": recurring_items[:15],
        "monthly_total": round(monthly_total, 2),
        "annual_total": round(annual_total, 2)
    }

def suggest_smart_budgets(transactions_df):
    """
    Recommends calibrated category-level monthly budget caps based on historical
    spending patterns and 50/30/20 guidelines.
    """
    import database
    default_caps = {
        "Food & Dining": 5000.0,
        "Shopping & Retail": 4000.0,
        "Travel & Transport": 3000.0,
        "Personal & P2P Transfers": 2500.0,
        "Bills & Utilities": 6000.0,
        "Healthcare & Medical": 2000.0,
        "Education & Learning": 2000.0,
        "Entertainment & Recreation": 2000.0,
        "General Expenses": 2000.0
    }

    if transactions_df.empty:
        return default_caps

    expenses = transactions_df[transactions_df["type"] == "expense"].copy()
    if expenses.empty:
        return default_caps

    expenses["date_dt"] = pd.to_datetime(expenses["date"], errors="coerce")
    expenses["amount"] = pd.to_numeric(expenses["amount"], errors="coerce").fillna(0.0)
    expenses = expenses.dropna(subset=["date_dt"])

    num_months = max(1, expenses["date_dt"].dt.strftime("%Y-%m").nunique())
    wants_cats = {"Food & Dining", "Shopping & Retail", "Entertainment & Recreation", "Personal & P2P Transfers"}

    suggested = {}
    for cat in database.DEFAULT_BUDGET_CATEGORIES:
        cat_sum = float(expenses[expenses["category"] == cat]["amount"].sum())
        monthly_avg = cat_sum / num_months
        if monthly_avg <= 0:
            suggested[cat] = default_caps.get(cat, 2000.0)
        else:
            # Trim discretionary categories by 10% to foster savings, give 5% buffer to needs
            factor = 0.90 if cat in wants_cats else 1.05
            raw_cap = monthly_avg * factor
            # Round nicely to nearest 500
            nice_cap = max(500.0, round(raw_cap / 500.0) * 500.0)
            suggested[cat] = float(nice_cap)

    return suggested

def compute_day_of_week_profile(transactions_df):
    """
    Aggregates expense spend across days of week (Mon-Sun) for behavioral analysis charts.
    """
    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    if transactions_df.empty:
        return [{"day": d, "total": 0.0, "count": 0} for d in day_order]

    expenses = transactions_df[transactions_df["type"] == "expense"].copy()
    if expenses.empty:
        return [{"day": d, "total": 0.0, "count": 0} for d in day_order]

    expenses["date_dt"] = pd.to_datetime(expenses["date"], errors="coerce")
    expenses["amount"] = pd.to_numeric(expenses["amount"], errors="coerce").fillna(0.0)
    expenses = expenses.dropna(subset=["date_dt"])
    expenses["day_name"] = expenses["date_dt"].dt.day_name()

    grp = expenses.groupby("day_name")["amount"].agg(["sum", "count"]).to_dict(orient="index")
    result = []
    for d in day_order:
        row = grp.get(d, {"sum": 0.0, "count": 0})
        result.append({
            "day": d,
            "total": round(float(row["sum"]), 2),
            "count": int(row["count"])
        })
    return result

def answer_financial_query(query, transactions_df, budget_utilization=None, savings_goals=None):
    """
    On-device AI Wealth Copilot that answers natural-language questions over
    a user's actual SQLite transactions, budgets, recurring bills, and goals.
    """
    q = (query or "").strip().lower()
    if not q:
        return "Please enter a question about your expenses, budgets, affordability, or savings goals."

    if transactions_df.empty:
        return "Your ledger currently has no recorded transactions. Import a bank statement PDF or CSV first so I can analyze your finances!"

    df = transactions_df.copy()
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)
    expenses = df[df["type"] == "expense"].copy()
    income = df[df["type"] == "income"].copy()

    total_income = float(income["amount"].sum()) if not income.empty else 0.0
    total_expense = float(expenses["amount"].sum()) if not expenses.empty else 0.0
    balance = total_income - total_expense

    # 1. Affordability Check: "can i afford 5000" / "buy 15000"
    if any(w in q for w in ["afford", "buy", "purchase", "spend ₹", "cost"]):
        nums = re.findall(r"[\d,]+(?:\.\d+)?", q.replace(",", ""))
        if nums:
            target_amt = float(nums[0])
            forecast = forecast_month_end(df, budget_utilization=budget_utilization)
            rem_budget = float(budget_utilization.get("remaining_budget", 0.0)) if budget_utilization else balance
            if total_income > 0 and balance < target_amt:
                return (
                    f"⚠️ **Caution Advised for ₹{target_amt:,.2f} Purchase:** Your current net retained capital is **₹{balance:,.2f}**. "
                    f"Making this purchase now would push your ledger into a deficit of **₹{abs(balance - target_amt):,.2f}**. "
                    f"Consider saving ₹{target_amt / 3:,.2f}/month over the next 3 months instead."
                )
            elif budget_utilization and budget_utilization.get("total_budget", 0) > 0 and rem_budget < target_amt:
                return (
                    f"🔔 **Budget Guardrail Alert:** While your overall balance (₹{balance:,.2f}) covers ₹{target_amt:,.2f}, "
                    f"you only have **₹{rem_budget:,.2f}** left in this month's total allocated budget. Purchasing now will cause a budget overrun."
                )
            else:
                return (
                    f"✅ **Financially Feasible:** At your current net balance of **₹{balance:,.2f}** (daily burn rate ₹{forecast.get('daily_burn_rate', 0):,.2f}/day), "
                    f"a purchase of **₹{target_amt:,.2f}** fits cleanly without breaking liquidity."
                )

    # 2. Specific Category Inquiry
    if not expenses.empty:
        for cat in expenses["category"].unique():
            cat_words = [w for w in re.split(r"[\s&]+", cat.lower()) if len(w) > 2]
            if any(w in q for w in cat_words):
                cat_df = expenses[expenses["category"] == cat]
                cat_sum = float(cat_df["amount"].sum())
                cat_cnt = len(cat_df)
                pct_share = (cat_sum / total_expense * 100.0) if total_expense > 0 else 0.0
                top_m = cat_df.groupby("description")["amount"].sum().idxmax()
                return (
                    f"📊 **{cat} Breakdown:** You have spent **₹{cat_sum:,.2f}** across **{cat_cnt} transactions** "
                    f"(**{pct_share:.1f}%** of total outflow). Top payee in this category: **{top_m}**."
                )

    # 3. Recurring Subscriptions / Bills
    if any(w in q for w in ["recurring", "subscription", "bill", "emi", "monthly commitment"]):
        rec = detect_recurring_commitments(df)
        items = rec.get("items", [])
        if not items:
            return "No fixed recurring subscriptions or multi-period habitual bills were detected yet."
        top_names = ", ".join([f"{x['merchant']} (~₹{x['monthly_estimate']:,.0f}/mo)" for x in items[:4]])
        return (
            f"🔄 **Recurring Commitments Detected:** Identified **{len(items)} recurring payees** averaging "
            f"**₹{rec['monthly_total']:,.2f}/month** (**₹{rec['annual_total']:,.2f}/year**). Top items: {top_names}."
        )

    # 4. Micro-expenses / Leakages
    if any(w in q for w in ["leak", "micro", "small", "coffee", "tea", "snack", "drain", "save"]):
        audit = compute_financial_health_audit(df, budget_utilization)
        m = audit.get("micro_leakage", {})
        sols = audit.get("solutions", [])
        sol_str = f" Top action: **{sols[0]['title']}** ({sols[0]['impact']})." if sols else ""
        return (
            f"💧 **Leakage & Savings Audit:** You made **{m.get('count', 0)} micro-payments (≤ ₹50)** totaling "
            f"**₹{m.get('total_amount', 0):,.2f}** (projected ₹{m.get('annualized_projection', 0):,.2f}/year).{sol_str}"
        )

    # 5. Top Merchant / Biggest Expense
    if any(w in q for w in ["top", "biggest", "largest", "highest", "merchant", "payee", "where"]):
        if expenses.empty:
            return "No expense records found yet."
        max_row = expenses.loc[expenses["amount"].idxmax()]
        top_merchant = expenses.groupby("description")["amount"].sum().sort_values(ascending=False)
        m_name = top_merchant.index[0]
        m_val = float(top_merchant.iloc[0])
        return (
            f"🏆 **Top Outflow Drivers:**\n"
            f"- **Highest-Volume Merchant:** {m_name} (**₹{m_val:,.2f}** total)\n"
            f"- **Largest Single Expense:** {max_row['description']} — **₹{float(max_row['amount']):,.2f}** on {max_row['date']} ({max_row['category']})"
        )

    # 6. Forecast / Projection / Month-End
    if any(w in q for w in ["forecast", "project", "end of month", "month end", "burn", "pace"]):
        fc = forecast_month_end(df, budget_utilization=budget_utilization)
        if not fc.get("has_forecast"):
            return "Not enough dated expenses yet to project month-end burn."
        warn_str = f" Warning: {len(fc['breach_warnings'])} categories are trending over budget." if fc["breach_warnings"] else " All budgeted categories are pacing safely."
        return (
            f"🔮 **Month-End Forecast ({fc['target_month']}):** At your daily burn rate of **₹{fc['daily_burn_rate']:,.2f}/day**, "
            f"total spending is projected to hit **₹{fc['projected_spend']:,.2f}** by day {fc['total_days']}.{warn_str}"
        )

    # 7. Anomalies / Unusual
    if any(w in q for w in ["anomal", "unusual", "weird", "suspicious", "outlier"]):
        anom = detect_unusual_transactions(df)
        if not anom:
            return "✓ No statistical anomalies were flagged by Isolation Forest in your expense history."
        top_a = anom[0]
        return (
            f"🔍 **Isolation Forest Outliers:** Found **{len(anom)} statistical outliers**. "
            f"Most notable: **{top_a['description']}** for **₹{top_a['amount']:,.2f}** on {top_a['date']} ({top_a['reason']})."
        )

    # 8. Goals
    if any(w in q for w in ["goal", "target", "fund", "plan"]):
        if not savings_goals:
            return "You haven't created any savings goals yet. Open **🎯 Budgets & Savings Goals** to set your first target!"
        g = savings_goals[0]
        return (
            f"🎯 **Savings Goals Overview:** Tracking **{len(savings_goals)} active goals**. "
            f"Latest goal '{g['name']}' is **{g['progress_pct']}% complete** (₹{g['current_amount']:,.2f} / ₹{g['target_amount']:,.2f})."
        )

    # Default Executive Summary Response
    audit = compute_financial_health_audit(df, budget_utilization)
    return (
        f"📋 **Financial Snapshot:** Income **+₹{total_income:,.2f}**, Expenses **-₹{total_expense:,.2f}**, "
        f"Net Balance **₹{balance:,.2f}** ({audit['health_grade']}). Ask me about a category (e.g. *'Food spend'*), "
        f"affordability (e.g. *'Can I afford ₹5000?'*), *'recurring bills'*, *'month-end forecast'*, or *'leaks'*!"
    )
