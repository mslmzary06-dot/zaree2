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

@dataclass(frozen=True)
class Customer:
    id: str
    sub_id: int
    name: str
    phone: str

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

@dataclass(frozen=True)
class Expense:
    id: str
    title: str
    amount: float
    date: str

def invoice_key(sale):
    return sale.invoice_id or sale.id

def record_to_dict(record):
    return asdict(record)