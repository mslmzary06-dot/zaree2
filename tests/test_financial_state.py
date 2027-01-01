import unittest

from models import Account, Category, Customer, Product, Sale, account_label
from state import AppState


class MemoryStorage:
    def __init__(self):
        self.data = {}

    async def load(self):
        return self.data

    async def save(self, data):
        self.data = data


class FinancialStateTests(unittest.IsolatedAsyncioTestCase):
    async def test_total_capital_includes_account_kinds_and_remaining_inventory(self):
        app = AppState(MemoryStorage())
        app.accounts = [
            Account('cash', 'cash', '2026-12-17', 'مسلم زارعی', 500),
            Account('bank', 'bank', '2026-12-17', 'مسلم زارعی', 1000),
            Account(
                'credit', 'credit', '2026-12-17', 'مسلم زارعی',
                credit_type='check',
            ),
        ]
        app.products = [
            Product('product', 'کالا', 'category', 'عدد', 3, 200),
        ]

        self.assertEqual(app.total_account_balances(), 1500)
        self.assertEqual(app.total_inventory_value(), 600)
        self.assertEqual(app.total_capital(), 2100)
        self.assertEqual(account_label(app.accounts[0]), 'مسلم زارعی · نقدی')
        self.assertEqual(account_label(app.accounts[1]), 'مسلم زارعی · بانکی')
        self.assertEqual(
            account_label(app.accounts[2]),
            'مسلم زارعی · اعتباری (چک)',
        )

    async def test_purchase_expense_sale_and_deletion_keep_balances_consistent(self):
        app = AppState(MemoryStorage())
        await app.save_account(
            'cash', '2026-12-17', 'صندوق', 10000
        )
        account_id = app.accounts[0].id
        await app.save_category('خوراکی')
        category_id = app.categories[0].id
        await app.save_product(
            'نان', category_id, 'عدد', 2, 1000,
            purchase_account_id=account_id,
        )
        product = app.products[0]
        self.assertEqual(app.account_balance(account_id), 8000)

        await app.save_customer(1, 'مشتری اول', '09120000000')
        customer_id = app.customers[0].id
        await app.save_promotion_rule(1, 10)
        first_invoice = 'invoice-1'
        line = {
            'product_id': product.id,
            'qty': 1,
            'sell_price': 2000,
            'discount_percent': 0,
        }
        await app.record_invoice(
            customer_id, [line], first_invoice, 'cash', account_id
        )
        self.assertEqual(app.account_balance(account_id), 10000)
        self.assertEqual(app.total_inventory_value(), 1000)
        self.assertEqual(app.total_capital(), 11000)
        self.assertEqual(app.customers[0].promotion_count, 1)

        rule = app.eligible_promotion(customer_id)
        self.assertIsNotNone(rule)
        second_invoice = 'invoice-2'
        await app.record_invoice(
            customer_id,
            [line],
            second_invoice,
            'cash',
            account_id,
            rule.id,
        )
        discounted = next(
            sale for sale in app.sales if sale.invoice_id == second_invoice
        )
        self.assertEqual(discounted.total, 1800)
        self.assertEqual(discounted.customer_purchase_number, 2)
        self.assertEqual(app.customers[0].promotion_count, 0)
        self.assertEqual(app.account_balance(account_id), 11800)
        self.assertEqual(app.total_inventory_value(), 0)
        self.assertEqual(app.total_capital(), 11800)

        await app.delete_invoice(second_invoice)
        self.assertEqual(app.account_balance(account_id), 10000)
        self.assertEqual(app.customers[0].promotion_count, 1)
        self.assertEqual(app.products[0].qty, 1)

        await app.save_expense(
            'هزینهٔ جاری', 500, '2026-12-17', account_id=account_id
        )
        expense_id = app.expenses[0].id
        self.assertEqual(app.account_balance(account_id), 9500)
        await app.save_expense(
            'هزینهٔ جاری', 700, '2026-12-17',
            record_id=expense_id,
            account_id=account_id,
        )
        self.assertEqual(app.account_balance(account_id), 9300)
        await app.delete_expense(expense_id)
        self.assertEqual(app.account_balance(account_id), 10000)

    async def test_backup_round_trip_and_legacy_records(self):
        source = AppState(MemoryStorage())
        source.categories = [Category('category', 'کتاب')]
        source.products = [Product('product', 'دفتر', 'category', 'عدد', 1, 10)]
        source.customers = [Customer('customer', 5, 'مشتری', '09120000000')]
        source.sales = [
            Sale(
                'sale', 'product', 'customer', 'دفتر', 'مشتری',
                1, 'عدد', 20, 20, '2026-12-17'
            )
        ]
        await source._save()
        backup = source.export_data()
        restored = AppState(MemoryStorage())
        await restored.import_data(backup)

        self.assertEqual(restored.products, source.products)
        self.assertEqual(restored.customers[0].promotion_count, 0)
        self.assertEqual(restored.sales[0].payment_type, 'cash')
        self.assertEqual(restored.accounts, [])

    async def test_invoice_update_keeps_original_date_and_inventory(self):
        app = AppState(MemoryStorage())
        await app.save_account('cash', '2026-12-17', 'صندوق', 10000)
        await app.save_category('خوراکی')
        await app.save_product(
            'نان', app.categories[0].id, 'عدد', 5, 1000,
            purchase_account_id=app.accounts[0].id,
        )
        await app.save_customer(1, 'مشتری', '09120000000')
        product = app.products[0]
        customer = app.customers[0]
        line = {
            'product_id': product.id,
            'qty': 1,
            'sell_price': 2000,
            'discount_percent': 0,
        }
        await app.record_invoice(
            customer.id, [line], 'old-invoice',
            'cash', app.accounts[0].id,
        )
        app.sales = [
            Sale(
                sale.id, sale.product_id, sale.customer_id,
                sale.product_name, sale.customer_name, sale.qty,
                sale.unit, sale.sell_price, sale.total,
                '2026-12-15', sale.invoice_id, sale.buy_price,
                sale.discount_percent, sale.discount_amount,
                sale.profit, sale.payment_type, sale.payment_account_id,
                sale.promotion_discount_percent, sale.promotion_rule_id,
                sale.customer_purchase_number,
            )
            if sale.invoice_id == 'old-invoice' else sale
            for sale in app.sales
        ]
        await app.update_invoice(
            'old-invoice', customer.id, [
                {**line, 'qty': 2}
            ],
            'cash', app.accounts[0].id,
        )
        updated = next(s for s in app.sales if s.invoice_id == 'old-invoice')
        self.assertEqual(updated.date, '2026-12-15')
        self.assertEqual(updated.qty, 2)
        self.assertEqual(app.products[0].qty, 3)

    async def test_inventory_waste_and_rule_conditions(self):
        app = AppState(MemoryStorage())
        app.products = [
            Product('product', 'آب', 'category', 'عدد', 10, 1000)
        ]
        await app.record_inventory_movement(
            'product', 'waste', 2, '2026-12-17', 'شکسته'
        )
        stats = app.product_stats('product')
        self.assertEqual(stats['waste_qty'], 2)
        self.assertEqual(stats['remaining_qty'], 8)
        await app.save_promotion_rule(5, 10, minimum_amount=5000, condition_type='both')
        app.customers = [
            Customer('customer', 1, 'مشتری', '09120000000', 5)
        ]
        self.assertIsNotNone(app.eligible_promotion('customer', 6000))

    async def test_outflow_cannot_overdraw_an_account(self):
        app = AppState(MemoryStorage())
        await app.save_account('bank', '2026-12-17', 'بانک', 100)
        with self.assertRaises(ValueError):
            await app.save_capital_entry(
                app.accounts[0].id, 'out', 101, '2026-12-17'
            )
        self.assertEqual(app.account_balance(app.accounts[0].id), 100)
