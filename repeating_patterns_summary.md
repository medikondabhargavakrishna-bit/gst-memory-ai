# Synthetic GST Clients — Repeating Patterns Summary

> **Disclaimer:** All 12 SME profiles, 15-character GSTINs, vendor names, notices, and filing histories in `synthetic_clients.json` are **100% synthetic** for HackWithHyderabad 4.0 demonstration and testing. None represent real registered taxpayers or official GST notices.

## Overview

- **Total Synthetic Clients:** 12
- **Total Filing Records:** 58
- **Clients with Repeating Issue Patterns:** 5 (`CLT-001` to `CLT-005`)
- **Clean / Isolated-Issue Clients (Contrast Cases):** 7 (`CLT-006` to `CLT-012`)

---

## 1. Clients with Repeating Issue Patterns (Memory Test Targets)

### CLT-001 — Sri Lakshmi Electrical Traders (`36AABCS1041K1Z5`)
- **State:** Telangana | **Sector:** Wholesale Electrical Goods & Switchgear | **Turnover:** Rs. 5 Cr - Rs. 20 Cr
- **Records:** 6 | **Historical Issues:** 3
- **Pattern Evidence:**
  - `2026-01` (GSTR-3B, *Filed with Variance*): **ITC mismatch** — Root cause: Supplier Deccan Copper & Switchgear Pvt Ltd filed GSTR-1 after the due date, causing Rs. 1,42,000 of inward ITC to be missing in GSTR-2B. | Outcome: CA followed up with supplier accounts team by email and reconciled GSTR-2B against purchase register; ITC deferred to next period.
  - `2026-05` (GSTR-3B, *Notice Received*): **Non-filing by vendor blocking buyer's ITC** — Root cause: Recurring delay by supplier Deccan Copper & Switchgear Pvt Ltd in filing GSTR-1 for May invoices caused Rs. 1,88,500 ITC mismatch in GSTR-2B. | Outcome: Previous email follow-up proved insufficient; CA escalated to vendor management and recommended holding 18% GST portion on vendor payouts until GSTR-1 reflection.
  - `2026-07` (GSTR-3B, *Filed with Variance*): **ITC mismatch** — Root cause: Supplier Deccan Copper & Switchgear Pvt Ltd again delayed GSTR-1 submission for two high-value cable invoices, leaving Rs. 96,400 unreflected in GSTR-2B. | Outcome: Held GST payment tranche per escalation policy and reconciled GSTR-2B before claiming eligible ITC in subsequent month.

### CLT-002 — Deccan Precision Components Pvt Ltd (`29AAECD2082M1Z2`)
- **State:** Karnataka | **Sector:** CNC Machined Auto Components Manufacturing | **Turnover:** Rs. 20 Cr - Rs. 50 Cr
- **Records:** 5 | **Historical Issues:** 3
- **Pattern Evidence:**
  - `2026-02` (GSTR-1, *Action Required*): **E-way bill discrepancy** — Root cause: Warehouse dispatch team generated e-way bills using provisional crate weights and vehicle numbers prior to final weighbridge confirmation. | Outcome: CA reconciled cancelled vs active e-way bills and updated GSTR-1 invoice values before filing.
  - `2026-06` (GSTR-1, *Action Required*): **E-way bill discrepancy** — Root cause: Dispatch team repeated provisional e-way bill generation without cancelling superseded transit slips when transporter changed vehicles at Peenya hub. | Outcome: Submitted reconciliation sheet with transporter LR copies; previous verbal reminder to warehouse staff did not stop recurrence.
  - `2026-08` (GSTR-1, *Filed with Variance*): **E-way bill discrepancy** — Root cause: Provisional dispatch weights entered in e-way bill portal differed by 14% from final tax invoice billed to OEM buyer. | Outcome: Recommended ERP lock requiring weighbridge slip attachment before e-way bill generation; awaiting client IT sign-off.

### CLT-003 — Sahyadri Agro & Cold Chain LLP (`27AAFFS3194P1Z7`)
- **State:** Maharashtra | **Sector:** Cold Storage & Agricultural Logistics | **Turnover:** Rs. 5 Cr - Rs. 20 Cr
- **Records:** 5 | **Historical Issues:** 3
- **Pattern Evidence:**
  - `2026-01` (GSTR-3B, *Filed with Variance*): **Reverse charge mechanism error** — Root cause: Unregistered Goods Transport Agency (GTA) freight bills booked under general expenses without computing 5% RCM liability in Table 3.1(d) of GSTR-3B. | Outcome: CA identified missed GTA vouchers during post-filing review and paid differential RCM tax in next month's GSTR-3B.
  - `2026-05` (GSTR-3B, *Notice Received*): **Reverse charge mechanism error** — Root cause: Branch bookkeeper again booked GTA freight bills and security agency invoices without flagging RCM applicability prior to GSTR-3B preparation. | Outcome: Paid RCM liability with applicable reconciliation schedule; manual spreadsheet checklist shared earlier failed due to branch staff turnover.
  - `2026-08` (GSTR-3B, *Filed with Variance*): **Reverse charge mechanism error** — Root cause: Peak harvest logistics surge led to 19 GTA consignment notes omitted from RCM computation in GSTR-3B. | Outcome: CA instituted mandatory pre-filing freight ledger filter in accounting software for all transporter GL codes.

### CLT-004 — Kaveri Textile Mills Pvt Ltd (`33AAACK4275R1Z9`)
- **State:** Tamil Nadu | **Sector:** Cotton Yarn Spinning & Grey Fabric Weaving | **Turnover:** Rs. 20 Cr - Rs. 50 Cr
- **Records:** 6 | **Historical Issues:** 4
- **Pattern Evidence:**
  - `2026-01` (GSTR-1, *Filed with Variance*): **HSN code error** — Root cause: Legacy ERP item master still used outdated 4-digit HSN codes for blended yarn SKUs instead of required 6-digit HSN classification. | Outcome: CA manually corrected HSN summary table in GSTR-1 JSON before upload and requested ERP master update.
  - `2026-03` (GSTR-3B, *Filed with Variance*): **GSTIN mismatch on vendor invoice** — Root cause: Raw cotton supplier billed Erode spinning unit using Tiruppur depot GSTIN, causing inward credit to appear under the wrong state registration. | Outcome: Requested supplier credit note and fresh invoice with Tamil Nadu Erode GSTIN via GSTR-1 amendment.
  - `2026-05` (GSTR-1, *Action Required*): **HSN code error** — Root cause: Legacy ERP item master was only partially updated; 18 newly added yarn counts defaulted to deprecated 4-digit HSN code. | Outcome: Manually patched GSTR-1 HSN summary again; partial ERP update did not fix root master template.
  - `2026-07` (GSTR-3B, *Filed with Variance*): **GSTIN mismatch on vendor invoice** — Root cause: Same cotton supplier repeated Tiruppur depot GSTIN on inward e-invoices due to unupdated customer master in vendor billing system. | Outcome: Issued formal vendor master verification form and blocked PO approval until vendor updated GSTIN mapping.

### CLT-005 — Vindhya Pharma Distributors (`24AABCV5366L1Z4`)
- **State:** Gujarat | **Sector:** Pharmaceutical Wholesale & Stockist | **Turnover:** Rs. 5 Cr - Rs. 20 Cr
- **Records:** 5 | **Historical Issues:** 3
- **Pattern Evidence:**
  - `2026-02` (GSTR-3B, *Late Filed*): **Late filing penalty** — Root cause: Delayed branch stockist sales consolidation from Vadodara and Surat depots delayed final tax computation past the 20th. | Outcome: Filed GSTR-3B with late fee discharged via electronic cash ledger; advised earlier cutoff on the 15th.
  - `2026-06` (GSTR-3B, *Late Filed*): **Late filing penalty** — Root cause: Depot sales returns and expiry credit-note approvals again missed the 15th cutoff, delaying director challan sign-off until the 23rd. | Outcome: Advisory email alone failed to enforce cutoff; CA set up T-5 day automated cutoff reminder and provisional tax challan workflow.
  - `2026-08` (GSTR-3B, *Late Filed*): **Late filing penalty** — Root cause: Treasury approval for GST cash challan delayed due to single-signatory banking token unavailability on filing deadline. | Outcome: Recommended adding secondary authorized signatory for GST challan payments and pre-funding electronic cash ledger by the 18th.

---

## 2. Clean & Isolated-Issue Clients (False-Positive Contrast Cases)

| Client ID | Business Name | Synthetic GSTIN | State | Records | Issues | Pattern Status |
|---|---|---|---|---:|---:|---|
| `CLT-006` | Narmada Food Processing Co. | `23AAACN6101D1Z8` | Madhya Pradesh | 5 | 0 | Clean History (0 issues) |
| `CLT-007` | Coromandel Marine Engineering Works | `37AABCC7212F1Z1` | Andhra Pradesh | 4 | 1 | Isolated Incident (HSN code error) |
| `CLT-008` | Aravalli Granite & Marble Exports | `08AADCA8323H1Z3` | Rajasthan | 5 | 0 | Clean History (0 issues) |
| `CLT-009` | Indraprastha SaaS & Cloud Solutions Pvt Ltd | `07AAECI9434J1Z6` | Delhi | 4 | 1 | Isolated Incident (ITC mismatch) |
| `CLT-010` | Hooghly Packaging & Corrugated Boxes | `19AABCH1545N1Z2` | West Bengal | 4 | 0 | Clean History (0 issues) |
| `CLT-011` | Malabar Spice & Essential Oils Co. | `32AAACM2656Q1Z5` | Kerala | 4 | 1 | Isolated Incident (GSTIN mismatch on vendor invoice) |
| `CLT-012` | Gurugram Precision Moulds & Tooling | `06AABCG3767T1Z0` | Haryana | 5 | 0 | Clean History (0 issues) |
