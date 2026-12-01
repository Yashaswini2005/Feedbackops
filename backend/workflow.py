"""Simple issue-specific checklists and allowed status transitions."""
STATUSES = ("Open", "Assigned", "Under Review", "Awaiting Customer", "Escalated", "Resolved", "Closed")
PRIORITIES = ("Low", "Medium", "High", "Critical")
TRANSITIONS = {
    "Open": ("Assigned", "Under Review", "Escalated"),
    "Assigned": ("Under Review", "Awaiting Customer", "Escalated"),
    "Under Review": ("Assigned", "Awaiting Customer", "Escalated", "Resolved"),
    "Awaiting Customer": ("Under Review", "Escalated", "Resolved"),
    "Escalated": ("Assigned", "Under Review", "Awaiting Customer", "Resolved"),
    "Resolved": ("Closed", "Under Review"),
    "Closed": ("Under Review",),
}
WORKFLOWS = {
    "Payment": {"steps": "Verify the transaction reference, investigate deductions, and record the checked outcome.",
                "actions": ("Transaction investigation", "Payment outcome confirmation")},
    "Delivery": {"steps": "Review shipment information, investigate delay or missing parcels, and record the customer update.",
                 "actions": ("Shipment investigation", "Delivery outcome confirmation")},
    "Refund": {"steps": "Verify the request and refund reference, record its status, and confirm the checked outcome.",
               "actions": ("Refund investigation", "Refund outcome confirmation")},
    "Account": {"steps": "Verify identity using the demonstration scenario and record the account recovery outcome. Do not record passwords or OTPs.",
                "actions": ("Identity verification", "Account recovery outcome")},
    "Product": {"steps": "Review the damaged, missing or incorrect item and record a replacement or support decision.",
                "actions": ("Product investigation", "Replacement or support decision")},
    "Return": {"steps": "Review eligibility and record pickup, exchange or rejection details.",
               "actions": ("Return eligibility review", "Pickup, exchange or rejection decision")},
    "General": {"steps": "Provide the requested information and record what was explained to the customer.",
                "actions": ("Information provided",)},
}
