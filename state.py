"""Shared shop state and business actions."""

import logging
import uuid
from dataclasses import asdict
from datetime import date
from urllib.parse import quote
import flet as ft
from models import Category, Customer, Product, Sale, Expense, invoice_key
from storage import Storage

log = logging.getLogger(f"app.{__name__}")
StateContext = ft.create_context(None)

@ft.observable
class AppState:
    def __init__(self, storage):
        self._storage = storage
        self.status = 'loading'
        self.categories = []
        self.products = []
        self.customers = []
        self.sales = []
        self.expenses = []

    async def load(self):
        try:
            data = await self._storage.load()
            self.categories = [Category(**x) for x in data.get('categories', [])]
            self.products = [Product(**x) for x in data.get('products', [])]
            self.customers = [Customer(**x) for x in data.get('customers', [])]
            self.sales = [Sale(**x) for x in data.get('sales', [])]
            self.expenses = [Expense(**x) for x in data.get('expenses', [])]
            self.status = 'ready'
        except Exception:
            log.exception('Could not load shop data')
            self.status = 'error'

    async def _save(self):
        await self._storage.save({
            'categories': [asdict(x) for x in self.categories],
            'products': [asdict(x) for x in self.products],
            'customers': [asdict(x) for x in self.customers],
            'sales': [asdict(x) for x in self.sales],
            'expenses': [asdict(x) for x in self.expenses]
        })

    async def save_category(self, name, record_id=None):
        name = name.strip()
        if not name:
            raise ValueError('نام دسته را وارد کنید')
        if any(((x.name.casefold() == name.casefold() and x.id != record_id) for x in self.categories)):
            raise ValueError('این دسته از قبل ثبت شده است')
        if record_id:
            self.categories = [Category(x.id, name) if x.id == record_id else x for x in self.categories]
        else:
            self.categories = [*self.categories, Category(uuid.uuid4().hex, name)]
        await self._save()

    async def delete_category(self, record_id):
        if any((x.category_id == record_id for x in self.products)):
            raise ValueError('ابتدا کالاهای این دسته را به دستهٔ دیگری منتقل کنید')
        self.categories = [x for x in self.categories if x.id != record_id]
        await self._save()

    async def save_product(self, name, category_id, unit, qty, buy_price, profit_percent=0.0, record_id=None):
        name = name.strip()
        unit = unit.strip() or 'عدد'
        if not name or not category_id:
            raise ValueError('نام کالا و دسته‌بندی را انتخاب کنید')
        if qty < 0 or buy_price < 0 or profit_percent < 0:
            raise ValueError('مقدار، قیمت و درصد سود نمی‌توانند منفی باشند')
        
        suggested = buy_price * (1 + profit_percent / 100.0)
        item = Product(
            (record_id or uuid.uuid4().hex), name, category_id, unit, qty, buy_price,
            profit_percent, suggested
        )
        if record_id:
            self.products = [item if x.id == record_id else x for x in self.products]
        else:
            self.products = [*self.products, item]
        await self._save()

    async def delete_product(self, record_id):
        product = next((x for x in self.products if x.id == record_id), None)
        if product is None:
            return
        if product.qty > 0:
            raise ValueError('فقط کالایی که موجودی آن تمام شده است قابل حذف است')
        self.products = [x for x in self.products if x.id != record_id]
        await self._save()

    async def save_customer(self, sub_id, name, phone, record_id=None):
        name, phone = name.strip(), phone.strip()
        if not name or not phone:
            raise ValueError('نام و شمارهٔ موبایل را وارد کنید')
        if any((((x.sub_id == sub_id or x.phone == phone) and x.id != record_id) for x in self.customers)):
            raise ValueError('شمارهٔ اشتراک یا موبایل تکراری است')
        item = Customer((record_id or uuid.uuid4().hex), sub_id, name, phone)
        if record_id:
            self.customers = [item if x.id == record_id else x for x in self.customers]
        else:
            self.customers = [*self.customers, item]
        await self._save()

    async def delete_customer(self, record_id):
        if any((x.customer_id == record_id for x in self.sales)):
            raise ValueError('این مشتری سابقهٔ خرید دارد و قابل حذف نیست')
        self.customers = [x for x in self.customers if x.id != record_id]
        await self._save()

    def _build_invoice_sales(self, customer, items, invoice_id, products_map):
        requested = {}
        prepared = []
        for line in items:
            product = products_map.get(line['product_id'])
            if not product:
                raise ValueError('یکی از کالاهای انتخاب‌شده دیگر موجود نیست')
            qty = float(line['qty'])
            price = float(line['sell_price'])
            disc = float(line.get('discount_percent', 0) or 0)
            if qty <= 0 or price < 0 or disc < 0 or disc > 100:
                raise ValueError('مقدار باید بیشتر از صفر و درصد تخفیف بین ۰ تا ۱۰۰ باشد')
            requested[product.id] = requested.get(product.id, 0) + qty
            prepared.append((product, qty, price, disc))

        for pid, qty in requested.items():
            product = products_map[pid]
            if qty > product.qty:
                raise ValueError(f"موجودی {product.name} کافی نیست؛ موجودی فعلی: {product.qty:g} {product.unit}")

        created = []
        today_str = date.today().isoformat()
        for product, qty, price, disc in prepared:
            gross = qty * price
            disc_amount = gross * (disc / 100.0)
            net_total = gross - disc_amount
            profit = net_total - (qty * product.buy_price)
            created.append(
                Sale(
                    uuid.uuid4().hex, product.id, customer.id, product.name, customer.name,
                    qty, product.unit, price, net_total, today_str, invoice_id,
                    product.buy_price, disc, disc_amount, profit
                )
            )
        return created, requested

    async def record_invoice(self, customer_id, items, invoice_id):
        customer = next((x for x in self.customers if x.id == customer_id), None)
        if not customer:
            raise ValueError('مشتری را انتخاب کنید')
        if not items:
            raise ValueError('حداقل یک قلم به فاکتور اضافه کنید')

        products_map = {x.id: x for x in self.products}
        created, requested = self._build_invoice_sales(customer, items, invoice_id, products_map)

        self.products = [
            Product(x.id, x.name, x.category_id, x.unit, (x.qty - requested.get(x.id, 0)), x.buy_price, x.profit_percent, x.suggested_price)
            for x in self.products
        ]
        self.sales = [*created, *self.sales]
        await self._save()

    async def update_invoice(self, invoice_id, customer_id, items):
        customer = next((x for x in self.customers if x.id == customer_id), None)
        if not customer:
            raise ValueError('مشتری را انتخاب کنید')
        if not items:
            raise ValueError('حداقل یک قلم به فاکتور اضافه کنید')

        old_lines = [x for x in self.sales if invoice_key(x) == invoice_id]
        returned = {}
        for sale in old_lines:
            returned[sale.product_id] = returned.get(sale.product_id, 0) + sale.qty

        # موجودی را با برگرداندن اقلام قبلی موقتاً محاسبه می‌کنیم
        base_products = []
        for x in self.products:
            restored_qty = x.qty + returned.get(x.id, 0)
            base_products.append(
                Product(x.id, x.name, x.category_id, x.unit, restored_qty, x.buy_price, x.profit_percent, x.suggested_price)
            )
        products_map = {x.id: x for x in base_products}
        created, requested = self._build_invoice_sales(customer, items, invoice_id, products_map)

        self.products = [
            Product(x.id, x.name, x.category_id, x.unit, (x.qty - requested.get(x.id, 0)), x.buy_price, x.profit_percent, x.suggested_price)
            for x in base_products
        ]
        remaining_sales = [x for x in self.sales if invoice_key(x) != invoice_id]
        self.sales = [*created, *remaining_sales]
        await self._save()

    async def share_invoice_text(self, text):
        await ft.Share().share_text(text, title='فاکتور فروشگاه زارعی', subject='فاکتور فروش')

    async def send_invoice_sms(self, phone, text):
        await ft.UrlLauncher().launch_url(f"sms:{phone}?body={quote(text)}")

    async def delete_invoice(self, invoice_id):
        removed = [x for x in self.sales if invoice_key(x) == invoice_id]
        if not removed:
            return
        returned = {}
        for sale in removed:
            returned[sale.product_id] = returned.get(sale.product_id, 0) + sale.qty
        self.products = [
            Product(x.id, x.name, x.category_id, x.unit, (x.qty + returned.get(x.id, 0)), x.buy_price, x.profit_percent, x.suggested_price)
            for x in self.products
        ]
        self.sales = [x for x in self.sales if invoice_key(x) != invoice_id]
        await self._save()

    async def save_expense(self, title, amount, expense_date, record_id=None):
        title = title.strip()
        if not title:
            raise ValueError('عنوان هزینه را وارد کنید')
        if amount <= 0:
            raise ValueError('مبلغ هزینه باید بیشتر از صفر باشد')
        item = Expense((record_id or uuid.uuid4().hex), title, amount, expense_date)
        if record_id:
            self.expenses = [item if x.id == record_id else x for x in self.expenses]
        else:
            self.expenses = [*self.expenses, item]
        await self._save()

    async def delete_expense(self, record_id):
        self.expenses = [x for x in self.expenses if x.id != record_id]
        await self._save()