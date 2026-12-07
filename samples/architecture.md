# Payment Platform Architecture

- **Payment Hub** [Component]: Orchestrates payment instructions across partners.
- **Partner Gateway** [Component]: Exposes partner-facing APIs for payment requests.
- **Reconciliation Service** [Component]: Matches settled transactions with ledger entries.
- **Aurora Ledger** [Data Asset]: Relational store holding settled transaction records.

Partner Gateway depends on Payment Hub.
The Payment Hub uses Aurora Ledger.
Reconciliation Service feeds Aurora Ledger.
Payment Hub publishes to Event Bus.
