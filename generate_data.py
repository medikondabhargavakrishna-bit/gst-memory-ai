"""Synthetic Indian SME GST compliance dataset generator for GST-Memory AI.

Generates 12 fictional SME clients with synthetic 15-character GSTINs,
4-6 historical filing records each over the last 12 months, and a markdown
summary of repeating compliance patterns vs. clean client histories.

DISCLAIMER: All business names, supplier names, GSTINs, notices, and filing
records produced by this script are 100% synthetic and created solely for
demonstration and testing of GST-Memory AI.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

GSTIN_PATTERN = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")

VALID_ISSUE_TYPES = (
    "ITC mismatch",
    "GSTIN mismatch on vendor invoice",
    "HSN code error",
    "E-way bill discrepancy",
    "Reverse charge mechanism error",
    "Late filing penalty",
    "Non-filing by vendor blocking buyer's ITC",
)


@dataclass(frozen=True)
class FilingRecord:
    """Single historical GST filing record for a fictional SME client."""

    filing_period: str
    filing_type: str
    status: str
    issue_type: str | None
    notice_type: str | None
    root_cause: str
    resolution: str
    date: str


@dataclass(frozen=True)
class SyntheticClient:
    """Fictional Indian SME client profile and GST filing history."""

    client_id: str
    business_name: str
    gstin: str
    state: str
    business_type: str
    annual_turnover_bracket: str
    is_synthetic: bool
    filing_history: list[FilingRecord]


def build_synthetic_gstin(state_code: str, pan_prefix: str, digits: str, last_alpha: str, checksum: str) -> str:
    """Construct and validate a synthetic 15-character GSTIN-like identifier."""
    gstin = f"{state_code}{pan_prefix}{digits}{last_alpha}1Z{checksum}"
    if len(gstin) != 15 or not GSTIN_PATTERN.match(gstin):
        raise ValueError(f"Invalid synthetic GSTIN format: {gstin}")
    return gstin


def _build_clients() -> list[SyntheticClient]:
    """Create the 12 fictional SME clients (5 with repeating patterns, 7 clean/isolated)."""
    clients: list[SyntheticClient] = [
        # ------------------------------------------------------------------
        # 5 CLIENTS WITH REPEATING ISSUE PATTERNS
        # ------------------------------------------------------------------
        SyntheticClient(
            client_id="CLT-001",
            business_name="Sri Lakshmi Electrical Traders",
            gstin=build_synthetic_gstin("36", "AABCS", "1041", "K", "5"),
            state="Telangana",
            business_type="Wholesale Electrical Goods & Switchgear",
            annual_turnover_bracket="Rs. 5 Cr - Rs. 20 Cr",
            is_synthetic=True,
            filing_history=[
                FilingRecord(
                    filing_period="2026-01",
                    filing_type="GSTR-3B",
                    status="Filed with Variance",
                    issue_type="ITC mismatch",
                    notice_type="Synthetic Mock Alert - GSTR-2B Reconciliation Gap",
                    root_cause=(
                        "Supplier Deccan Copper & Switchgear Pvt Ltd filed GSTR-1 after the due date, "
                        "causing Rs. 1,42,000 of inward ITC to be missing in GSTR-2B."
                    ),
                    resolution=(
                        "CA followed up with supplier accounts team by email and reconciled GSTR-2B "
                        "against purchase register; ITC deferred to next period."
                    ),
                    date="2026-02-20",
                ),
                FilingRecord(
                    filing_period="2026-03",
                    filing_type="GSTR-1",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Outward B2B supplies matched e-invoice portal records without discrepancy.",
                    resolution="No corrective action required; filed on schedule.",
                    date="2026-04-10",
                ),
                FilingRecord(
                    filing_period="2026-05",
                    filing_type="GSTR-3B",
                    status="Notice Received",
                    issue_type="Non-filing by vendor blocking buyer's ITC",
                    notice_type="Synthetic Mock Notice - ASMT-10 (Scrutiny of Returns)",
                    root_cause=(
                        "Recurring delay by supplier Deccan Copper & Switchgear Pvt Ltd in filing GSTR-1 "
                        "for May invoices caused Rs. 1,88,500 ITC mismatch in GSTR-2B."
                    ),
                    resolution=(
                        "Previous email follow-up proved insufficient; CA escalated to vendor management "
                        "and recommended holding 18% GST portion on vendor payouts until GSTR-1 reflection."
                    ),
                    date="2026-06-22",
                ),
                FilingRecord(
                    filing_period="2026-07",
                    filing_type="GSTR-3B",
                    status="Filed with Variance",
                    issue_type="ITC mismatch",
                    notice_type="Synthetic Mock Alert - GSTR-2B Reconciliation Gap",
                    root_cause=(
                        "Supplier Deccan Copper & Switchgear Pvt Ltd again delayed GSTR-1 submission "
                        "for two high-value cable invoices, leaving Rs. 96,400 unreflected in GSTR-2B."
                    ),
                    resolution=(
                        "Held GST payment tranche per escalation policy and reconciled GSTR-2B before "
                        "claiming eligible ITC in subsequent month."
                    ),
                    date="2026-08-20",
                ),
                FilingRecord(
                    filing_period="2026-09",
                    filing_type="GSTR-9",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Annual FY 2025-26 reconciliation completed with vendor delay notes documented.",
                    resolution="Annual summary verified by CA and archived.",
                    date="2026-10-28",
                ),
                FilingRecord(
                    filing_period="2026-10",
                    filing_type="GSTR-1",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Outward B2B and B2C supplies reconciled cleanly against sales ledger.",
                    resolution="No corrective action required.",
                    date="2026-11-11",
                ),
            ],
        ),
        SyntheticClient(
            client_id="CLT-002",
            business_name="Deccan Precision Components Pvt Ltd",
            gstin=build_synthetic_gstin("29", "AAECD", "2082", "M", "2"),
            state="Karnataka",
            business_type="CNC Machined Auto Components Manufacturing",
            annual_turnover_bracket="Rs. 20 Cr - Rs. 50 Cr",
            is_synthetic=True,
            filing_history=[
                FilingRecord(
                    filing_period="2026-02",
                    filing_type="GSTR-1",
                    status="Action Required",
                    issue_type="E-way bill discrepancy",
                    notice_type="Synthetic Mock Alert - E-Way Bill vs GSTR-1 Variance",
                    root_cause=(
                        "Warehouse dispatch team generated e-way bills using provisional crate weights "
                        "and vehicle numbers prior to final weighbridge confirmation."
                    ),
                    resolution=(
                        "CA reconciled cancelled vs active e-way bills and updated GSTR-1 invoice values "
                        "before filing."
                    ),
                    date="2026-03-11",
                ),
                FilingRecord(
                    filing_period="2026-04",
                    filing_type="GSTR-3B",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Inward ITC and outward tax liability matched monthly trial balance.",
                    resolution="No corrective action required.",
                    date="2026-05-19",
                ),
                FilingRecord(
                    filing_period="2026-06",
                    filing_type="GSTR-1",
                    status="Action Required",
                    issue_type="E-way bill discrepancy",
                    notice_type="Synthetic Mock Notice - DRC-01A (Pre-show-cause Intimation)",
                    root_cause=(
                        "Dispatch team repeated provisional e-way bill generation without cancelling "
                        "superseded transit slips when transporter changed vehicles at Peenya hub."
                    ),
                    resolution=(
                        "Submitted reconciliation sheet with transporter LR copies; previous verbal "
                        "reminder to warehouse staff did not stop recurrence."
                    ),
                    date="2026-07-14",
                ),
                FilingRecord(
                    filing_period="2026-08",
                    filing_type="GSTR-1",
                    status="Filed with Variance",
                    issue_type="E-way bill discrepancy",
                    notice_type="Synthetic Mock Alert - E-Way Bill vs GSTR-1 Variance",
                    root_cause=(
                        "Provisional dispatch weights entered in e-way bill portal differed by 14% from "
                        "final tax invoice billed to OEM buyer."
                    ),
                    resolution=(
                        "Recommended ERP lock requiring weighbridge slip attachment before e-way bill "
                        "generation; awaiting client IT sign-off."
                    ),
                    date="2026-09-11",
                ),
                FilingRecord(
                    filing_period="2026-10",
                    filing_type="GSTR-3B",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Monthly tax payout reconciled cleanly with e-invoice summary.",
                    resolution="No corrective action required.",
                    date="2026-11-18",
                ),
            ],
        ),
        SyntheticClient(
            client_id="CLT-003",
            business_name="Sahyadri Agro & Cold Chain LLP",
            gstin=build_synthetic_gstin("27", "AAFFS", "3194", "P", "7"),
            state="Maharashtra",
            business_type="Cold Storage & Agricultural Logistics",
            annual_turnover_bracket="Rs. 5 Cr - Rs. 20 Cr",
            is_synthetic=True,
            filing_history=[
                FilingRecord(
                    filing_period="2026-01",
                    filing_type="GSTR-3B",
                    status="Filed with Variance",
                    issue_type="Reverse charge mechanism error",
                    notice_type="Synthetic Mock Alert - RCM Ledger Mismatch",
                    root_cause=(
                        "Unregistered Goods Transport Agency (GTA) freight bills booked under general "
                        "expenses without computing 5% RCM liability in Table 3.1(d) of GSTR-3B."
                    ),
                    resolution=(
                        "CA identified missed GTA vouchers during post-filing review and paid differential "
                        "RCM tax in next month's GSTR-3B."
                    ),
                    date="2026-02-20",
                ),
                FilingRecord(
                    filing_period="2026-03",
                    filing_type="GSTR-1",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Exempt and taxable cold-storage billing correctly segregated.",
                    resolution="No corrective action required.",
                    date="2026-04-10",
                ),
                FilingRecord(
                    filing_period="2026-05",
                    filing_type="GSTR-3B",
                    status="Notice Received",
                    issue_type="Reverse charge mechanism error",
                    notice_type="Synthetic Mock Notice - ASMT-10 (Scrutiny of Returns)",
                    root_cause=(
                        "Branch bookkeeper again booked GTA freight bills and security agency invoices "
                        "without flagging RCM applicability prior to GSTR-3B preparation."
                    ),
                    resolution=(
                        "Paid RCM liability with applicable reconciliation schedule; manual spreadsheet "
                        "checklist shared earlier failed due to branch staff turnover."
                    ),
                    date="2026-06-21",
                ),
                FilingRecord(
                    filing_period="2026-08",
                    filing_type="GSTR-3B",
                    status="Filed with Variance",
                    issue_type="Reverse charge mechanism error",
                    notice_type="Synthetic Mock Alert - RCM Ledger Mismatch",
                    root_cause=(
                        "Peak harvest logistics surge led to 19 GTA consignment notes omitted from RCM "
                        "computation in GSTR-3B."
                    ),
                    resolution=(
                        "CA instituted mandatory pre-filing freight ledger filter in accounting software "
                        "for all transporter GL codes."
                    ),
                    date="2026-09-20",
                ),
                FilingRecord(
                    filing_period="2026-10",
                    filing_type="GSTR-3B",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Pre-filing GTA ledger filter captured all RCM entries accurately.",
                    resolution="No corrective action required.",
                    date="2026-11-19",
                ),
            ],
        ),
        SyntheticClient(
            client_id="CLT-004",
            business_name="Kaveri Textile Mills Pvt Ltd",
            gstin=build_synthetic_gstin("33", "AAACK", "4275", "R", "9"),
            state="Tamil Nadu",
            business_type="Cotton Yarn Spinning & Grey Fabric Weaving",
            annual_turnover_bracket="Rs. 20 Cr - Rs. 50 Cr",
            is_synthetic=True,
            filing_history=[
                FilingRecord(
                    filing_period="2026-01",
                    filing_type="GSTR-1",
                    status="Filed with Variance",
                    issue_type="HSN code error",
                    notice_type="Synthetic Mock Alert - HSN Summary Validation Warning",
                    root_cause=(
                        "Legacy ERP item master still used outdated 4-digit HSN codes for blended yarn "
                        "SKUs instead of required 6-digit HSN classification."
                    ),
                    resolution=(
                        "CA manually corrected HSN summary table in GSTR-1 JSON before upload and "
                        "requested ERP master update."
                    ),
                    date="2026-02-11",
                ),
                FilingRecord(
                    filing_period="2026-03",
                    filing_type="GSTR-3B",
                    status="Filed with Variance",
                    issue_type="GSTIN mismatch on vendor invoice",
                    notice_type="Synthetic Mock Alert - Inward Invoice GSTIN Discrepancy",
                    root_cause=(
                        "Raw cotton supplier billed Erode spinning unit using Tiruppur depot GSTIN, "
                        "causing inward credit to appear under the wrong state registration."
                    ),
                    resolution=(
                        "Requested supplier credit note and fresh invoice with Tamil Nadu Erode GSTIN "
                        "via GSTR-1 amendment."
                    ),
                    date="2026-04-20",
                ),
                FilingRecord(
                    filing_period="2026-05",
                    filing_type="GSTR-1",
                    status="Action Required",
                    issue_type="HSN code error",
                    notice_type="Synthetic Mock Notice - Portal HSN Consistency Query",
                    root_cause=(
                        "Legacy ERP item master was only partially updated; 18 newly added yarn counts "
                        "defaulted to deprecated 4-digit HSN code."
                    ),
                    resolution=(
                        "Manually patched GSTR-1 HSN summary again; partial ERP update did not fix "
                        "root master template."
                    ),
                    date="2026-06-11",
                ),
                FilingRecord(
                    filing_period="2026-07",
                    filing_type="GSTR-3B",
                    status="Filed with Variance",
                    issue_type="GSTIN mismatch on vendor invoice",
                    notice_type="Synthetic Mock Alert - Inward Invoice GSTIN Discrepancy",
                    root_cause=(
                        "Same cotton supplier repeated Tiruppur depot GSTIN on inward e-invoices due to "
                        "unupdated customer master in vendor billing system."
                    ),
                    resolution=(
                        "Issued formal vendor master verification form and blocked PO approval until "
                        "vendor updated GSTIN mapping."
                    ),
                    date="2026-08-20",
                ),
                FilingRecord(
                    filing_period="2026-09",
                    filing_type="GSTR-9",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Annual HSN summary reconciled across all yarn and fabric categories.",
                    resolution="Annual return filed after full SKU-to-HSN audit.",
                    date="2026-10-30",
                ),
                FilingRecord(
                    filing_period="2026-11",
                    filing_type="GSTR-1",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="All outward invoices generated with validated 6-digit HSN codes.",
                    resolution="No corrective action required.",
                    date="2026-12-10",
                ),
            ],
        ),
        SyntheticClient(
            client_id="CLT-005",
            business_name="Vindhya Pharma Distributors",
            gstin=build_synthetic_gstin("24", "AABCV", "5366", "L", "4"),
            state="Gujarat",
            business_type="Pharmaceutical Wholesale & Stockist",
            annual_turnover_bracket="Rs. 5 Cr - Rs. 20 Cr",
            is_synthetic=True,
            filing_history=[
                FilingRecord(
                    filing_period="2026-02",
                    filing_type="GSTR-3B",
                    status="Late Filed",
                    issue_type="Late filing penalty",
                    notice_type="Synthetic Mock Alert - Late Fee Auto-Computation",
                    root_cause=(
                        "Delayed branch stockist sales consolidation from Vadodara and Surat depots "
                        "delayed final tax computation past the 20th."
                    ),
                    resolution=(
                        "Filed GSTR-3B with late fee discharged via electronic cash ledger; advised "
                        "earlier cutoff on the 15th."
                    ),
                    date="2026-03-24",
                ),
                FilingRecord(
                    filing_period="2026-04",
                    filing_type="GSTR-1",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Batch-wise pharma credit notes and B2B invoices uploaded on time.",
                    resolution="No corrective action required.",
                    date="2026-05-10",
                ),
                FilingRecord(
                    filing_period="2026-06",
                    filing_type="GSTR-3B",
                    status="Late Filed",
                    issue_type="Late filing penalty",
                    notice_type="Synthetic Mock Alert - Late Fee Auto-Computation",
                    root_cause=(
                        "Depot sales returns and expiry credit-note approvals again missed the 15th "
                        "cutoff, delaying director challan sign-off until the 23rd."
                    ),
                    resolution=(
                        "Advisory email alone failed to enforce cutoff; CA set up T-5 day automated "
                        "cutoff reminder and provisional tax challan workflow."
                    ),
                    date="2026-07-23",
                ),
                FilingRecord(
                    filing_period="2026-08",
                    filing_type="GSTR-3B",
                    status="Late Filed",
                    issue_type="Late filing penalty",
                    notice_type="Synthetic Mock Notice - Recurring Delay Warning",
                    root_cause=(
                        "Treasury approval for GST cash challan delayed due to single-signatory banking "
                        "token unavailability on filing deadline."
                    ),
                    resolution=(
                        "Recommended adding secondary authorized signatory for GST challan payments "
                        "and pre-funding electronic cash ledger by the 18th."
                    ),
                    date="2026-09-22",
                ),
                FilingRecord(
                    filing_period="2026-10",
                    filing_type="GSTR-3B",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Pre-funded electronic cash ledger enabled on-time GSTR-3B submission.",
                    resolution="No corrective action required.",
                    date="2026-11-19",
                ),
            ],
        ),
        # ------------------------------------------------------------------
        # 7 CLEAN / AT-MOST-ONE-ISOLATED-ISSUE CLIENTS
        # ------------------------------------------------------------------
        SyntheticClient(
            client_id="CLT-006",
            business_name="Narmada Food Processing Co.",
            gstin=build_synthetic_gstin("23", "AAACN", "6101", "D", "8"),
            state="Madhya Pradesh",
            business_type="Spices & Packaged Grains Processing",
            annual_turnover_bracket="Rs. 1.5 Cr - Rs. 5 Cr",
            is_synthetic=True,
            filing_history=[
                FilingRecord(
                    filing_period="2026-01",
                    filing_type="GSTR-1",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="All outward invoices reconciled with sales book.",
                    resolution="No corrective action required.",
                    date="2026-02-09",
                ),
                FilingRecord(
                    filing_period="2026-03",
                    filing_type="GSTR-3B",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="GSTR-2B matched purchase register 100%.",
                    resolution="No corrective action required.",
                    date="2026-04-18",
                ),
                FilingRecord(
                    filing_period="2026-06",
                    filing_type="GSTR-3B",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Tax liability and ITC claims fully reconciled.",
                    resolution="No corrective action required.",
                    date="2026-07-17",
                ),
                FilingRecord(
                    filing_period="2026-09",
                    filing_type="GSTR-1",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Outward supply summary verified without errors.",
                    resolution="No corrective action required.",
                    date="2026-10-10",
                ),
                FilingRecord(
                    filing_period="2026-11",
                    filing_type="GSTR-3B",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Consistent timely filing and clean vendor compliance.",
                    resolution="No corrective action required.",
                    date="2026-12-15",
                ),
            ],
        ),
        SyntheticClient(
            client_id="CLT-007",
            business_name="Coromandel Marine Engineering Works",
            gstin=build_synthetic_gstin("37", "AABCC", "7212", "F", "1"),
            state="Andhra Pradesh",
            business_type="Port Equipment Maintenance & Fabrication",
            annual_turnover_bracket="Rs. 5 Cr - Rs. 20 Cr",
            is_synthetic=True,
            filing_history=[
                FilingRecord(
                    filing_period="2026-02",
                    filing_type="GSTR-1",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Service invoices and SAC codes validated prior to upload.",
                    resolution="No corrective action required.",
                    date="2026-03-10",
                ),
                FilingRecord(
                    filing_period="2026-04",
                    filing_type="GSTR-3B",
                    status="Filed with Variance",
                    issue_type="HSN code error",
                    notice_type=None,
                    root_cause=(
                        "One-off clerical entry used goods HSN instead of repair service SAC code "
                        "for a dry-dock fabrication job."
                    ),
                    resolution=(
                        "Amended invoice classification in next GSTR-1 and updated service template; "
                        "no recurrence observed in subsequent filings."
                    ),
                    date="2026-05-19",
                ),
                FilingRecord(
                    filing_period="2026-07",
                    filing_type="GSTR-1",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="All service SAC codes verified accurately.",
                    resolution="No corrective action required.",
                    date="2026-08-10",
                ),
                FilingRecord(
                    filing_period="2026-10",
                    filing_type="GSTR-3B",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="ITC and outward liability reconciled cleanly.",
                    resolution="No corrective action required.",
                    date="2026-11-18",
                ),
            ],
        ),
        SyntheticClient(
            client_id="CLT-008",
            business_name="Aravalli Granite & Marble Exports",
            gstin=build_synthetic_gstin("08", "AADCA", "8323", "H", "3"),
            state="Rajasthan",
            business_type="Stone Processing & Export Trading",
            annual_turnover_bracket="Rs. 20 Cr - Rs. 50 Cr",
            is_synthetic=True,
            filing_history=[
                FilingRecord(
                    filing_period="2026-01",
                    filing_type="GSTR-1",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Zero-rated LUT export shipping bills matched ICEGATE data.",
                    resolution="No corrective action required.",
                    date="2026-02-10",
                ),
                FilingRecord(
                    filing_period="2026-04",
                    filing_type="GSTR-3B",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Export refund ledger and domestic ITC reconciled cleanly.",
                    resolution="No corrective action required.",
                    date="2026-05-18",
                ),
                FilingRecord(
                    filing_period="2026-07",
                    filing_type="GSTR-1",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="All shipping bill numbers matched e-invoice portal.",
                    resolution="No corrective action required.",
                    date="2026-08-11",
                ),
                FilingRecord(
                    filing_period="2026-09",
                    filing_type="GSTR-9",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Annual export turnover and LUT declarations verified.",
                    resolution="Annual return filed on time.",
                    date="2026-10-29",
                ),
                FilingRecord(
                    filing_period="2026-11",
                    filing_type="GSTR-3B",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Clean monthly compliance record.",
                    resolution="No corrective action required.",
                    date="2026-12-14",
                ),
            ],
        ),
        SyntheticClient(
            client_id="CLT-009",
            business_name="Indraprastha SaaS & Cloud Solutions Pvt Ltd",
            gstin=build_synthetic_gstin("07", "AAECI", "9434", "J", "6"),
            state="Delhi",
            business_type="B2B Software Services & IT Consulting",
            annual_turnover_bracket="Rs. 5 Cr - Rs. 20 Cr",
            is_synthetic=True,
            filing_history=[
                FilingRecord(
                    filing_period="2026-02",
                    filing_type="GSTR-1",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="SaaS subscription invoices and export of services verified.",
                    resolution="No corrective action required.",
                    date="2026-03-09",
                ),
                FilingRecord(
                    filing_period="2026-05",
                    filing_type="GSTR-3B",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Clean ITC claim on cloud hosting and office lease invoices.",
                    resolution="No corrective action required.",
                    date="2026-06-18",
                ),
                FilingRecord(
                    filing_period="2026-08",
                    filing_type="GSTR-3B",
                    status="Filed with Variance",
                    issue_type="ITC mismatch",
                    notice_type=None,
                    root_cause=(
                        "Isolated one-time timing difference on an annual software conference sponsorship "
                        "invoice uploaded by organizer on the 13th."
                    ),
                    resolution=(
                        "Organizer uploaded B2B invoice in the following month; claimed cleanly in "
                        "next GSTR-3B with no further vendor issues."
                    ),
                    date="2026-09-19",
                ),
                FilingRecord(
                    filing_period="2026-10",
                    filing_type="GSTR-1",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="All B2B SaaS invoices matched e-invoice records.",
                    resolution="No corrective action required.",
                    date="2026-11-10",
                ),
            ],
        ),
        SyntheticClient(
            client_id="CLT-010",
            business_name="Hooghly Packaging & Corrugated Boxes",
            gstin=build_synthetic_gstin("19", "AABCH", "1545", "N", "2"),
            state="West Bengal",
            business_type="Industrial Corrugated Packaging Manufacturing",
            annual_turnover_bracket="Rs. 1.5 Cr - Rs. 5 Cr",
            is_synthetic=True,
            filing_history=[
                FilingRecord(
                    filing_period="2026-01",
                    filing_type="GSTR-1",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Outward B2B supplies reconciled with dispatch register.",
                    resolution="No corrective action required.",
                    date="2026-02-11",
                ),
                FilingRecord(
                    filing_period="2026-04",
                    filing_type="GSTR-3B",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Kraft paper inward ITC matched GSTR-2B.",
                    resolution="No corrective action required.",
                    date="2026-05-19",
                ),
                FilingRecord(
                    filing_period="2026-07",
                    filing_type="GSTR-1",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="All invoices and credit notes matched accounting books.",
                    resolution="No corrective action required.",
                    date="2026-08-10",
                ),
                FilingRecord(
                    filing_period="2026-10",
                    filing_type="GSTR-3B",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Clean tax computation and timely payment.",
                    resolution="No corrective action required.",
                    date="2026-11-18",
                ),
            ],
        ),
        SyntheticClient(
            client_id="CLT-011",
            business_name="Malabar Spice & Essential Oils Co.",
            gstin=build_synthetic_gstin("32", "AAACM", "2656", "Q", "5"),
            state="Kerala",
            business_type="Essential Oils Extraction & Wholesale",
            annual_turnover_bracket="Rs. 1.5 Cr - Rs. 5 Cr",
            is_synthetic=True,
            filing_history=[
                FilingRecord(
                    filing_period="2026-02",
                    filing_type="GSTR-1",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Inter-state and intra-state B2B invoices matched POS rules.",
                    resolution="No corrective action required.",
                    date="2026-03-10",
                ),
                FilingRecord(
                    filing_period="2026-05",
                    filing_type="GSTR-3B",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Inward packaging and extraction solvent ITC matched GSTR-2B.",
                    resolution="No corrective action required.",
                    date="2026-06-19",
                ),
                FilingRecord(
                    filing_period="2026-08",
                    filing_type="GSTR-1",
                    status="Filed with Variance",
                    issue_type="GSTIN mismatch on vendor invoice",
                    notice_type=None,
                    root_cause=(
                        "Isolated typo by a new laboratory calibration vendor who transposed two digits "
                        "of client GSTIN on a single service bill."
                    ),
                    resolution=(
                        "Vendor issued amended invoice within the same quarter; fully resolved and no "
                        "repeat occurrences."
                    ),
                    date="2026-09-11",
                ),
                FilingRecord(
                    filing_period="2026-11",
                    filing_type="GSTR-3B",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="All inward credits verified against GSTR-2B.",
                    resolution="No corrective action required.",
                    date="2026-12-15",
                ),
            ],
        ),
        SyntheticClient(
            client_id="CLT-012",
            business_name="Gurugram Precision Moulds & Tooling",
            gstin=build_synthetic_gstin("06", "AABCG", "3767", "T", "0"),
            state="Haryana",
            business_type="Plastic Injection Moulds & Dies",
            annual_turnover_bracket="Rs. 5 Cr - Rs. 20 Cr",
            is_synthetic=True,
            filing_history=[
                FilingRecord(
                    filing_period="2026-01",
                    filing_type="GSTR-1",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Tooling supply invoices and job-work challans reconciled.",
                    resolution="No corrective action required.",
                    date="2026-02-10",
                ),
                FilingRecord(
                    filing_period="2026-04",
                    filing_type="GSTR-3B",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Capital goods ITC properly claimed and documented.",
                    resolution="No corrective action required.",
                    date="2026-05-19",
                ),
                FilingRecord(
                    filing_period="2026-07",
                    filing_type="GSTR-1",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Outward supply register matched e-way bills cleanly.",
                    resolution="No corrective action required.",
                    date="2026-08-11",
                ),
                FilingRecord(
                    filing_period="2026-09",
                    filing_type="GSTR-9",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Annual job-work ITC-04 and GSTR-9 reconciliation completed cleanly.",
                    resolution="No corrective action required.",
                    date="2026-10-27",
                ),
                FilingRecord(
                    filing_period="2026-11",
                    filing_type="GSTR-3B",
                    status="Filed",
                    issue_type=None,
                    notice_type=None,
                    root_cause="Clean monthly return with zero mismatches.",
                    resolution="No corrective action required.",
                    date="2026-12-15",
                ),
            ],
        ),
    ]
    return clients


def validate_clients(clients: list[SyntheticClient]) -> None:
    """Validate structure, synthetic GSTIN format, record counts, and date consistency."""
    if len(clients) != 12:
        raise ValueError(f"Expected 12 clients, got {len(clients)}")

    seen_ids: set[str] = set()
    seen_gstins: set[str] = set()

    for client in clients:
        if client.client_id in seen_ids:
            raise ValueError(f"Duplicate client_id: {client.client_id}")
        seen_ids.add(client.client_id)

        if client.gstin in seen_gstins:
            raise ValueError(f"Duplicate synthetic GSTIN: {client.gstin}")
        seen_gstins.add(client.gstin)

        if not GSTIN_PATTERN.match(client.gstin):
            raise ValueError(f"Malformed synthetic GSTIN for {client.client_id}: {client.gstin}")

        record_count = len(client.filing_history)
        if not (4 <= record_count <= 6):
            raise ValueError(f"{client.client_id} must have 4-6 filing records, got {record_count}")

        for rec in client.filing_history:
            if not re.match(r"^2026-(0[1-9]|1[0-2])$", rec.filing_period):
                raise ValueError(f"Unexpected filing_period {rec.filing_period} in {client.client_id}")
            if not re.match(r"^2026-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$", rec.date):
                raise ValueError(f"Unexpected filing date {rec.date} in {client.client_id}")
            # Filing date must be in or after the filing period month
            if rec.date[:7] < rec.filing_period:
                raise ValueError(
                    f"Filing date {rec.date} precedes filing_period {rec.filing_period} in {client.client_id}"
                )
            if rec.issue_type is not None and rec.issue_type not in VALID_ISSUE_TYPES:
                raise ValueError(f"Unknown issue_type {rec.issue_type} in {client.client_id}")


def generate_summary_markdown(clients: list[SyntheticClient]) -> str:
    """Create a human-readable summary of repeating compliance patterns vs clean clients."""
    lines: list[str] = [
        "# Synthetic GST Clients — Repeating Patterns Summary",
        "",
        "> **Disclaimer:** All 12 SME profiles, 15-character GSTINs, vendor names, notices, and "
        "filing histories in `synthetic_clients.json` are **100% synthetic** for HackWithHyderabad 4.0 "
        "demonstration and testing. None represent real registered taxpayers or official GST notices.",
        "",
        "## Overview",
        "",
        f"- **Total Synthetic Clients:** {len(clients)}",
        f"- **Total Filing Records:** {sum(len(c.filing_history) for c in clients)}",
        "- **Clients with Repeating Issue Patterns:** 5 (`CLT-001` to `CLT-005`)",
        "- **Clean / Isolated-Issue Clients (Contrast Cases):** 7 (`CLT-006` to `CLT-012`)",
        "",
        "---",
        "",
        "## 1. Clients with Repeating Issue Patterns (Memory Test Targets)",
        "",
    ]

    for client in clients[:5]:
        issues = [r for r in client.filing_history if r.issue_type is not None]
        lines.extend(
            [
                f"### {client.client_id} — {client.business_name} (`{client.gstin}`)",
                f"- **State:** {client.state} | **Sector:** {client.business_type} | **Turnover:** {client.annual_turnover_bracket}",
                f"- **Records:** {len(client.filing_history)} | **Historical Issues:** {len(issues)}",
                "- **Pattern Evidence:**",
            ]
        )
        for rec in issues:
            lines.append(
                f"  - `{rec.filing_period}` ({rec.filing_type}, *{rec.status}*): **{rec.issue_type}** — "
                f"Root cause: {rec.root_cause} | Outcome: {rec.resolution}"
            )
        lines.append("")

    lines.extend(
        [
            "---",
            "",
            "## 2. Clean & Isolated-Issue Clients (False-Positive Contrast Cases)",
            "",
            "| Client ID | Business Name | Synthetic GSTIN | State | Records | Issues | Pattern Status |",
            "|---|---|---|---|---:|---:|---|",
        ]
    )

    for client in clients[5:]:
        issues = [r for r in client.filing_history if r.issue_type is not None]
        pattern_status = "Clean History (0 issues)" if not issues else f"Isolated Incident ({issues[0].issue_type})"
        lines.append(
            f"| `{client.client_id}` | {client.business_name} | `{client.gstin}` | "
            f"{client.state} | {len(client.filing_history)} | {len(issues)} | {pattern_status} |"
        )

    lines.append("")
    return "\n".join(lines)


def write_dataset(output_dir: Path) -> dict[str, Any]:
    """Generate, validate, and write `synthetic_clients.json` and `repeating_patterns_summary.md`."""
    clients = _build_clients()
    validate_clients(clients)

    payload = {
        "dataset_info": {
            "name": "GST-Memory AI Synthetic SME Dataset",
            "is_synthetic": True,
            "disclaimer": "Fictional Indian SMEs and synthetic GSTINs for hackathon demonstration only.",
            "client_count": len(clients),
            "total_filing_records": sum(len(c.filing_history) for c in clients),
        },
        "clients": [
            {
                **{k: v for k, v in asdict(client).items() if k != "filing_history"},
                "filing_history": [asdict(rec) for rec in client.filing_history],
            }
            for client in clients
        ],
    }

    json_path = output_dir / "synthetic_clients.json"
    summary_path = output_dir / "repeating_patterns_summary.md"

    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    summary_path.write_text(generate_summary_markdown(clients), encoding="utf-8")
    return payload


if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parent
    result = write_dataset(base_dir)
    print(
        f"Generated {result['dataset_info']['client_count']} synthetic clients and "
        f"{result['dataset_info']['total_filing_records']} filing records in {base_dir}."
    )
