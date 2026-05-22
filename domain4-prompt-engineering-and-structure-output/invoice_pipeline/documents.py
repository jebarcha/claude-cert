# documents.py
# 10 sample invoices — varied formats to test extraction robustness
# Some are missing fields intentionally (governing_law, po_number, vat_number)
# to demonstrate nullable field behaviour

INVOICES = [
    {
        "id": "inv-001",
        "text": """
        INVOICE #INV-2024-001
        Date: January 15, 2024
        
        From: Acme Software Ltd
        To: GlobalCorp Inc
        
        Services: Cloud infrastructure consulting — Q4 2023
        Amount: $12,500.00
        VAT (20%): $2,500.00
        Total Due: $15,000.00
        
        Payment Terms: Net 30 from invoice date
        Purchase Order: PO-98765
        Governing Law: State of New York
        """
    },
    {
        "id": "inv-002",
        "text": """
        TAX INVOICE
        Invoice Number: 2024-0042
        Issued: 20th February 2024
        
        Supplier: DevOps Solutions Pty Ltd
        Client: StartupXYZ
        
        Item: DevOps pipeline implementation
        Subtotal: £8,000
        VAT: £1,600
        Total: £9,600
        
        Terms: Payment due 60 days from invoice
        """
        # Missing: po_number, governing_law
    },
    {
        "id": "inv-003",
        "text": """
        FACTURA / INVOICE
        No: F-2024-March-007
        Date: March 3, 2024
        
        Proveedor / Vendor: TechConsult MX
        Cliente / Client: Retail Group SA
        
        Concepto: Software development services
        Subtotal: $45,000 MXN
        IVA 16%: $7,200 MXN
        Total: $52,200 MXN
        
        Condiciones de pago / Payment Terms: 30 dias netos
        OC / PO Number: OC-2024-112
        """
        # Missing: governing_law, vat_number in standard format
    },
    {
        "id": "inv-004",
        "text": """
        Invoice
        
        From: FreelanceDev
        To: ClientCo
        
        Work completed: Website redesign
        
        | Item          | Qty | Rate    | Amount  |
        |---------------|-----|---------|---------|
        | Design        | 40h | $75/hr  | $3,000  |
        | Development   | 80h | $95/hr  | $7,600  |
        | Testing       | 20h | $65/hr  | $1,300  |
        
        Total: $11,900
        Due: 2024-04-15
        """
        # Missing: vat_number, po_number, governing_law, payment_terms not standard
    },
    {
        "id": "inv-005",
        "text": """
        INVOICE #5050
        Date: 05/05/2024
        
        Vendor: CloudArch Partners
        Bill To: Enterprise Solutions Ltd
        VAT Reg: GB-123456789
        
        Professional Services — Architecture Review
        Fee: $28,000.00
        
        Payment: Net 45
        PO Reference: ENT-PO-2024-456
        Jurisdiction: England and Wales
        """
    },
    {
        "id": "inv-006",
        "text": """
        Invoice Date: June 1 2024
        Invoice #: INV06012024
        
        From: DataPipeline Inc
        To: AnalyticsCo
        
        Services rendered:
        - Data warehouse migration: $18,000
        - Training sessions (3 days): $4,500
        - Documentation: $1,500
        
        Subtotal: $24,000
        Tax (8%): $1,920
        Total: $25,920
        
        Net 30. No PO issued for this engagement.
        """
        # Missing: po_number (explicitly stated), vat_number, governing_law
    },
    {
        "id": "inv-007",
        "text": """
        RECHNUNG / INVOICE
        Rechnungsnummer: DE-2024-0789
        Datum: 15. Juli 2024
        
        Auftragnehmer / Contractor: Berlin Tech GmbH
        Auftraggeber / Client: EU Retail AG
        USt-IdNr / VAT ID: DE987654321
        
        Leistung / Service: ERP integration consulting
        Nettobetrag / Net: €35,000
        MwSt 19% / VAT: €6,650
        Brutto / Gross: €41,650
        
        Zahlungsziel / Payment Terms: 14 Tage netto
        Bestellnummer / PO: EU-2024-PO-0099
        Gerichtsstand / Governing Law: Germany
        """
    },
    {
        "id": "inv-008",
        "text": """
        INVOICE
        
        Consultant: Jane Smith, Independent Contractor
        Client: SmallBiz LLC
        Date: August 2024
        
        Strategic consulting services — 10 hours @ $200/hr
        Total: $2,000
        
        Please transfer within 2 weeks of receipt.
        """
        # Missing: invoice_number unclear, vat_number, po_number, governing_law
    },
    {
        "id": "inv-009",
        "text": """
        Tax Invoice #AU-2024-1099
        Date: 15/09/2024
        
        From: Sydney Dev Shop Pty Ltd
        ABN: 12 345 678 901
        To: Pacific Retail Group
        
        Mobile app development — Phase 2
        
        Amount (ex GST): AUD $32,000
        GST (10%): AUD $3,200
        Total (inc GST): AUD $35,200
        
        Payment: 30 days EOM
        PO: PRG-APP-2024-07
        Governing Law: New South Wales, Australia
        """
    },
    {
        "id": "inv-010",
        "text": """
        INVOICE #INV-2024-FINAL
        October 31, 2024
        
        Provider: Consulting Partners LLP
        Client: MegaCorp International
        
        Project completion — Digital transformation programme
        
        | Milestone          | Value      |
        |--------------------|------------|
        | Phase 1 delivery   | $50,000    |
        | Phase 2 delivery   | $75,000    |
        | Final handover     | $25,000    |
        
        Subtotal: $150,000
        VAT: $30,000
        Grand Total: $180,000
        
        Payment Terms: Due on receipt
        PO Number: MC-DT-2024-001
        Governing Law: State of Delaware
        """
    },
]
