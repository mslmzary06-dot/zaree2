from datetime import date, timedelta
import logging
import flet as ft
import theme
import jdatetime
from components.feedback import show_message
from components.screen import Screen
from components.shop_ui import empty_message, metric_card, money
from models import account_label, invoice_key
from state import StateContext

log = logging.getLogger(__name__)

def _get_buy_price(sale, products):
    bp = getattr(sale, 'buy_price', 0.0) or 0.0
    if bp > 0:
        return bp
    prod = next((p for p in products if p.id == sale.product_id), None)
    return prod.buy_price if prod else 0.0


def _shamsi_date(value):
    try:
        return jdatetime.date.fromgregorian(
            date=date.fromisoformat(value)
        ).strftime('%Y/%m/%d')
    except ValueError:
        return value

@ft.component
def HomeScreen():
    state = ft.use_context(StateContext)
    period, set_period = ft.use_state('today')
    report_open, set_report_open = ft.use_state(False)
    
    today_shamsi = jdatetime.date.fromgregorian(date=date.today()).strftime("%Y/%m/%d")
    report_start, set_report_start = ft.use_state(today_shamsi)
    report_end, set_report_end = ft.use_state(today_shamsi)
    report_result, set_report_result = ft.use_state(None)
    
    now = date.today()
    if period == 'today':
        start = now.isoformat()
        period_label = 'امروز'
    elif period == 'week':
        start = (now - timedelta(days=6)).isoformat()
        period_label = '۷ روز اخیر'
    else:
        start = (now - timedelta(days=29)).isoformat()
        period_label = '۳۰ روز اخیر'

    sales = [s for s in state.sales if start <= s.date <= now.isoformat()]
    
    # محاسبات مالی بازه
    revenue = sum(s.total for s in sales)
    gross_before_discount = sum(s.qty * s.sell_price for s in sales)
    total_discount = sum((getattr(s, 'discount_amount', 0.0) or 0.0) for s in sales)
    costs = sum(s.qty * _get_buy_price(s, state.products) for s in sales)
    gross_profit = revenue - costs
    profit_percent = (gross_profit / costs * 100.0) if costs > 0 else 0.0
    
    stock_investment = state.total_inventory_value()
    account_capital = state.total_account_balances()
    total_capital = state.total_capital()
    account_balance_rows = [
        ft.Text(
            f"• {account_label(account)}: "
            f"{money(state.account_balance(account.id))}",
            color=ft.Colors.ON_SURFACE_VARIANT,
        )
        for account in state.accounts
    ]
    
    selected_expenses = [e for e in state.expenses if start <= e.date <= now.isoformat()]
    total_expenses = sum(e.amount for e in selected_expenses)
    total_costs = costs + total_expenses
    net_profit = gross_profit - total_expenses
    
    invoice_count = len({invoice_key(s) for s in sales})
    
    # ریز کالاهای فروخته‌شده در بازه
    sold_items_map = {}
    for s in sales:
        key = s.product_id
        if key not in sold_items_map:
            sold_items_map[key] = {
                'name': s.product_name,
                'unit': s.unit,
                'qty': 0.0,
                'revenue': 0.0,
                'profit': 0.0,
            }
        bp = _get_buy_price(s, state.products)
        sold_items_map[key]['qty'] += s.qty
        sold_items_map[key]['revenue'] += s.total
        sold_items_map[key]['profit'] += (s.total - (s.qty * bp))
        
    sold_items_list = sorted(sold_items_map.values(), key=lambda x: x['qty'], reverse=True)

    def run_report(e=None):
        try:
            s_parts = report_start.replace('-', '/').split('/')
            e_parts = report_end.replace('-', '/').split('/')
            g_start = jdatetime.date(int(s_parts[0]), int(s_parts[1]), int(s_parts[2])).togregorian().isoformat()
            g_end = jdatetime.date(int(e_parts[0]), int(e_parts[1]), int(e_parts[2])).togregorian().isoformat()
        except Exception:
            show_message('فرمت تاریخ‌ها باید مثل 1403/01/01 باشد')
            return

        if g_start > g_end:
            show_message('تاریخ شروع باید قبل از تاریخ پایان باشد')
            return
            
        rows = [s for s in state.sales if g_start <= s.date <= g_end]
        rev = sum(s.total for s in rows)
        disc = sum((getattr(s, 'discount_amount', 0.0) or 0.0) for s in rows)
        cost = sum(s.qty * _get_buy_price(s, state.products) for s in rows)
        gross = rev - cost
        gross_pct = (gross / cost * 100.0) if cost > 0 else 0.0
        
        period_expenses = sum(e.amount for e in state.expenses if g_start <= e.date <= g_end)
        net = gross - period_expenses
        inv_count = len({invoice_key(s) for s in rows})
        
        set_report_result({
            'count': inv_count,
            'rev': rev,
            'disc': disc,
            'cost': cost,
            'gross': gross,
            'gross_pct': gross_pct,
            'expenses': period_expenses,
            'total_costs': cost + period_expenses,
            'net': net,
        })

    report_content = [
        ft.Text('تاریخ‌ها را به شمسی وارد کنید (مثال: 1403/05/12)', size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ft.TextField(label='از تاریخ (شمسی)', value=report_start, on_change=(lambda e: set_report_start(e.control.value))),
        ft.TextField(label='تا تاریخ (شمسی)', value=report_end, on_change=(lambda e: set_report_end(e.control.value))),
        ft.FilledButton('نمایش گزارش', icon=ft.Icons.BAR_CHART, on_click=run_report),
        ft.Divider()
    ]
    
    if report_result:
        r = report_result
        report_content.extend([
            ft.Container(
                padding=theme.Space.M,
                border_radius=theme.Radius.M,
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                content=ft.Column(spacing=6, controls=[
                    ft.Text(f"تعداد فاکتور: {r['count']}"),
                    ft.Text(f"فروش خالص: {money(r['rev'])}"),
                    ft.Text(f"تخفیف داده‌شده: {money(r['disc'])}", color=ft.Colors.ERROR),
                    ft.Text(f"بهای تمام شده کالا: {money(r['cost'])}"),
                    ft.Text(f"سود ناخالص: {money(r['gross'])} (درصد سود: {r['gross_pct']:g}%)", color=ft.Colors.PRIMARY, weight=ft.FontWeight.BOLD),
                    ft.Text(f"هزینه‌های جاری: {money(r['expenses'])}", color=ft.Colors.ERROR),
                    ft.Text(f"کل هزینه‌ها (کالاهای فروش‌رفته و جاری): {money(r['total_costs'])}", color=ft.Colors.ERROR, weight=ft.FontWeight.BOLD),
                    ft.Divider(),
                    ft.Text(f"سود خالص: {money(r['net'])}", weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY, size=16),
                ])
            )
        ])

    report_dialog = ft.AlertDialog(
        title=ft.Text('گزارش جامع فروش (شمسی)'), 
        content=ft.Column(scroll=ft.ScrollMode.AUTO, controls=report_content),
        actions=[ft.TextButton('بستن', on_click=(lambda e: set_report_open(False)))],
        on_dismiss=(lambda e: set_report_open(False))
    )
    
    ft.use_dialog(report_dialog if report_open else None)

    # دکمه‌های انتخاب بازه زمانی
    def period_btn(label, value):
        is_active = (period == value)
        return ft.FilledButton(
            label,
            on_click=lambda e, v=value: set_period(v),
            style=ft.ButtonStyle(
                bgcolor=ft.Colors.PRIMARY if is_active else ft.Colors.SURFACE_CONTAINER_HIGHEST,
                color=ft.Colors.ON_PRIMARY if is_active else ft.Colors.ON_SURFACE,
            )
        )

    period_bar = ft.Container(
        padding=theme.Space.S,
        border_radius=theme.Radius.M,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        content=ft.Row(
            wrap=True,
            spacing=theme.Space.S,
            controls=[
                period_btn('امروز', 'today'),
                period_btn('۷ روز اخیر', 'week'),
                period_btn('۳۰ روز اخیر', 'month'),
                ft.OutlinedButton('گزارش با تاریخ شمسی', icon=ft.Icons.DATE_RANGE, on_click=(lambda e: set_report_open(True)))
            ]
        )
    )

    # کارت‌های آماری
    metrics_row = ft.Row(
        wrap=True, 
        spacing=theme.Space.S, 
        run_spacing=theme.Space.S, 
        controls=[
            metric_card(f'فروش خالص ({period_label})', money(revenue), ft.Icons.PAYMENTS, ft.Colors.PRIMARY), 
            metric_card('تخفیف داده‌شده', money(total_discount), ft.Icons.DISCOUNT, ft.Colors.ERROR),
            metric_card('هزینهٔ کالا (بهای تمام‌شده)', money(costs), ft.Icons.SHOPPING_BAG, ft.Colors.SECONDARY), 
            metric_card(f'سود ناخالص ({profit_percent:g}%)', money(gross_profit), ft.Icons.TRENDING_UP, ft.Colors.PRIMARY), 
            metric_card('هزینه‌های جاری', money(total_expenses), ft.Icons.MONEY_OFF, ft.Colors.ERROR), 
            metric_card('کل هزینه‌ها', money(total_costs), ft.Icons.RECEIPT_LONG, ft.Colors.ERROR),
            metric_card('سود خالص', money(net_profit), ft.Icons.ACCOUNT_BALANCE, ft.Colors.PRIMARY), 
            metric_card('سرمایهٔ کل (حساب‌ها و کالاها)', money(total_capital), ft.Icons.ACCOUNT_BALANCE_WALLET, ft.Colors.SECONDARY),
            metric_card('تعداد فاکتورها', str(invoice_count), ft.Icons.RECEIPT_LONG, ft.Colors.SECONDARY),
            metric_card('تعداد کالاها', str(len(state.products)), ft.Icons.INVENTORY_2, ft.Colors.ON_SURFACE_VARIANT),
            metric_card('بستانکار نسیه مشتریان', money(state.receivable_credit()), ft.Icons.CREDIT_SCORE, ft.Colors.PRIMARY),
            metric_card('بدهکار نسیه خریدها', money(state.payable_credit()), ft.Icons.PAYMENT, ft.Colors.ERROR),
            metric_card('بستانکار چک مشتریان', money(state.receivable_checks()), ft.Icons.DESCRIPTION, ft.Colors.PRIMARY),
            metric_card('بدهکار چک خریدها', money(state.payable_checks()), ft.Icons.MONEY_OFF, ft.Colors.ERROR),
        ]
    )

    # بخش گزارش جامع و مدرن بازه
    sold_rows = []
    for item in sold_items_list[:15]:
        sold_rows.append(
            ft.Container(
                padding=ft.Padding.symmetric(vertical=theme.Space.XS, horizontal=theme.Space.S),
                border_radius=theme.Radius.S,
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                content=ft.Row(controls=[
                    ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, color=ft.Colors.PRIMARY, size=18),
                    ft.Column(expand=True, spacing=2, controls=[
                        ft.Text(item['name'], weight=ft.FontWeight.W_600),
                        ft.Text(f"مقدار فروخته‌شده: {item['qty']:g} {item['unit']}", color=ft.Colors.ON_SURFACE_VARIANT, size=12),
                    ]),
                    ft.Column(horizontal_alignment=ft.CrossAxisAlignment.END, spacing=2, controls=[
                        ft.Text(money(item['revenue']), weight=ft.FontWeight.BOLD),
                        ft.Text(f"سود: {money(item['profit'])}", color=ft.Colors.PRIMARY, size=12),
                    ])
                ])
            )
        )

    comprehensive_card = ft.Container(
        padding=theme.Space.L,
        border_radius=theme.Radius.M,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        content=ft.Column(spacing=theme.Space.S, controls=[
            ft.Row(controls=[
                ft.Icon(ft.Icons.INSIGHTS, color=ft.Colors.PRIMARY),
                ft.Text(f'خلاصه جامع عملکرد ({period_label})', theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD),
            ]),
            ft.Divider(height=1),
            ft.Row(wrap=True, spacing=theme.Space.L, run_spacing=theme.Space.S, controls=[
                ft.Text(f"• تعداد فاکتورها: {invoice_count} فاکتور", weight=ft.FontWeight.W_600),
                ft.Text(f"• درصد سود ناخالص: {profit_percent:g}%", color=ft.Colors.PRIMARY, weight=ft.FontWeight.BOLD),
                ft.Text(f"• سود ناخالص کل: {money(gross_profit)}", color=ft.Colors.PRIMARY),
                ft.Text(f"• کل تخفیف مشتری‌ها: {money(total_discount)}", color=ft.Colors.ERROR),
                ft.Text(f"• سود خالص پس از هزینه‌ها: {money(net_profit)}", weight=ft.FontWeight.BOLD),
            ]),
            ft.Divider(height=1),
            ft.Text(f'جمع موجودی حساب‌ها: {money(account_capital)}', weight=ft.FontWeight.BOLD),
            *(account_balance_rows or [ft.Text('حسابی ثبت نشده است.', color=ft.Colors.ON_SURFACE_VARIANT)]),
            ft.Text(f'ارزش بهای خرید کالاهای موجود: {money(stock_investment)}'),
            ft.Text(f'بهای تمام‌شدهٔ کالاهای فروخته‌شده: {money(costs)}'),
            ft.Text(f'هزینه‌های جاری ثبت‌شده: {money(total_expenses)}'),
            ft.Text(f'کل هزینه‌ها (کالاهای فروش‌رفته و جاری): {money(total_costs)}', weight=ft.FontWeight.BOLD, color=ft.Colors.ERROR),
            ft.Text(f'جمع کل سرمایه (حساب‌ها + کالاهای موجود): {money(total_capital)}', weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY),
            ft.Divider(height=1),
            ft.Text('حساب‌های نسیه و چک', weight=ft.FontWeight.BOLD),
            ft.Text(f'بستانکار نسیه مشتریان: {money(state.receivable_credit())}', color=ft.Colors.PRIMARY),
            ft.Text(f'بدهکار نسیه خریدها: {money(state.payable_credit())}', color=ft.Colors.ERROR),
            ft.Text(f'بستانکار چک مشتریان: {money(state.receivable_checks())}', color=ft.Colors.PRIMARY),
            ft.Text(f'بدهکار چک خریدها: {money(state.payable_checks())}', color=ft.Colors.ERROR),
            ft.Divider(height=1),
            ft.Text('کالاهای فروخته‌شده در این بازه (بر اساس مقدار):', weight=ft.FontWeight.BOLD),
            *(sold_rows if sold_rows else [ft.Text('در این بازه فروشی ثبت نشده است.', color=ft.Colors.ON_SURFACE_VARIANT)])
        ])
    )

    report_screenshot = ft.Screenshot(content=comprehensive_card)

    async def share_summary_image(e=None):
        try:
            image = await report_screenshot.capture(pixel_ratio=2)
            await ft.Share().share_files(
                [
                    ft.ShareFile.from_bytes(
                        image,
                        mime_type='image/png',
                        name='خلاصه-عملکرد-فروشگاه.png',
                    )
                ],
                title='خلاصه عملکرد فروشگاه زارعی',
            )
        except Exception:
            log.exception('Could not share dashboard summary image')
            show_message('اشتراک‌گذاری تصویر انجام نشد')

    inventory_status = ft.Container(
        padding=theme.Space.L, 
        border_radius=theme.Radius.M, 
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, 
        content=ft.Column(spacing=theme.Space.S, controls=[
            ft.Text('وضعیت انبار', theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD), 
            ft.Text(f"{sum((1 for p in state.products if p.qty <= 0))} کالای ناموجود", color=ft.Colors.ON_SURFACE_VARIANT), 
            ft.Text(f"{sum((1 for p in state.products if 0 < p.qty <= 5))} کالای رو به اتمام", color=ft.Colors.ON_SURFACE_VARIANT), 
            ft.Text(f"{sum((1 for p in state.products if p.qty > 5))} کالای موجود", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text(
                f"چک‌های سررسید فردا و امروز: {len(state.upcoming_checks(1))}",
                color=ft.Colors.ERROR if state.upcoming_checks(1) else ft.Colors.ON_SURFACE_VARIANT,
            ),
        ])
    )

    upcoming_checks = state.upcoming_checks(1)
    check_reminder_card = ft.Container(
        padding=theme.Space.L,
        border_radius=theme.Radius.M,
        bgcolor=ft.Colors.ERROR_CONTAINER,
        content=ft.Column(
            spacing=theme.Space.S,
            controls=[
                ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.NOTIFICATIONS_ACTIVE),
                        ft.Text(
                            'یادآوری چک‌های نزدیک سررسید',
                            weight=ft.FontWeight.BOLD,
                        ),
                    ]
                ),
                *[
                    ft.Text(
                        f'{debt.person_name} · چک {debt.check_number} · '
                        f'سررسید {_shamsi_date(debt.check_due_date)} · '
                        f'مانده {money(state.debt_remaining(debt))}'
                    )
                    for debt in upcoming_checks
                ],
                ft.OutlinedButton(
                    'مدیریت بدهی‌ها',
                    icon=ft.Icons.PAYMENTS,
                    on_click=lambda e: ft.context.page.navigate('/debts'),
                ),
            ],
        ),
    )

    controls = [
        period_bar,
        metrics_row,
        ft.Row(
            alignment=ft.MainAxisAlignment.END,
            controls=[
                ft.OutlinedButton(
                    'مشاهده و تسویهٔ بدهی‌ها',
                    icon=ft.Icons.PAYMENTS,
                    on_click=lambda e: ft.context.page.navigate('/debts'),
                )
            ],
        ),
        ft.Row(
            alignment=ft.MainAxisAlignment.END,
            controls=[
                ft.OutlinedButton(
                    'اشتراک‌گذاری تصویر خلاصه',
                    icon=ft.Icons.SHARE,
                    on_click=share_summary_image,
                )
            ],
        ),
        report_screenshot,
        inventory_status,
    ]
    if upcoming_checks:
        controls.insert(0, check_reminder_card)
    
    if not state.customers and not state.products:
        controls.insert(0, empty_message(ft.Icons.DASHBOARD, 'آمادهٔ شروع', 'برای آغاز، از منوی پایین دسته‌بندی، کالا و مشتری ثبت کنید.'))

    body = ft.Column(controls, spacing=theme.Space.M, scroll=ft.ScrollMode.AUTO, expand=True)

    return Screen('داشبورد', body, tab='/')