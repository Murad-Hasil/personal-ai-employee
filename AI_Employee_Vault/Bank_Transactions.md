---
last_sync: "2026-02-20T10:00:00Z"
transaction_count: 10
total_revenue_ytd: 12000.00
total_expenses_ytd: 500.00
---

# Bank Transactions

This file tracks all revenue and expense transactions for business intelligence and Odoo accounting sync.

## Instructions

- Add new transactions to the table below
- Use unique Transaction IDs (format: TXN-XXX)
- Positive amounts for revenue, negative for expenses
- Dates in ISO 8601 format (YYYY-MM-DD)
- "Synced to Odoo" column updated automatically by orchestrator

## Transactions

| Transaction ID | Date       | Amount   | Category | Description          | Synced to Odoo | Odoo Entry ID | Sync Error |
|----------------|------------|----------|----------|----------------------|----------------|---------------|------------|
| TXN-001        | 2026-01-05 | 2500.00  | revenue  | Client A invoice     | false          |               |            |
| TXN-002        | 2026-01-12 | 4500.00  | revenue  | Client B payment     | false          |               |            |
| TXN-003        | 2026-01-20 | 5000.00  | revenue  | Client C retainer    | false          |               |            |
| TXN-004        | 2026-01-15 | -500.00  | expense  | Server hosting (AWS) | false          |               |            |
| INV-59 | 2026-03-11 | 3500.00 | revenue | Development Services | true | | |

## Notes

- **Transaction ID**: Must be unique across all rows
- **Amount**: Positive for revenue, negative for expenses (include sign)
- **Category**: Must be "revenue" or "expense"
- **Synced to Odoo**: Automatically updated to "true" after successful Odoo sync
- **Odoo Entry ID**: Populated with Odoo account.move ID after sync
- **Sync Error**: Contains error message if sync fails

## YTD Summary (Auto-calculated)

- Total Revenue YTD: $12,000.00
- Total Expenses YTD: $500.00
- Net Income YTD: $11,500.00
