"""Shared shop state and business actions."""

import logging
import uuid
from dataclasses import asdict
from datetime import date
from urllib.parse import quote
import flet as ft
from models import (
    Account,
    CapitalEntry,
    Category,
    Customer,
    Expense,
    InventoryMovement,
    Product,
    PromotionRule,
    Sale,
    invoice_key,
)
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
        self.accounts = []
        self.capital_entries = []
        self.promotion_rules = []
        self.inventory_movements = []
        self.invoice_message = ''
        self.advertisement_text = ''
        self.advertisement_product_ids = []

    async def load(self):
        try:
            data = await self._storage.load()
            self.categories = [Category(**x) for x in data.get('categories', [])]
            self.products = [Product(**x) for x in data.get('products', [])]
            self.sales = [Sale(**x) for x in data.get('sales', [])]
            self.customers = self._load_customers(
                data.get('customers', []), self.sales
            )
            self.expenses = [Expense(**x) for x in data.get('expenses', [])]
            self.accounts = [Account(**x) for x in data.get('accounts', [])]
            self.capital_entries = [
                CapitalEntry(**x) for x in data.get('capital_entries', [])
            ]
            self.promotion_rules = [
                PromotionRule(**x) for x in data.get('promotion_rules', [])
            ]
            self.inventory_movements = [
                InventoryMovement(**x) for x in data.get('inventory_movements', [])
            ]
            self.invoice_message = data.get('invoice_message', '')
            self.advertisement_text = data.get('advertisement_text', '')
            self.advertisement_product_ids = data.get(
                'advertisement_product_ids', []
            )
            self.status = 'ready'
        except Exception:
            log.exception('Could not load shop data')
            self.status = 'error'

    @staticmethod
    def _load_customers(records, sales):
        counts = {}
        for sale in sales:
            counts.setdefault(sale.customer_id, set()).add(invoice_key(sale))
        customers = []
        for record in records:
            data = dict(record)
            data.setdefault(
                'promotion_count',
                len(counts.get(data.get('id'), set())),
            )
            customers.append(Customer(**data))
        return customers

    async def _save(self):
        await self._storage.save({
            'categories': [asdict(x) for x in self.categories],
            'products': [asdict(x) for x in self.products],
            'customers': [asdict(x) for x in self.customers],
            'sales': [asdict(x) for x in self.sales],
            'expenses': [asdict(x) for x in self.expenses],
            'accounts': [asdict(x) for x in self.accounts],
            'capital_entries': [asdict(x) for x in self.capital_entries],
            'promotion_rules': [asdict(x) for x in self.promotion_rules],
            'inventory_movements': [asdict(x) for x in self.inventory_movements],
            'inventory_movements': [asdict(x) for x in self.inventory_movements],
            'invoice_message': self.invoice_message,
            'advertisement_text': self.advertisement_text,
            'advertisement_product_ids': self.advertisement_product_ids,
        })

    def export_data(self):
        return {
            'format': 'zarei-shop-backup',
            'version': 1,
            'data': {
                'categories': [asdict(x) for x in self.categories],
                'products': [asdict(x) for x in self.products],
                'customers': [asdict(x) for x in self.customers],
                'sales': [asdict(x) for x in self.sales],
                'expenses': [asdict(x) for x in self.expenses],
                'accounts': [asdict(x) for x in self.accounts],
                'capital_entries': [asdict(x) for x in self.capital_entries],
                'promotion_rules': [asdict(x) for x in self.promotion_rules],
                'invoice_message': self.invoice_message,
                'advertisement_text': self.advertisement_text,
                'advertisement_product_ids': self.advertisement_product_ids,
            },
        }

    async def import_data(self, backup):
        if backup.get('format') != 'zarei-shop-backup' or not isinstance(
            backup.get('data'), dict
        ):
            raise ValueError('فایل انتخاب‌شده پشتیبان معتبر فروشگاه نیست')
        data = backup['data']
        categories = [Category(**x) for x in data.get('categories', [])]
        products = [Product(**x) for x in data.get('products', [])]
        sales = [Sale(**x) for x in data.get('sales', [])]
        customers = self._load_customers(data.get('customers', []), sales)
        expenses = [Expense(**x) for x in data.get('expenses', [])]
        accounts = [Account(**x) for x in data.get('accounts', [])]
        capital_entries = [
            CapitalEntry(**x) for x in data.get('capital_entries', [])
        ]
        promotion_rules = [
            PromotionRule(**x) for x in data.get('promotion_rules', [])
        ]
        inventory_movements = [
            InventoryMovement(**x) for x in data.get('inventory_movements', [])
        ]

        previous_data = self.export_data()['data']
        self.categories = categories
        self.products = products
        self.customers = customers
        self.sales = sales
        self.expenses = expenses
        self.accounts = accounts
        self.capital_entries = capital_entries
        self.promotion_rules = promotion_rules
        self.inventory_movements = inventory_movements
        self.invoice_message = data.get('invoice_message', '')
        self.advertisement_text = data.get('advertisement_text', '')
        self.advertisement_product_ids = data.get('advertisement_product_ids', [])
        try:
            await self._save()
        except Exception:
            self.categories = [Category(**x) for x in previous_data['categories']]
            self.products = [Product(**x) for x in previous_data['products']]
            self.customers = [Customer(**x) for x in previous_data['customers']]
            self.sales = [Sale(**x) for x in previous_data['sales']]
            self.expenses = [Expense(**x) for x in previous_data['expenses']]
            self.accounts = [Account(**x) for x in previous_data['accounts']]
            self.capital_entries = [
                CapitalEntry(**x) for x in previous_data['capital_entries']
            ]
            self.promotion_rules = [
                PromotionRule(**x) for x in previous_data['promotion_rules']
            ]
            self.inventory_movements = [
                InventoryMovement(**x) for x in previous_data.get('inventory_movements', [])
            ]
            self.invoice_message = previous_data['invoice_message']
            self.advertisement_text = previous_data['advertisement_text']
            self.advertisement_product_ids = previous_data[
                'advertisement_product_ids'
            ]
            raise

    def account_balance(self, account_id):
        account = next((x for x in self.accounts if x.id == account_id), None)
        if account is None:
            return 0.0
        balance = account.opening_balance
        for entry in self.capital_entries:
            if entry.account_id == account_id:
                balance += entry.amount if entry.direction == 'in' else -entry.amount
        return balance

    def total_account_balances(self):
        return sum(
            self.account_balance(account.id)
            for account in self.accounts
        )

    def receivable_credit(self):
        return sum(
            sale.total for sale in self.sales
            if getattr(sale, 'payment_type', 'cash') == 'credit'
        )

    def receivable_checks(self):
        return sum(
            sale.total for sale in self.sales
            if getattr(sale, 'payment_type', 'cash') == 'check'
        )

    def payable_credit(self):
        return sum(
            product.qty * product.buy_price
            for product in self.products
            if getattr(product, 'purchase_payment_type', 'cash') == 'credit'
        )

    def payable_checks(self):
        return sum(
            product.qty * product.buy_price
            for product in self.products
            if getattr(product, 'purchase_payment_type', 'cash') == 'check'
        )

    def upcoming_checks(self, days=1):
        today = date.today()
        limit = today.fromordinal(today.toordinal() + days)
        result = []
        for sale in self.sales:
            if getattr(sale, 'payment_type', 'cash') == 'check':
                due = getattr(sale, 'check_due_date', '')
                if due:
                    try:
                        due_date = date.fromisoformat(due)
                        if today <= due_date <= limit:
                            result.append(sale)
                    except ValueError:
                        pass
        for product in self.products:
            if getattr(product, 'purchase_payment_type', 'cash') == 'check':
                due = getattr(product, 'purchase_check_due_date', '')
                if due:
                    try:
                        due_date = date.fromisoformat(due)
                        if today <= due_date <= limit:
                            result.append(product)
                    except ValueError:
                        pass
        return result

    def total_inventory_value(self):
        return sum(product.qty * product.buy_price for product in self.products)

    def total_capital(self):
        return self.total_account_balances() + self.total_inventory_value()

    def eligible_promotion(self, customer_id, invoice_total=0.0):
        customer = next((x for x in self.customers if x.id == customer_id), None)
        if customer is None or getattr(customer, 'promotion_disabled', False):
            return None
        eligible = []
        for rule in self.promotion_rules:
            condition_type = getattr(rule, 'condition_type', 'count')
            count_ok = (
                condition_type in {'count', 'both'}
                and customer.promotion_count >= rule.purchase_count
            )
            amount_ok = (
                condition_type in {'amount', 'both'}
                and float(invoice_total) >= getattr(rule, 'minimum_amount', 0.0)
            )
            if (
                (condition_type == 'count' and count_ok)
                or (condition_type == 'amount' and amount_ok)
                or (condition_type == 'both' and count_ok and amount_ok)
            ):
                eligible.append(rule)
        return max(eligible, key=lambda x: x.discount_percent, default=None)

    def _account_by_id(self, account_id):
        return next((x for x in self.accounts if x.id == account_id), None)

    def _append_entry(
        self, account_id, direction, amount, entry_type, entry_date,
        person='', description='', reference_id=''
    ):
        account = self._account_by_id(account_id)
        if account is None:
            raise ValueError('حساب انتخاب‌شده پیدا نشد')
        self.capital_entries = [
            *self.capital_entries,
            CapitalEntry(
                uuid.uuid4().hex,
                entry_date,
                account.id,
                account.owner_name or account.kind,
                direction,
                float(amount),
                entry_type,
                person,
                description,
                reference_id,
            ),
        ]

    def _remove_reference_entries(self, entry_type, reference_id):
        self.capital_entries = [
            entry
            for entry in self.capital_entries
            if not (
                entry.entry_type == entry_type
                and entry.reference_id == reference_id
            )
        ]

    def _check_funds(self, account_id, amount):
        if not account_id:
            return
        if self.account_balance(account_id) < amount:
            raise ValueError('موجودی حساب برای این پرداخت کافی نیست')

    def _balance_after_replacing_entries(self, account_id, entry_type, reference_id):
        balance = self.account_balance(account_id)
        for entry in self.capital_entries:
            if (
                entry.account_id == account_id
                and entry.entry_type == entry_type
                and entry.reference_id == reference_id
            ):
                balance -= entry.amount if entry.direction == 'in' else -entry.amount
        return balance

    def _record_outflow(
        self, account_id, amount, entry_type, entry_date,
        description='', reference_id=''
    ):
        if not account_id:
            return
        self._check_funds(account_id, amount)
        self._append_entry(
            account_id,
            'out',
            amount,
            entry_type,
            entry_date,
            description=description,
            reference_id=reference_id,
        )

    def _record_inflow(
        self, account_id, amount, entry_type, entry_date,
        description='', reference_id=''
    ):
        if not account_id:
            return
        self._append_entry(
            account_id,
            'in',
            amount,
            entry_type,
            entry_date,
            description=description,
            reference_id=reference_id,
        )

    async def save_account(
        self, kind, created_date, owner_name='', opening_balance=0.0,
        account_number='', card_number='', iban='', description='',
        credit_type='', record_id=None
    ):
        if kind not in {'cash', 'bank', 'check', 'credit'}:
            raise ValueError('نوع حساب معتبر نیست')
        if opening_balance < 0:
            raise ValueError('موجودی اولیه نمی‌تواند منفی باشد')
        if record_id:
            old = self._account_by_id(record_id)
            if old is None:
                raise ValueError('حساب موردنظر پیدا نشد')
            self.accounts = [
                Account(
                    old.id, kind, created_date, owner_name,
                    opening_balance, account_number, card_number, iban,
                    description, credit_type
                )
                if account.id == record_id else account
                for account in self.accounts
            ]
        else:
            self.accounts = [
                *self.accounts,
                Account(
                    uuid.uuid4().hex, kind, created_date, owner_name,
                    opening_balance, account_number, card_number, iban,
                    description, credit_type
                ),
            ]
        await self._save()

    async def delete_account(self, account_id):
        if self.account_balance(account_id) != 0:
            raise ValueError('برای حذف حساب ابتدا موجودی آن را به صفر برسانید')
        self.accounts = [x for x in self.accounts if x.id != account_id]
        await self._save()

    async def save_capital_entry(
        self, account_id, direction, amount, entry_date, person='',
        description='', record_id=None
    ):
        if direction not in {'in', 'out'}:
            raise ValueError('نوع گردش حساب معتبر نیست')
        if amount <= 0:
            raise ValueError('مبلغ باید بیشتر از صفر باشد')
        if self._account_by_id(account_id) is None:
            raise ValueError('ابتدا یک حساب معتبر انتخاب کنید')
        old = next(
            (x for x in self.capital_entries if x.id == record_id), None
        ) if record_id else None
        if old and direction == 'out':
            balance = self.account_balance(account_id)
            if old.account_id == account_id:
                balance -= old.amount if old.direction == 'in' else -old.amount
            if balance < amount:
                raise ValueError('موجودی حساب برای این برداشت کافی نیست')
        if old:
            self.capital_entries = [
                x for x in self.capital_entries if x.id != record_id
            ]
        if direction == 'out':
            self._check_funds(account_id, amount)
        self._append_entry(
            account_id,
            direction,
            amount,
            'manual',
            entry_date,
            person,
            description,
            record_id or uuid.uuid4().hex,
        )
        await self._save()

    async def delete_capital_entry(self, entry_id):
        entry = next((x for x in self.capital_entries if x.id == entry_id), None)
        if entry and entry.entry_type == 'manual':
            self.capital_entries = [
                x for x in self.capital_entries if x.id != entry_id
            ]
            await self._save()

    async def save_promotion_rule(
        self, purchase_count, discount_percent, record_id=None,
        minimum_amount=0.0, condition_type='count'
    ):
        if condition_type in {'count', 'both'} and purchase_count < 1:
            raise ValueError('تعداد خرید باید حداقل یک باشد')
        if condition_type in {'amount', 'both'} and minimum_amount < 0:
            raise ValueError('حداقل مبلغ نمی‌تواند منفی باشد')
        if condition_type not in {'count', 'amount', 'both'}:
            raise ValueError('نوع شرط قانون معتبر نیست')
        if discount_percent <= 0 or discount_percent > 100:
            raise ValueError('درصد تخفیف باید بین ۰ تا ۱۰۰ باشد')
        rule = PromotionRule(
            record_id or uuid.uuid4().hex,
            int(purchase_count),
            float(discount_percent),
            float(minimum_amount),
            condition_type,
        )
        if record_id:
            self.promotion_rules = [
                rule if x.id == record_id else x for x in self.promotion_rules
            ]
        else:
            self.promotion_rules = [*self.promotion_rules, rule]
        await self._save()

    async def delete_promotion_rule(self, rule_id):
        self.promotion_rules = [x for x in self.promotion_rules if x.id != rule_id]
        await self._save()

    async def save_invoice_message(self, message):
        self.invoice_message = message.strip()
        await self._save()

    async def save_advertisement(self, text, product_ids):
        self.advertisement_text = text
        self.advertisement_product_ids = list(product_ids)
        await self._save()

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

    async def save_product(
        self, name, category_id, unit, qty, buy_price, profit_percent=0.0,
        record_id=None, purchase_account_id=None,
        purchase_payment_type='cash', purchase_check_number='',
        purchase_check_due_date=''
    ):
        name = name.strip()
        unit = unit.strip() or 'عدد'
        if not name or not category_id:
            raise ValueError('نام کالا و دسته‌بندی را انتخاب کنید')
        if qty < 0 or buy_price < 0 or profit_percent < 0:
            raise ValueError('مقدار، قیمت و درصد سود نمی‌توانند منفی باشند')
        
        suggested = buy_price * (1 + profit_percent / 100.0)
        existing = next(
            (x for x in self.products if x.id == record_id), None
        ) if record_id else None
        item_id = record_id or uuid.uuid4().hex
        selected_account_id = (
            purchase_account_id
            or (existing.purchase_account_id if existing else None)
        )
        if existing and qty > existing.qty:
            purchase_total = (qty - existing.qty) * buy_price
        elif not existing:
            purchase_total = qty * buy_price
        else:
            purchase_total = 0.0
        if purchase_total and purchase_payment_type not in {'cash','bank','check','credit'}:
            raise ValueError('روش پرداخت خرید معتبر نیست')
        if purchase_total and purchase_payment_type in {'cash','bank','check','credit'} and not selected_account_id:
            raise ValueError('حساب پرداخت‌کنندهٔ خرید کالا را انتخاب کنید')
        selected_account = self._account_by_id(selected_account_id)
        if purchase_total and selected_account_id and selected_account is None:
            raise ValueError('حساب پرداخت‌کنندهٔ خرید کالا پیدا نشد')
        if purchase_total and purchase_payment_type in {'cash','bank'} and selected_account.kind not in {'cash','bank'}:
            raise ValueError('برای پرداخت نقدی یا بانکی حساب معتبر انتخاب کنید')
        if purchase_total and purchase_payment_type in {'check','credit'} and selected_account.kind != 'credit':
            raise ValueError('برای خرید چکی یا نسیه حساب اعتباری انتخاب کنید')
        if purchase_total and purchase_payment_type == 'check' and (
            not purchase_check_number or not purchase_check_due_date
        ):
            raise ValueError('شماره و تاریخ سررسید چک را وارد کنید')
        if purchase_total and purchase_payment_type in {'cash','bank'} and selected_account_id:
            self._check_funds(selected_account_id, purchase_total)
        item = Product(
            item_id, name, category_id, unit, qty, buy_price,
            profit_percent, suggested, selected_account_id,
            purchase_payment_type, purchase_check_number,
            purchase_check_due_date
        )
        if record_id:
            self.products = [item if x.id == record_id else x for x in self.products]
        else:
            self.products = [*self.products, item]
        if purchase_total and selected_account_id and purchase_payment_type in {'cash','bank'}:
            self._record_outflow(
                selected_account_id,
                purchase_total,
                'product_purchase',
                date.today().isoformat(),
                description=f'خرید کالا: {name}',
                reference_id=item_id,
            )
        await self._save()

    async def delete_product(self, record_id):
        product = next((x for x in self.products if x.id == record_id), None)
        if product is None:
            return
        if product.qty > 0:
            raise ValueError('فقط کالایی که موجودی آن تمام شده است قابل حذف است')
        self.products = [x for x in self.products if x.id != record_id]
        await self._save()

    async def record_inventory_movement(
        self, product_id, kind, qty, movement_date=None, description=''
    ):
        if kind not in {'sale', 'waste', 'shortage', 'adjustment'}:
            raise ValueError('نوع گردش موجودی معتبر نیست')
        if qty <= 0:
            raise ValueError('مقدار باید بیشتر از صفر باشد')
        product = next((x for x in self.products if x.id == product_id), None)
        if product is None:
            raise ValueError('کالا پیدا نشد')
        if kind in {'waste', 'shortage', 'adjustment'} and qty > product.qty:
            raise ValueError('مقدار ثبت‌شده از موجودی فعلی بیشتر است')
        movement = InventoryMovement(
            uuid.uuid4().hex,
            product_id,
            kind,
            float(qty),
            movement_date or date.today().isoformat(),
            description.strip(),
        )
        self.inventory_movements = [*self.inventory_movements, movement]
        if kind in {'waste', 'shortage', 'adjustment'}:
            self.products = [
                Product(
                    x.id, x.name, x.category_id, x.unit,
                    x.qty - qty,
                    x.buy_price, x.profit_percent, x.suggested_price,
                    x.purchase_account_id,
                    getattr(x, 'purchase_payment_type', 'cash'),
                    getattr(x, 'purchase_check_number', ''),
                    getattr(x, 'purchase_check_due_date', ''),
                )
                if x.id == product_id else x
                for x in self.products
            ]
        await self._save()

    def product_stats(self, product_id):
        sales_qty = sum(
            s.qty for s in self.sales if s.product_id == product_id
        )
        waste_qty = sum(
            m.qty for m in self.inventory_movements
            if m.product_id == product_id and m.kind == 'waste'
        )
        shortage_qty = sum(
            m.qty for m in self.inventory_movements
            if m.product_id == product_id and m.kind == 'shortage'
        )
        sales = [s for s in self.sales if s.product_id == product_id]
        revenue = sum(s.total for s in sales)
        profit = sum(getattr(s, 'profit', s.total - s.qty * s.buy_price) for s in sales)
        waste_cost = waste_qty * next(
            (p.buy_price for p in self.products if p.id == product_id), 0.0
        )
        shortage_cost = shortage_qty * next(
            (p.buy_price for p in self.products if p.id == product_id), 0.0
        )
        product = next((p for p in self.products if p.id == product_id), None)
        return {
            'sold_qty': sales_qty,
            'waste_qty': waste_qty,
            'shortage_qty': shortage_qty,
            'revenue': revenue,
            'profit': profit,
            'waste_cost': waste_cost,
            'shortage_cost': shortage_cost,
            'remaining_qty': product.qty if product else 0.0,
        }

    async def save_customer(
        self, sub_id, name, phone, record_id=None,
        promotion_disabled=False
    ):
        name, phone = name.strip(), phone.strip()
        if not name or not phone:
            raise ValueError('نام و شمارهٔ موبایل را وارد کنید')
        if any((((x.sub_id == sub_id or x.phone == phone) and x.id != record_id) for x in self.customers)):
            raise ValueError('شمارهٔ اشتراک یا موبایل تکراری است')
        existing = next(
            (x for x in self.customers if x.id == record_id), None
        ) if record_id else None
        item = Customer(
            (record_id or uuid.uuid4().hex),
            sub_id,
            name,
            phone,
            getattr(existing, 'promotion_count', 0) if existing else 0,
            bool(promotion_disabled),
        )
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

    def _build_invoice_sales(
        self, customer, items, invoice_id, products_map,
        payment_type='cash', payment_account_id=None,
        promotion_discount_percent=0.0, promotion_rule_id=None,
        customer_purchase_number=0, invoice_date=None,
        check_number='', check_due_date=''
    ):
        requested = {}
        prepared = []
        for line in items:
            product = products_map.get(line['product_id'])
            if not product:
                raise ValueError('یکی از کالاهای انتخاب‌شده دیگر موجود نیست')
            qty = float(line['qty'])
            price = float(line['sell_price'])
            manual_disc = float(line.get('discount_percent', 0) or 0)
            disc = min(100.0, manual_disc + promotion_discount_percent)
            if qty <= 0 or price < 0 or disc < 0 or disc > 100:
                raise ValueError('مقدار باید بیشتر از صفر و درصد تخفیف بین ۰ تا ۱۰۰ باشد')
            requested[product.id] = requested.get(product.id, 0) + qty
            prepared.append((product, qty, price, disc))

        for pid, qty in requested.items():
            product = products_map[pid]
            if qty > product.qty:
                raise ValueError(f"موجودی {product.name} کافی نیست؛ موجودی فعلی: {product.qty:g} {product.unit}")

        created = []
        invoice_date = invoice_date or date.today().isoformat()
        for product, qty, price, disc in prepared:
            gross = qty * price
            disc_amount = gross * (disc / 100.0)
            net_total = gross - disc_amount
            profit = net_total - (qty * product.buy_price)
            created.append(
                Sale(
                    uuid.uuid4().hex, product.id, customer.id, product.name, customer.name,
                    qty, product.unit, price, net_total, invoice_date, invoice_id,
                    product.buy_price, disc, disc_amount, profit,
                    payment_type, payment_account_id, promotion_discount_percent,
                    promotion_rule_id, customer_purchase_number,
                    check_number, check_due_date
                )
            )
        return created, requested

    async def record_invoice(
        self, customer_id, items, invoice_id, payment_type='cash',
        payment_account_id=None, promotion_rule_id=None,
        check_number='', check_due_date=''
    ):
        customer = next((x for x in self.customers if x.id == customer_id), None)
        if not customer:
            raise ValueError('مشتری را انتخاب کنید')
        if not items:
            raise ValueError('حداقل یک قلم به فاکتور اضافه کنید')

        if payment_type not in {'cash', 'bank', 'check', 'credit'}:
            raise ValueError('روش پرداخت معتبر نیست')
        payable_accounts = [
            account for account in self.accounts if account.kind != 'credit'
        ]
        if payment_type in {'cash', 'bank'} and payable_accounts and not payment_account_id:
            raise ValueError('حساب دریافت وجه را انتخاب کنید')
        if payment_type == 'check' and (not check_number or not check_due_date):
            raise ValueError('شماره و تاریخ سررسید چک را وارد کنید')
        rule = next(
            (x for x in self.promotion_rules if x.id == promotion_rule_id), None
        ) if promotion_rule_id else None
        if rule and (
            customer.promotion_count < rule.purchase_count
            or rule not in self.promotion_rules
        ):
            raise ValueError('شرایط این تخفیف دیگر برقرار نیست')
        promotion_discount = rule.discount_percent if rule else 0.0
        customer_purchase_number = len({
            invoice_key(sale)
            for sale in self.sales
            if sale.customer_id == customer_id
        }) + 1
        products_map = {x.id: x for x in self.products}
        created, requested = self._build_invoice_sales(
            customer,
            items,
            invoice_id,
            products_map,
            payment_type,
            payment_account_id,
            promotion_discount,
            rule.id if rule else None,
            customer_purchase_number,
            None,
            check_number,
            check_due_date,
        )
        total = sum(x.total for x in created)
        if payment_type in {'cash', 'bank'} and payment_account_id:
            account = self._account_by_id(payment_account_id)
            if account is None or account.kind not in {'cash', 'bank'}:
                raise ValueError('حساب دریافت وجه پیدا نشد')
        self.products = [
            Product(x.id, x.name, x.category_id, x.unit, (x.qty - requested.get(x.id, 0)), x.buy_price, x.profit_percent, x.suggested_price, x.purchase_account_id)
            for x in self.products
        ]
        self.sales = [*created, *self.sales]
        self.customers = [
            Customer(
                x.id, x.sub_id, x.name, x.phone,
                0 if x.id == customer_id and rule else (
                    x.promotion_count + 1
                    if x.id == customer_id else x.promotion_count
                )
            )
            for x in self.customers
        ]
        if payment_type in {'cash', 'bank'} and payment_account_id:
            self._record_inflow(
                payment_account_id,
                total,
                'sale',
                date.today().isoformat(),
                description=f'فروش به {customer.name}',
                reference_id=invoice_id,
            )
        await self._save()

    async def update_invoice(
        self, invoice_id, customer_id, items,
        payment_type=None, payment_account_id=None,
        check_number=None, check_due_date=None
    ):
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
                Product(x.id, x.name, x.category_id, x.unit, restored_qty, x.buy_price, x.profit_percent, x.suggested_price, x.purchase_account_id)
            )
        old_payment = old_lines[0] if old_lines else None
        payment_type = payment_type or getattr(old_payment, 'payment_type', 'cash')
        payment_account_id = (
            payment_account_id
            if payment_account_id is not None
            else getattr(old_payment, 'payment_account_id', None)
        )
        promotion_discount = (
            getattr(old_payment, 'promotion_discount_percent', 0.0) or 0.0
        )
        promotion_rule_id = getattr(old_payment, 'promotion_rule_id', None)
        customer_purchase_number = getattr(
            old_payment, 'customer_purchase_number', 0
        )
        check_number = (
            check_number
            if check_number is not None
            else getattr(old_payment, 'check_number', '')
        )
        check_due_date = (
            check_due_date
            if check_due_date is not None
            else getattr(old_payment, 'check_due_date', '')
        )
        original_invoice_date = getattr(old_payment, 'date', date.today().isoformat())
        products_map = {x.id: x for x in base_products}
        created, requested = self._build_invoice_sales(
            customer,
            items,
            invoice_id,
            products_map,
            payment_type,
            payment_account_id,
            promotion_discount,
            promotion_rule_id,
            customer_purchase_number,
            original_invoice_date,
            check_number,
            check_due_date,
        )
        if payment_type not in {'cash', 'bank', 'check', 'credit'}:
            raise ValueError('روش پرداخت معتبر نیست')
        if payment_type == 'check' and (not check_number or not check_due_date):
            raise ValueError('شماره و تاریخ سررسید چک را وارد کنید')
        if (
            payment_type in {'cash', 'bank'}
            and any(account.kind != 'credit' for account in self.accounts)
            and not payment_account_id
        ):
            raise ValueError('حساب دریافت وجه را انتخاب کنید')
        if payment_type in {'cash', 'bank'} and payment_account_id:
            account = self._account_by_id(payment_account_id)
            if account is None or account.kind not in {'cash', 'bank'}:
                raise ValueError('حساب دریافت وجه پیدا نشد')
        self._remove_reference_entries('sale', invoice_id)
        total = sum(x.total for x in created)

        self.products = [
            Product(x.id, x.name, x.category_id, x.unit, (x.qty - requested.get(x.id, 0)), x.buy_price, x.profit_percent, x.suggested_price, x.purchase_account_id)
            for x in base_products
        ]
        remaining_sales = [x for x in self.sales if invoice_key(x) != invoice_id]
        self.sales = [*created, *remaining_sales]
        if payment_type in {'cash', 'bank'} and payment_account_id:
            self._record_inflow(
                payment_account_id,
                total,
                'sale',
                created[0].date,
                description=f'فروش به {customer.name}',
                reference_id=invoice_id,
            )
        await self._save()

    async def share_invoice_text(self, text):
        await ft.Share().share_text(text, title='فاکتور فروشگاه زارعی', subject='فاکتور فروش')

    async def share_text(self, text, title):
        await ft.Share().share_text(text, title=title, subject=title)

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
            Product(x.id, x.name, x.category_id, x.unit, (x.qty + returned.get(x.id, 0)), x.buy_price, x.profit_percent, x.suggested_price, x.purchase_account_id)
            for x in self.products
        ]
        self._remove_reference_entries('sale', invoice_id)
        first = removed[0]
        customer_id = first.customer_id
        promotion_rule = next(
            (
                rule for rule in self.promotion_rules
                if rule.id == getattr(first, 'promotion_rule_id', None)
            ),
            None,
        )
        restored_counter = (
            promotion_rule.purchase_count
            if promotion_rule
            else 1
            if getattr(first, 'promotion_discount_percent', 0)
            else -1
        )
        self.customers = [
            Customer(
                x.id, x.sub_id, x.name, x.phone,
                max(0, restored_counter)
                if x.id == customer_id and promotion_rule
                else max(0, x.promotion_count + restored_counter)
                if x.id == customer_id else x.promotion_count
            )
            for x in self.customers
        ]
        self.sales = [x for x in self.sales if invoice_key(x) != invoice_id]
        await self._save()

    async def save_expense(
        self, title, amount, expense_date, record_id=None, account_id=None
    ):
        title = title.strip()
        if not title:
            raise ValueError('عنوان هزینه را وارد کنید')
        if amount <= 0:
            raise ValueError('مبلغ هزینه باید بیشتر از صفر باشد')
        if any(account.kind != 'credit' for account in self.accounts) and not account_id:
            raise ValueError('حساب پرداخت‌کننده را انتخاب کنید')
        old = next(
            (x for x in self.expenses if x.id == record_id), None
        ) if record_id else None
        if account_id:
            account = self._account_by_id(account_id)
            if account is None or account.kind == 'credit':
                raise ValueError('برای پرداخت هزینه حساب نقدی یا بانکی انتخاب کنید')
            available = self._balance_after_replacing_entries(
                account_id, 'expense', record_id
            ) if record_id else self.account_balance(account_id)
            if available < amount:
                raise ValueError('موجودی حساب برای پرداخت این هزینه کافی نیست')
        if old:
            self._remove_reference_entries('expense', record_id)
        if account_id:
            self._check_funds(account_id, amount)
        item = Expense(
            (record_id or uuid.uuid4().hex),
            title,
            amount,
            expense_date,
            account_id if account_id is not None else (
                old.account_id if old else None
            ),
        )
        if record_id:
            self.expenses = [item if x.id == record_id else x for x in self.expenses]
        else:
            self.expenses = [*self.expenses, item]
        if item.account_id:
            self._record_outflow(
                item.account_id,
                amount,
                'expense',
                expense_date,
                description=title,
                reference_id=item.id,
            )
        await self._save()

    async def delete_expense(self, record_id):
        self._remove_reference_entries('expense', record_id)
        self.expenses = [x for x in self.expenses if x.id != record_id]
        await self._save()