# rule_engine.py

def apply_rules(text: str):
    """
    Simple rule engine for Indian contract law
    """

    findings = []

    lower_text = text.lower()

    # Section 27 – Restraint of Trade
    if "non-compete" in lower_text or "not engage in similar business" in lower_text:
        findings.append({
            "law": "Indian Contract Act, 1872 – Section 27",
            "issue": "Possible restraint of trade",
            "risk": "Non-compete clauses are generally void in India",
            "severity": "High"
        })

    # IP Assignment (very broad)
    if "all intellectual property" in lower_text or "entire ip" in lower_text:
        findings.append({
            "law": "Indian Contract Act, 1872",
            "issue": "Overly broad IP assignment",
            "risk": "You may lose ownership of all your work",
            "severity": "Medium"
        })

    # Unilateral termination
    if "terminate at any time without notice" in lower_text:
        findings.append({
            "law": "Indian Contract Act, 1872 – Section 23",
            "issue": "Unfair termination clause",
            "risk": "Clause may be unconscionable",
            "severity": "Medium"
        })

    return findings
