import asyncio
import os
from dotenv import load_dotenv
load_dotenv(".env.local")

from app.agents.document_agent import (
    run_document_agent,
    generate_settlement_agreement,
    _generate_demand_letter,
    _generate_court_file,
    _generate_mediation_certificate,
)


async def test():
    print("Testing Document Agent...\n")

    case = {
        "id":                    "test-doc-001",
        "track":                 "monetary_civil",
        "dispute_text": (
            "My landlord Rajesh Kumar refused to return security deposit "
            "of Rs. 45000. I vacated on 1st Feb 2025 and have all documents."
        ),
        "claimant_name":         "Priya Sharma",
        "claimant_email":        "priya@test.com",
        "claimant_city":         "New Delhi",
        "claimant_state":        "Delhi",
        "respondent_name":       "Rajesh Kumar",
        "respondent_email":      "rajesh@test.com",
        "respondent_type":       "individual",
        "respondent_company_name": None,
        "claim_amount":          45000,
        "currency":              "INR",
        "incident_date":         "2025-02-01",
        "intake_data": {
            "dispute_category":       "rental_deposit",
            "severity":               "MEDIUM",
            "evidence_strength_score": 72,
            "key_facts": [
                "Deposit of Rs. 45000 paid",
                "Vacated on schedule",
                "Landlord claiming false damages",
            ],
            "claimant_strengths":  ["Rental agreement", "Bank transfer proof"],
            "claimant_weaknesses": ["No move-out inspection report"],
        },
        "legal_data": {
            "legal_standing":   "STRONG",
            "forum_name":       "Rent Controller Delhi",
            "applicable_laws": [
                {"act": "Delhi Rent Control Act 1958", "section": "54",
                 "relevance": "Governs deposit refunds", "strength": "PRIMARY"},
                {"act": "Transfer of Property Act 1882", "section": "108",
                 "relevance": "Landlord obligations", "strength": "PRIMARY"},
            ],
            "claimant_rights": [
                "Right to full refund of deposit",
                "Right to interest at 18% per annum",
            ],
            "respondent_defenses": ["Property damage claims"],
            "relief_available": ["Deposit refund", "Interest", "Litigation costs"],
            "key_legal_issues": ["Validity of deductions"],
            "is_within_limitation": True,
        },
        "analytics_data": {
            "win_probability":      68,
            "zopa_optimal":         33750,
            "court_cost_estimate":  75000,
            "time_to_resolution_months": 30,
        },
    }

    # Test 1 — Demand Letter
    print("Generating demand letter...")
    dl_bytes = await _generate_demand_letter(
        case,
        case["intake_data"],
        case["legal_data"],
        case["analytics_data"],
    )
    assert len(dl_bytes) > 5000, "Demand letter PDF too small"
    with open("/tmp/test_demand_letter.pdf", "wb") as f:
        f.write(dl_bytes)
    print(f"✅ Demand letter: {len(dl_bytes):,} bytes -> /tmp/test_demand_letter.pdf")

    # Test 2 — Court File
    print("Generating court file...")
    cf_bytes = await _generate_court_file(
        case,
        case["intake_data"],
        case["legal_data"],
        case["analytics_data"],
    )
    assert len(cf_bytes) > 5000, "Court file PDF too small"
    with open("/tmp/test_court_file.pdf", "wb") as f:
        f.write(cf_bytes)
    print(f"✅ Court file: {len(cf_bytes):,} bytes -> /tmp/test_court_file.pdf")

    # Test 3 — Mediation Certificate
    print("Generating mediation certificate...")
    mc_bytes = _generate_mediation_certificate(case)
    assert len(mc_bytes) > 2000
    with open("/tmp/test_mediation_cert.pdf", "wb") as f:
        f.write(mc_bytes)
    print(f"✅ Mediation certificate: {len(mc_bytes):,} bytes -> /tmp/test_mediation_cert.pdf")

    print("\n✅ All document tests passed.")
    print("Open the PDFs at /tmp/ to visually inspect them.")


asyncio.run(test())