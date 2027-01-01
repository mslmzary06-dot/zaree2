from dataclasses import asdict, dataclass

@dataclass(frozen=True)
class Category:
    id: str
    name: str

@dataclass(frozen=True)
class Product:
    id: str
    name: str
    category_id: str
    unit: str
    qty: float
    buy_price: float
    profit_percent: float = 0.0
    suggested_price: float = 0.0
    purchase_account_id: str | None = None
    purchase_payment_type: str = 'cash'
    purchase_check_number: str = ''
    purchase_check_due_date: str = ''
    image_url: str = ''
    image_page_url: str = ''
    image_credit: str = ''

@dataclass(frozen=True)
class Customer:
    id: str
    sub_id: int
    name: str
    phone: str
    promotion_count: int = 0
    promotion_disabled: bool = False

@dataclass(frozen=True)
class Sale:
    id: str
    product_id: str
    customer_id: str
    product_name: str
    customer_name: str
    qty: float
    unit: str
    sell_price: float
    total: float
    date: str
    invoice_id: (str | None) = None
    buy_price: float = 0.0
    discount_percent: float = 0.0
    discount_amount: float = 0.0
    profit: float = 0.0
    payment_type: str = 'cash'
    payment_account_id: str | None = None
    promotion_discount_percent: float = 0.0
    promotion_rule_id: str | None = None
    customer_purchase_number: int = 0
    check_number: str = ''
    check_due_date: str = ''

@dataclass(frozen=True)
class Expense:
    id: str
    title: str
    amount: float
    date: str
    account_id: str | None = None
    payment_type: str = 'cash'
    check_number: str = ''
    check_due_date: str = ''
    person_name: str = ''

@dataclass(frozen=True)
class Account:
    id: str
    kind: str
    created_date: str
    owner_name: str = ''
    opening_balance: float = 0.0
    account_number: str = ''
    card_number: str = ''
    iban: str = ''
    description: str = ''
    credit_type: str = ''
    name: str = ''


def account_label(account):
    kind_label = {
        'cash': 'نقدی',
        'bank': 'بانکی',
        'check': 'چکی',
        'credit': 'نسیه' if not account.credit_type else 'اعتباری',
    }.get(account.kind, account.kind)
    if account.kind == 'credit' and account.credit_type:
        credit_label = {
            'check': 'چک',
            'credit': 'نسیه',
        }.get(account.credit_type, account.credit_type)
        kind_label = f'{kind_label} ({credit_label})'
    owner = account.owner_name.strip() or 'حساب'
    return f'{owner} · {kind_label}'


@dataclass(frozen=True)
class CapitalEntry:
    id: str
    date: str
    account_id: str
    account_name: str
    direction: str
    amount: float
    entry_type: str
    person: str = ''
    description: str = ''
    reference_id: str = ''

@dataclass(frozen=True)
class PromotionRule:
    id: str
    purchase_count: int
    discount_percent: float
    minimum_amount: float = 0.0
    condition_type: str = 'count'

@dataclass(frozen=True)
class InventoryMovement:
    id: str
    product_id: str
    kind: str
    qty: float
    date: str
    description: str = ''
    unit_cost: float = 0.0

@dataclass(frozen=True)
class ProductPurchase:
    id: str
    product_id: str
    product_name: str
    qty: float
    unit_cost: float
    date: str
    payment_type: str
    account_id: str | None = None
    person_name: str = ''
    check_number: str = ''
    check_due_date: str = ''

@dataclass(frozen=True)
class Debt:
    id: str
    direction: str
    source_type: str
    source_id: str
    person_name: str
    description: str
    amount: float
    payment_type: str
    date: str
    check_number: str = ''
    check_due_date: str = ''

@dataclass(frozen=True)
class DebtPayment:
    id: str
    debt_id: str
    date: str
    amount: float
    account_id: str
    description: str = ''

def invoice_key(sale):
    return sale.invoice_id or sale.id

def record_to_dict(record):
    return asdict(record)