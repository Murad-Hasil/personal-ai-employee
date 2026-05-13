# Odoo XML-RPC API Integration Research

**Research Date**: 2026-02-22
**Target**: Odoo Community Edition v19+
**Language**: Python 3.12
**Library**: xmlrpc.client (Python standard library)

---

## 1. Authentication Flow

### Overview
Odoo XML-RPC uses a **stateless authentication model** - there are no sessions. You authenticate once to get a user ID (uid), then pass credentials with every subsequent request.

### Key Endpoints

1. **`/xmlrpc/2/common`** - Meta-calls that don't require authentication
   - `authenticate()` - Get user ID
   - `version()` - Get server version info

2. **`/xmlrpc/2/object`** - Execute methods on Odoo models (requires authentication)
   - `execute_kw()` - Primary method for all CRUD operations

### Authentication Code Example

```python
import xmlrpc.client

# Configuration
url = "http://localhost:8069"  # or https://your-odoo-instance.com
db = "your_database_name"
username = "admin@example.com"  # or username
password = "your_password"  # or API key (Odoo 14+)

# Step 1: Connect to common endpoint
common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")

# Step 2: Authenticate and get user ID
uid = common.authenticate(db, username, password, {})

if not uid:
    raise Exception("Authentication failed - check credentials")

# Step 3: Connect to object endpoint for operations
models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")

# Step 4: Verify access with version check
version_info = common.version()
print(f"Connected to Odoo {version_info['server_version']}")
```

### API Keys (Odoo 14+)

From Odoo version 14 onwards, users can generate API keys from their profile settings. Use the API key in place of the password for enhanced security:

```python
# User generates API key from: Settings > Users > [Your User] > API Keys
api_key = "your_generated_api_key"
uid = common.authenticate(db, username, api_key, {})
```

---

## 2. Session Management

### Stateless Architecture

**Key Finding**: XML-RPC in Odoo is completely stateless. Unlike JSON-RPC (which uses session cookies), XML-RPC requires authentication credentials on every request.

### Implications

1. **No logout required** - Simply stop making requests
2. **No session expiry** - Credentials remain valid until changed
3. **Thread-safe** - Each request is independent
4. **Distributed-friendly** - No session state to manage across servers

### Connection Pattern

```python
class OdooClient:
    """Reusable Odoo XML-RPC client"""

    def __init__(self, url: str, db: str, username: str, password: str):
        self.url = url
        self.db = db
        self.username = username
        self.password = password

        # Initialize endpoints
        self.common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
        self.models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")

        # Authenticate once to get uid
        self.uid = self.common.authenticate(db, username, password, {})
        if not self.uid:
            raise ValueError("Authentication failed")

    def execute(self, model: str, method: str, *args, **kwargs):
        """Execute method on model with automatic credential passing"""
        return self.models.execute_kw(
            self.db, self.uid, self.password,
            model, method, args, kwargs
        )
```

### No Connection Pooling Needed

Since XML-RPC is stateless HTTP, standard HTTP connection pooling can be used if needed, but it's not required for correctness - only for performance optimization.

---

## 3. Error Handling

### Common Error Codes (Fault Codes)

| Code | Error Type | Description | Retry? |
|------|-----------|-------------|--------|
| 100 | Unauthorized Access | Invalid credentials or insufficient permissions | No |
| 200 | Method Not Found | Method doesn't exist or is misspelled | No |
| 400 | Bad Request | Malformed request or missing required fields | No |
| 404 | Resource Not Found | Record/resource doesn't exist | No |
| 500 | Internal Server Error | Server-side processing failure | Yes |

### Error Handling Pattern

```python
import xmlrpc.client
import logging
import time
from typing import Any, Optional

logger = logging.getLogger(__name__)

class OdooAPIError(Exception):
    """Base exception for Odoo API errors"""
    def __init__(self, fault_code: int, fault_string: str):
        self.fault_code = fault_code
        self.fault_string = fault_string
        super().__init__(f"[{fault_code}] {fault_string}")

def execute_with_retry(
    models: xmlrpc.client.ServerProxy,
    db: str,
    uid: int,
    password: str,
    model: str,
    method: str,
    args: list,
    kwargs: dict,
    max_retries: int = 3,
    backoff_factor: float = 2.0
) -> Any:
    """
    Execute Odoo method with exponential backoff retry logic.

    Only retries on transient errors (5xx codes).
    Permanent errors (4xx, authentication) fail immediately.
    """
    for attempt in range(max_retries):
        try:
            return models.execute_kw(
                db, uid, password,
                model, method, args, kwargs
            )

        except xmlrpc.client.Fault as e:
            fault_code = e.faultCode
            fault_string = e.faultString

            # Log the error
            logger.error(
                f"Odoo API error [attempt {attempt + 1}/{max_retries}]: "
                f"[{fault_code}] {fault_string}"
            )

            # Don't retry permanent errors (4xx, authentication)
            if fault_code in [100, 200, 400, 404]:
                raise OdooAPIError(fault_code, fault_string)

            # Retry transient errors (5xx) with exponential backoff
            if fault_code >= 500 and attempt < max_retries - 1:
                sleep_time = backoff_factor ** attempt
                logger.info(f"Retrying in {sleep_time}s...")
                time.sleep(sleep_time)
                continue

            # Max retries exhausted
            raise OdooAPIError(fault_code, fault_string)

        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            raise

# Usage example
try:
    result = execute_with_retry(
        models, db, uid, password,
        'res.partner', 'search',
        [[['name', '=', 'Acme Corp']]],
        {}
    )
except OdooAPIError as e:
    if e.fault_code == 100:
        print("Authentication failed - check credentials")
    elif e.fault_code == 404:
        print("Record not found")
    else:
        print(f"API error: {e}")
```

### Best Practices for Error Handling

1. **Implement comprehensive try-except blocks** - Prevent abrupt application termination
2. **Use structured logging** - Record timestamps, error types, and stack traces
3. **Validate inputs before sending** - Use schemas (e.g., Pydantic) to catch errors early
4. **Set appropriate timeouts** - Minimum 60s, extend to 120s for high-latency environments
5. **Limit retry count** - Maximum 3 retries with exponential backoff
6. **Only retry transient errors** - Don't retry 4xx errors (permanent failures)
7. **Monitor and alert** - Use centralized logging (ELK Stack) or APM tools

### Timeout Configuration

```python
import socket

# Set socket timeout globally (affects all xmlrpc.client connections)
socket.setdefaulttimeout(120)  # 120 seconds

# Or create custom transport with timeout
import xmlrpc.client
import http.client

class TimeoutTransport(xmlrpc.client.Transport):
    def __init__(self, timeout=120, *args, **kwargs):
        self.timeout = timeout
        super().__init__(*args, **kwargs)

    def make_connection(self, host):
        conn = http.client.HTTPConnection(host, timeout=self.timeout)
        return conn

# Use custom transport
models = xmlrpc.client.ServerProxy(
    f"{url}/xmlrpc/2/object",
    transport=TimeoutTransport(timeout=120)
)
```

---

## 4. Account Models

### account.move (Invoices and Bills)

The `account.move` model represents all accounting entries, including invoices and bills.

#### Required Fields for Invoice Creation

```python
# Minimum required fields
invoice_data = {
    'partner_id': 123,              # REQUIRED: Customer/Supplier ID
    'move_type': 'out_invoice',     # REQUIRED: See move types below
    'invoice_date': '2026-02-22',   # REQUIRED: Invoice date (YYYY-MM-DD)
    'invoice_line_ids': [           # REQUIRED: At least one line
        (0, 0, {
            'name': 'Product description',
            'product_id': 456,       # Optional but recommended
            'quantity': 1.0,
            'price_unit': 100.0,
            'tax_ids': [(6, 0, [7])], # [(6, 0, [tax_ids])]
        })
    ],
    # Optional but recommended
    'journal_id': 1,                # Sales journal ID
    'currency_id': 1,               # Currency (default: company currency)
}
```

#### Move Types

| move_type | Description |
|-----------|-------------|
| `out_invoice` | Customer Invoice |
| `out_refund` | Customer Credit Note |
| `in_invoice` | Vendor Bill |
| `in_refund` | Vendor Refund |

#### State Transitions

```
draft → posted → (payment_state: not_paid → partial → paid)
  ↓
cancel
```

States:
- **draft**: New, editable invoice
- **posted**: Confirmed invoice (generates accounting entries)
- **cancel**: Cancelled invoice (can't be paid)

Payment States (invoice_payment_state field):
- **not_paid**: No payment received
- **partial**: Partially paid
- **paid**: Fully paid
- **reversed**: Reversed
- **in_payment**: Payment in progress

#### Creating and Posting an Invoice

```python
# Step 1: Create invoice in draft state
invoice_id = models.execute_kw(
    db, uid, password,
    'account.move', 'create', [{
        'partner_id': partner_id,
        'move_type': 'out_invoice',
        'invoice_date': '2026-02-22',
        'invoice_line_ids': [
            (0, 0, {
                'name': 'Consulting Services',
                'quantity': 8.0,
                'price_unit': 150.0,
                'tax_ids': [(6, 0, [tax_id])],
            })
        ],
    }]
)

# Step 2: Post the invoice (makes it official)
models.execute_kw(
    db, uid, password,
    'account.move', 'action_post', [[invoice_id]]
)

# Step 3: Check invoice state
invoice = models.execute_kw(
    db, uid, password,
    'account.move', 'read', [[invoice_id]],
    {'fields': ['state', 'invoice_payment_state', 'amount_total']}
)[0]

print(f"Invoice state: {invoice['state']}")  # 'posted'
print(f"Payment state: {invoice['invoice_payment_state']}")  # 'not_paid'
print(f"Total: {invoice['amount_total']}")
```

### account.payment (Payments)

The `account.payment` model represents individual payment transactions.

#### Creating a Payment

```python
# Register payment for an invoice
payment_vals = {
    'payment_type': 'inbound',      # 'inbound' for customer, 'outbound' for vendor
    'partner_type': 'customer',     # 'customer' or 'supplier'
    'partner_id': partner_id,
    'amount': 1200.0,
    'date': '2026-02-22',
    'journal_id': bank_journal_id,  # Bank/cash journal
    'payment_method_id': payment_method_id,  # e.g., manual, check, bank transfer
}

payment_id = models.execute_kw(
    db, uid, password,
    'account.payment', 'create', [payment_vals]
)

# Post the payment
models.execute_kw(
    db, uid, password,
    'account.payment', 'action_post', [[payment_id]]
)
```

#### Reconciling Payment with Invoice

In Odoo 14+, use `account.payment.register` wizard to link payments to invoices:

```python
# Method 1: Using account.payment.register wizard (recommended)
payment_register_id = models.execute_kw(
    db, uid, password,
    'account.payment.register', 'create', [{
        'payment_date': '2026-02-22',
        'amount': invoice_amount,
        'journal_id': bank_journal_id,
    }],
    {'active_ids': [invoice_id], 'active_model': 'account.move'}
)

# Create and post payment
models.execute_kw(
    db, uid, password,
    'account.payment.register', 'action_create_payments', [[payment_register_id]]
)

# Method 2: Manual reconciliation (advanced)
# Get move lines from invoice and payment
invoice_lines = models.execute_kw(
    db, uid, password,
    'account.move.line', 'search_read',
    [[['move_id', '=', invoice_id], ['account_id.reconcile', '=', True]]],
    {'fields': ['id']}
)

payment_lines = models.execute_kw(
    db, uid, password,
    'account.move.line', 'search_read',
    [[['payment_id', '=', payment_id], ['account_id.reconcile', '=', True]]],
    {'fields': ['id']}
)

# Reconcile lines
line_ids = [l['id'] for l in invoice_lines] + [l['id'] for l in payment_lines]
models.execute_kw(
    db, uid, password,
    'account.move.line', 'reconcile', [line_ids]
)
```

---

## 5. Partner Search

### Searching res.partner by Name

The `res.partner` model represents customers, suppliers, and contacts.

#### Basic Search with ilike (Fuzzy Matching)

```python
# Search for partners with name containing "Acme" (case-insensitive)
partner_ids = models.execute_kw(
    db, uid, password,
    'res.partner', 'search',
    [[['name', 'ilike', 'Acme']]]  # ilike = case-insensitive LIKE
)

# Get partner details
partners = models.execute_kw(
    db, uid, password,
    'res.partner', 'read',
    [partner_ids],
    {'fields': ['name', 'email', 'phone', 'is_company']}
)

for partner in partners:
    print(f"{partner['name']} - {partner['email']}")
```

#### Search Operators

| Operator | Description | Example |
|----------|-------------|---------|
| `=` | Exact match | `['name', '=', 'Acme Corp']` |
| `!=` | Not equal | `['active', '!=', False]` |
| `ilike` | Case-insensitive LIKE | `['name', 'ilike', 'acme']` |
| `like` | Case-sensitive LIKE | `['name', 'like', 'Acme%']` |
| `in` | In list | `['id', 'in', [1, 2, 3]]` |
| `not in` | Not in list | `['id', 'not in', [1, 2]]` |
| `>`, `<`, `>=`, `<=` | Comparison | `['id', '>', 100]` |

#### Using name_search (Optimized)

Odoo provides a specialized `name_search` method for name-based lookups:

```python
# name_search returns [(id, display_name), ...]
results = models.execute_kw(
    db, uid, password,
    'res.partner', 'name_search',
    ['Acme'],  # Search term
    {'limit': 10}  # Optional limit
)

# Results: [(123, 'Acme Corp'), (456, 'Acme Industries'), ...]
for partner_id, display_name in results:
    print(f"ID: {partner_id}, Name: {display_name}")
```

#### search_read (Combined Operation)

Instead of separate `search()` + `read()`, use `search_read()`:

```python
# One call instead of two
partners = models.execute_kw(
    db, uid, password,
    'res.partner', 'search_read',
    [[['name', 'ilike', 'Acme']]],  # Domain
    {'fields': ['name', 'email', 'phone'], 'limit': 10, 'offset': 0}
)

# Returns list of dicts directly
for partner in partners:
    print(partner['name'])
```

#### Handling Missing Partners

```python
def find_or_create_partner(name: str, email: Optional[str] = None) -> int:
    """Find partner by name or create if not found"""

    # Try exact match first
    partner_ids = models.execute_kw(
        db, uid, password,
        'res.partner', 'search',
        [[['name', '=', name]]],
        {'limit': 1}
    )

    if partner_ids:
        return partner_ids[0]

    # Try fuzzy match
    partner_ids = models.execute_kw(
        db, uid, password,
        'res.partner', 'search',
        [[['name', 'ilike', name]]],
        {'limit': 1}
    )

    if partner_ids:
        return partner_ids[0]

    # Create new partner
    partner_data = {'name': name}
    if email:
        partner_data['email'] = email

    partner_id = models.execute_kw(
        db, uid, password,
        'res.partner', 'create',
        [partner_data]
    )

    logger.info(f"Created new partner: {name} (ID: {partner_id})")
    return partner_id
```

---

## 6. Best Practices

### Connection Pooling

XML-RPC doesn't require special connection pooling since it's stateless HTTP. However, for performance:

```python
import xmlrpc.client
from functools import lru_cache

@lru_cache(maxsize=1)
def get_odoo_endpoints(url: str):
    """Cache endpoint connections (reusable)"""
    return {
        'common': xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common"),
        'models': xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object"),
    }

# Reuse connections
endpoints = get_odoo_endpoints("http://localhost:8069")
common = endpoints['common']
models = endpoints['models']
```

### Timeout Handling

```python
import socket

# Global socket timeout (affects all connections)
socket.setdefaulttimeout(120)

# Or use custom transport (see Error Handling section)
```

### Request Validation

Use Pydantic for input validation before sending to Odoo:

```python
from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import date

class InvoiceLineCreate(BaseModel):
    name: str = Field(..., min_length=1)
    quantity: float = Field(default=1.0, gt=0)
    price_unit: float = Field(..., ge=0)
    product_id: Optional[int] = None
    tax_ids: List[int] = []

class InvoiceCreate(BaseModel):
    partner_id: int = Field(..., gt=0)
    move_type: str = Field(..., pattern='^(out_invoice|in_invoice|out_refund|in_refund)$')
    invoice_date: date
    invoice_line_ids: List[InvoiceLineCreate] = Field(..., min_items=1)
    journal_id: Optional[int] = None

    @validator('invoice_date')
    def date_not_future(cls, v):
        if v > date.today():
            raise ValueError('Invoice date cannot be in the future')
        return v

    def to_odoo_format(self):
        """Convert to Odoo create format"""
        return {
            'partner_id': self.partner_id,
            'move_type': self.move_type,
            'invoice_date': self.invoice_date.isoformat(),
            'invoice_line_ids': [
                (0, 0, {
                    'name': line.name,
                    'quantity': line.quantity,
                    'price_unit': line.price_unit,
                    'product_id': line.product_id,
                    'tax_ids': [(6, 0, line.tax_ids)] if line.tax_ids else False,
                })
                for line in self.invoice_line_ids
            ],
            'journal_id': self.journal_id,
        }

# Usage
try:
    invoice_data = InvoiceCreate(
        partner_id=123,
        move_type='out_invoice',
        invoice_date=date.today(),
        invoice_line_ids=[
            InvoiceLineCreate(
                name='Consulting',
                quantity=8,
                price_unit=150.0
            )
        ]
    )

    invoice_id = models.execute_kw(
        db, uid, password,
        'account.move', 'create',
        [invoice_data.to_odoo_format()]
    )
except ValueError as e:
    print(f"Validation error: {e}")
```

### Batch Operations

When processing multiple records, use batch operations:

```python
# BAD: One request per record
for partner_name in partner_names:
    partner_id = models.execute_kw(..., 'search', [[['name', '=', partner_name]]])

# GOOD: Single batch request
partner_ids = models.execute_kw(
    db, uid, password,
    'res.partner', 'search',
    [[['name', 'in', partner_names]]]
)
```

### Limit Payload Size

Don't send more than 500 records per request to avoid timeouts:

```python
def batch_create(model: str, records: List[dict], batch_size: int = 500):
    """Create records in batches"""
    created_ids = []

    for i in range(0, len(records), batch_size):
        batch = records[i:i + batch_size]
        batch_ids = models.execute_kw(
            db, uid, password,
            model, 'create', batch
        )
        created_ids.extend(batch_ids)

    return created_ids
```

### Environment Variables for Configuration

```python
import os
from dotenv import load_dotenv

load_dotenv()

ODOO_CONFIG = {
    'url': os.getenv('ODOO_URL', 'http://localhost:8069'),
    'db': os.getenv('ODOO_DB'),
    'username': os.getenv('ODOO_USERNAME'),
    'password': os.getenv('ODOO_PASSWORD'),  # or API key
}

# Validate required config
missing = [k for k, v in ODOO_CONFIG.items() if not v]
if missing:
    raise ValueError(f"Missing required Odoo config: {missing}")
```

---

## 7. Complete Working Example

```python
#!/usr/bin/env python3
"""
Complete Odoo XML-RPC integration example
"""
import xmlrpc.client
import logging
from typing import Optional, Dict, Any
from datetime import date

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OdooClient:
    """Production-ready Odoo XML-RPC client"""

    def __init__(self, url: str, db: str, username: str, password: str):
        self.url = url
        self.db = db
        self.username = username
        self.password = password

        # Initialize endpoints
        self.common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
        self.models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")

        # Authenticate
        self.uid = self.common.authenticate(db, username, password, {})
        if not self.uid:
            raise ValueError("Authentication failed - check credentials")

        logger.info(f"Connected to Odoo as user ID {self.uid}")

    def execute(self, model: str, method: str, *args, **kwargs) -> Any:
        """Execute method with error handling"""
        try:
            return self.models.execute_kw(
                self.db, self.uid, self.password,
                model, method, args, kwargs
            )
        except xmlrpc.client.Fault as e:
            logger.error(f"Odoo API error: [{e.faultCode}] {e.faultString}")
            raise

    def find_partner(self, name: str) -> Optional[int]:
        """Find partner by name (fuzzy match)"""
        partner_ids = self.execute(
            'res.partner', 'search',
            [['name', 'ilike', name]],
            {'limit': 1}
        )
        return partner_ids[0] if partner_ids else None

    def create_partner(self, name: str, email: Optional[str] = None) -> int:
        """Create new partner"""
        partner_data = {'name': name}
        if email:
            partner_data['email'] = email

        partner_id = self.execute('res.partner', 'create', partner_data)
        logger.info(f"Created partner: {name} (ID: {partner_id})")
        return partner_id

    def create_invoice(
        self,
        partner_id: int,
        lines: list,
        invoice_date: Optional[date] = None,
        auto_post: bool = False
    ) -> int:
        """
        Create customer invoice.

        Args:
            partner_id: Customer ID
            lines: List of dicts with keys: name, quantity, price_unit, tax_ids
            invoice_date: Invoice date (defaults to today)
            auto_post: If True, automatically post the invoice

        Returns:
            Invoice ID
        """
        invoice_data = {
            'partner_id': partner_id,
            'move_type': 'out_invoice',
            'invoice_date': (invoice_date or date.today()).isoformat(),
            'invoice_line_ids': [
                (0, 0, {
                    'name': line['name'],
                    'quantity': line.get('quantity', 1.0),
                    'price_unit': line['price_unit'],
                    'tax_ids': [(6, 0, line.get('tax_ids', []))],
                })
                for line in lines
            ],
        }

        invoice_id = self.execute('account.move', 'create', invoice_data)
        logger.info(f"Created invoice ID {invoice_id}")

        if auto_post:
            self.execute('account.move', 'action_post', [invoice_id])
            logger.info(f"Posted invoice ID {invoice_id}")

        return invoice_id

    def register_payment(self, invoice_id: int, amount: float, payment_date: Optional[date] = None) -> int:
        """Register payment for invoice"""
        # Create payment register wizard
        payment_register_id = self.execute(
            'account.payment.register', 'create',
            {
                'payment_date': (payment_date or date.today()).isoformat(),
                'amount': amount,
            },
            {'active_ids': [invoice_id], 'active_model': 'account.move'}
        )

        # Create and post payment
        self.execute(
            'account.payment.register', 'action_create_payments',
            [payment_register_id]
        )

        logger.info(f"Registered payment of {amount} for invoice {invoice_id}")
        return payment_register_id

# Usage example
if __name__ == '__main__':
    # Initialize client
    client = OdooClient(
        url='http://localhost:8069',
        db='mydb',
        username='admin',
        password='admin'
    )

    # Find or create partner
    partner_id = client.find_partner('Acme Corp')
    if not partner_id:
        partner_id = client.create_partner('Acme Corp', 'contact@acme.com')

    # Create invoice
    invoice_id = client.create_invoice(
        partner_id=partner_id,
        lines=[
            {
                'name': 'Consulting Services',
                'quantity': 8.0,
                'price_unit': 150.0,
                'tax_ids': [],  # Add tax IDs if needed
            }
        ],
        auto_post=True
    )

    # Register payment
    client.register_payment(invoice_id, amount=1200.0)

    print(f"Invoice {invoice_id} created and paid successfully!")
```

---

## Sources

- [Odoo 19.0 External RPC API Documentation](https://www.odoo.com/documentation/19.0/developer/reference/external_rpc_api.html)
- [How to Integrate an External API with Odoo Using XML-RPC](https://www.netilligence.io/blog/how-to-integrate-an-external-api-with-odoo-using-xml-rpc/)
- [Solving Common Odoo XML-RPC Errors - Developer Guide](https://moldstud.com/articles/p-solving-common-odoo-xml-rpc-errors-a-comprehensive-developer-guide)
- [Odoo External API Documentation (v18)](https://www.odoo.com/documentation/18.0/developer/reference/external_api.html)
- [Odoo Forum: XML-RPC Authentication and Usage](https://www.odoo.com/forum/help-1)
- [Mastering Retry Logic in Python: Best Practices](https://pythonprograming.com/blog/mastering-retry-logic-in-python-best-practices-for-robust-api-calls)
- [Odoo Integration: Advanced Technical Strategies](https://pyramidbits.tech/odoo-integration-with-existing-business-systems/)

---

## Next Steps

1. Set up local Odoo v19 Community Edition instance
2. Create test database with sample accounting data
3. Implement OdooClient wrapper class
4. Test authentication and basic CRUD operations
5. Implement invoice creation and payment registration workflows
6. Add comprehensive error handling and logging
7. Write unit tests with mocked XML-RPC responses
8. Document configuration requirements in .env.example
