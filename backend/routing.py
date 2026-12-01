TEAMS = {
    "Payment": "Payment Support", "Delivery": "Delivery Support",
    "Refund": "Refund Support", "Account": "Account Support",
    "Product": "Product Support", "Return": "Return Support",
    "General": "General Support",
}


def assign_team(category):
    """Route the predicted category to a department."""
    return TEAMS[category]


def suggest_priority(text, category, amount=None):
    """Transparent rules suggest priority; staff will review in Phase 2."""
    text = text.lower()
    if any(word in text for word in ("fraud", "unauthorized", "hacked", "stolen")):
        return "Critical"
    if any(word in text for word in ("urgent", "twice", "double", "deducted", "missing")):
        return "High"
    if amount is not None and amount >= 10000:
        return "High"
    return "Low" if category == "General" else "Medium"
