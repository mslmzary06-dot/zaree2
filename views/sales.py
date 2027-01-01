import uuid
from datetime import date
import flet as ft
import theme
import jdatetime
from components.feedback import run_action, show_message
from components.screen import Screen
from components.shop_ui import empty_message, money
from models import Sale, account_label, invoice_key
from state import StateContext

def shamsi_date(value):
    """تبدیل تاریخ میلادی ISO به شمسی برای نمایش"""
    if not value:
        return ''
    try:
        g_date = date.fromisoformat(str(value)[:10])
        return jdatetime.date.fromgregorian(date=g_date).strftime("%Y/%m/%d")
    except Exception:
        return str(value)

def _check_date_to_shamsi(value):
    try:
        return jdatetime.date.fromgregorian(
            date=date.fromisoformat(value)
        ).strftime('%Y/%m/%d')
    except ValueError:
        return value

def _check_date_to_iso(value):
    parts = value.replace('-', '/').split('/')
    if len(parts) != 3:
        raise ValueError('فرمت تاریخ چک باید مثل 1405/01/01 باشد')
    return jdatetime.date(
        int(parts[0]), int(parts[1]), int(parts[2])
    ).togregorian().isoformat()

def to_persian_digits(value):
    return str(value or '').translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))

def make_invoice_text(lines, phone='', invoice_message=''):
    """متن فاکتور برای مشتری (بدون هیچ اطلاعاتی از سود فروشنده)"""
    if not lines:
        return ''
    first = lines[0]
    
    detail_lines = []
    total_gross = 0.0
    total_discount_amount = 0.0
    total_net = 0.0
    
    for line in lines:
        gross = line.qty * line.sell_price
        disc_pct = getattr(line, 'discount_percent', 0.0) or 0.0
        disc_amt = getattr(line, 'discount_amount', 0.0) or 0.0
        net = line.total
        total_gross += gross
        total_discount_amount += disc_amt
        total_net += net
        
        if disc_pct > 0:
            detail_lines.append(
                f"{line.product_name} — {line.qty:g} {line.unit} × {money(line.sell_price)}"
                f" | تخفیف {disc_pct:g}% ({money(disc_amt)}) = {money(net)}"
            )
        else:
            detail_lines.append(
                f"{line.product_name} — {line.qty:g} {line.unit} × {money(line.sell_price)} = {money(net)}"
            )
            
    detail = "\n".join(detail_lines)
    phone_line = f"\nموبایل: {phone}" if phone else ''
    total_disc_pct = (total_discount_amount / total_gross * 100.0) if total_gross > 0 else 0.0
    
    discount_section = ""
    if total_discount_amount > 0:
        discount_section = (
            f"\nجمع کل قبل از تخفیف: {money(total_gross)}"
            f"\nدرصد کل تخفیف: {total_disc_pct:g}%"
            f"\nمبلغ کل تخفیف: {money(total_discount_amount)}"
        )
        
    message_prefix = f'{invoice_message.strip()}\n\n' if invoice_message.strip() else ''
    loyalty_discount = any(
        getattr(line, 'promotion_discount_percent', 0) > 0 for line in lines
    )
    loyalty_note = (
        '\nتخفیف وفاداری مشتری در این فاکتور اعمال شد.'
        if loyalty_discount else ''
    )
    purchase_number = getattr(first, 'customer_purchase_number', 0)
    purchase_note = (
        f'\nاین خرید، خرید شمارهٔ {purchase_number} شماست.'
        if purchase_number else ''
    )
    return (
        f"{message_prefix}فاکتور فروشگاه زارعی\nتاریخ: {shamsi_date(first.date)}\nمشتری: {first.customer_name}{phone_line}\n"
        f"--------------------\n{detail}\n--------------------"
        f"{discount_section}{loyalty_note}{purchase_note}\nمبلغ قابل پرداخت: {money(total_net)}\nبا تشکر از خرید شما"
    )

def normalize_digits(value):
    return str(value or '').translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789'))

def cart_line(line, on_edit, on_remove, extra_discount_percent=0.0):
    gross = line['qty'] * line['sell_price']
    disc_pct = min(
        100.0,
        float(line.get('discount_percent', 0) or 0)
        + extra_discount_percent,
    )
    disc_amt = gross * (disc_pct / 100.0)
    net = gross - disc_amt
    
    sub_text = f"{line['qty']:g} {line['unit']} × {money(line['sell_price'])}"
    if disc_pct > 0:
        sub_text += f" | تخفیف {disc_pct:g}% ({money(disc_amt)})"
        
    return ft.Container(
        padding=theme.Space.S, 
        border_radius=theme.Radius.S, 
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, 
        content=ft.Row(controls=[
            ft.Column(expand=True, spacing=theme.Space.XS, controls=[
                ft.Text(line['product_name'], weight=ft.FontWeight.W_600), 
                ft.Text(sub_text, color=ft.Colors.ON_SURFACE_VARIANT), 
                ft.Text(money(net), color=ft.Colors.PRIMARY, weight=ft.FontWeight.BOLD)
            ]), 
            ft.IconButton(ft.Icons.EDIT, tooltip='ویرایش قلم', on_click=on_edit),
            ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip='حذف قلم', icon_color=ft.Colors.ERROR, on_click=on_remove)
        ])
    )

def invoice_preview(lines, phone, show_profit=False, invoice_message=''):
    first = lines[0]
    item_rows = []
    total_gross = 0.0
    total_disc = 0.0
    total_net = 0.0
    total_profit = 0.0
    total_cost = 0.0
    
    for line in lines:
        gross = line.qty * line.sell_price
        disc_pct = getattr(line, 'discount_percent', 0.0) or 0.0
        disc_amt = getattr(line, 'discount_amount', 0.0) or 0.0
        net = line.total
        cost = line.qty * getattr(line, 'buy_price', 0.0)
        profit = getattr(line, 'profit', net - cost)
        
        total_gross += gross
        total_disc += disc_amt
        total_net += net
        total_profit += profit
        total_cost += cost
        
        detail = f"{line.qty:g} {line.unit} × {money(line.sell_price)}"
        if disc_pct > 0:
            detail += f" · تخفیف {disc_pct:g}% ({money(disc_amt)})"
            
        item_rows.append(
            ft.Container(
                padding=ft.Padding.symmetric(vertical=theme.Space.XS), 
                content=ft.Row(controls=[
                    ft.Column(expand=True, spacing=2, controls=[
                        ft.Text(line.product_name, weight=ft.FontWeight.W_600), 
                        ft.Text(detail, color=ft.Colors.ON_SURFACE_VARIANT, size=12)
                    ]), 
                    ft.Text(money(net), weight=ft.FontWeight.BOLD)
                ])
            )
        )
        
    total_disc_pct = (total_disc / total_gross * 100.0) if total_gross > 0 else 0.0
    profit_pct = (total_profit / total_cost * 100.0) if total_cost > 0 else 0.0
    
    summary_controls = []
    if total_disc > 0:
        summary_controls.extend([
            ft.Row([
                ft.Text(f"جمع کل (درصد کل تخفیف: {total_disc_pct:g}%)", color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Container(expand=True),
                ft.Text(money(total_gross), color=ft.Colors.ON_SURFACE_VARIANT),
            ]),
            ft.Row([
                ft.Text("مبلغ کل تخفیف مشتری", color=ft.Colors.ERROR),
                ft.Container(expand=True),
                ft.Text(money(total_disc), color=ft.Colors.ERROR, weight=ft.FontWeight.BOLD),
            ]),
        ])
        
    summary_controls.append(
        ft.Row(controls=[
            ft.Text('مبلغ قابل پرداخت', theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD), 
            ft.Container(expand=True), 
            ft.Text(money(total_net), theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY)
        ])
    )
    
    if show_profit:
        summary_controls.append(
            ft.Container(
                padding=theme.Space.S,
                border_radius=theme.Radius.S,
                bgcolor=ft.Colors.SECONDARY_CONTAINER,
                content=ft.Row([
                    ft.Text(f"سود فروشنده (محرمانه): {profit_pct:g}%", weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SECONDARY_CONTAINER),
                    ft.Container(expand=True),
                    ft.Text(money(total_profit), weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SECONDARY_CONTAINER),
                ])
            )
        )
        
    return ft.Container(
        padding=theme.Space.L, 
        border_radius=theme.Radius.M, 
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, 
        content=ft.Column(spacing=theme.Space.S, controls=[
            ft.Row(controls=[
                ft.Icon(ft.Icons.RECEIPT_LONG, color=ft.Colors.PRIMARY), 
                ft.Column(expand=True, spacing=theme.Space.XS, controls=[
                    ft.Text('فروشگاه زارعی', theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD), 
                    ft.Text('فاکتور فروش', color=ft.Colors.ON_SURFACE_VARIANT)
                ])
            ]), 
            *(
                [
                    ft.Container(
                        padding=theme.Space.S,
                        border_radius=theme.Radius.S,
                        bgcolor=ft.Colors.SECONDARY_CONTAINER,
                        content=ft.Text(
                            invoice_message,
                            color=ft.Colors.ON_SECONDARY_CONTAINER,
                        ),
                    )
                ]
                if invoice_message.strip() else []
            ),
            ft.Divider(), 
            ft.Text(f"مشتری: {first.customer_name}"), 
            ft.Text(f"موبایل: {phone}   ·   تاریخ: {shamsi_date(first.date)}", color=ft.Colors.ON_SURFACE_VARIANT), 
            *(
                [
                    ft.Text(
                        f"خرید شمارهٔ {first.customer_purchase_number}",
                        color=ft.Colors.PRIMARY,
                        weight=ft.FontWeight.W_600,
                    )
                ]
                if getattr(first, 'customer_purchase_number', 0) else []
            ),
            ft.Divider(), 
            *item_rows, 
            ft.Divider(), 
            *summary_controls,
            ft.Text('سپاس از خرید شما', text_align=ft.TextAlign.CENTER, color=ft.Colors.ON_SURFACE_VARIANT)
        ])
    )

@ft.component
def InvoiceComposer(on_prepared, editing_lines=None, on_cancel_edit=None):
    state = ft.use_context(StateContext)
    product_id, set_product_id = ft.use_state('')
    subscription_code, set_subscription_code = ft.use_state('')
    qty, set_qty = ft.use_state('')
    sell_price, set_sell_price = ft.use_state('')
    discount_percent, set_discount_percent = ft.use_state('')
    payment_type, set_payment_type = ft.use_state('cash')
    payment_account_id, set_payment_account_id = ft.use_state('')
    check_number, set_check_number = ft.use_state('')
    check_due_date, set_check_due_date = ft.use_state('')
    promotion_prompt, set_promotion_prompt = ft.use_state(None)
    cart, set_cart = ft.use_state([])
    editing_id, set_editing_id = ft.use_state(None)
    editing_line_key, set_editing_line_key = ft.use_state(None)
    
    def _clear_inputs():
        set_product_id('')
        set_qty('')
        set_sell_price('')
        set_discount_percent('')
        set_editing_line_key(None)
    
    def _load_edit():
        if editing_lines:
            first = editing_lines[0]
            inv_key = invoice_key(first)
            set_editing_id(inv_key)
            cust = next((c for c in state.customers if c.id == first.customer_id), None)
            set_subscription_code(str(cust.sub_id) if cust else '')
            set_payment_type(getattr(first, 'payment_type', 'cash'))
            set_payment_account_id(
                getattr(first, 'payment_account_id', None) or ''
            )
            set_check_number(getattr(first, 'check_number', '') or '')
            set_check_due_date(
                _check_date_to_shamsi(
                    getattr(first, 'check_due_date', '') or ''
                )
            )
            
            loaded_cart = []
            for s in editing_lines:
                loaded_cart.append({
                    'key': uuid.uuid4().hex,
                    'product_id': s.product_id,
                    'product_name': s.product_name,
                    'unit': s.unit,
                    'qty': float(s.qty),
                    'sell_price': float(s.sell_price),
                    'discount_percent': max(
                        0.0,
                        float(getattr(s, 'discount_percent', 0.0) or 0.0)
                        - float(
                            getattr(s, 'promotion_discount_percent', 0.0)
                            or 0.0
                        ),
                    ),
                })
            set_cart(loaded_cart)
            set_editing_line_key(None)
            _clear_inputs()
        else:
            set_editing_id(None)
            
    ft.use_effect(_load_edit, [editing_lines])
    
    normalized_code = normalize_digits(subscription_code).strip()
    customer = next((c for c in state.customers if str(c.sub_id) == normalized_code), None)
    product = next((p for p in state.products if p.id == product_id), None)
    
    try:
        q_val = float(normalize_digits(qty) or 0)
        p_val = float(normalize_digits(sell_price) or 0)
        d_val = float(normalize_digits(discount_percent) or 0)
        if q_val < 0 or p_val < 0 or d_val < 0 or d_val > 100:
            line_gross = line_disc = line_net = 0.0
        else:
            line_gross = q_val * p_val
            line_disc = line_gross * (d_val / 100.0)
            line_net = line_gross - line_disc
    except ValueError:
        line_gross = line_disc = line_net = 0.0
        
    editing_promotion_discount = (
        float(
            getattr(editing_lines[0], 'promotion_discount_percent', 0.0)
            or 0.0
        )
        if editing_lines else 0.0
    )
    invoice_total = sum(
        (
            line['qty']
            * line['sell_price']
            * (
                1
                - min(
                    100.0,
                    float(line.get('discount_percent', 0) or 0)
                    + editing_promotion_discount,
                )
                / 100.0
            )
            for line in cart
        )
    )
    
    def begin_edit_line(line):
        set_editing_line_key(line['key'])
        set_product_id(line['product_id'])
        set_qty(f"{line['qty']:g}")
        set_sell_price(f"{line['sell_price']:g}")
        dp = float(line.get('discount_percent', 0) or 0)
        set_discount_percent(f"{dp:g}" if dp > 0 else '')

    def add_line(e=None):
        if not product:
            show_message('ابتدا کالا را انتخاب کنید')
            return
            
        try:
            amount = float(normalize_digits(qty))
            price = float(normalize_digits(sell_price))
            disc = float(normalize_digits(discount_percent) or 0)
        except ValueError:
            show_message('مقدار، قیمت فروش و درصد تخفیف را درست وارد کنید')
            return
            
        if amount <= 0 or price < 0 or disc < 0 or disc > 100:
            show_message('مقدار باید بیشتر از صفر و درصد تخفیف بین ۰ تا ۱۰۰ باشد')
            return
            
        added = sum((line['qty'] for line in cart if line['product_id'] == product.id and line['key'] != editing_line_key))
        if (added + amount) > product.qty:
            show_message(f"موجودی کافی نیست؛ قابل افزودن: {max((product.qty - added), 0):g} {product.unit}")
            return
            
        line_data = {
            'key': editing_line_key if editing_line_key else uuid.uuid4().hex,
            'product_id': product.id,
            'product_name': product.name,
            'unit': product.unit,
            'qty': amount,
            'sell_price': price,
            'discount_percent': disc,
        }
        
        if editing_line_key:
            set_cart([line_data if x['key'] == editing_line_key else x for x in cart])
        else:
            set_cart((lambda previous: [*previous, line_data]))
            
        _clear_inputs()

    async def save_invoice(promotion_rule_id=None):
        nonlocal customer
        if not customer:
            show_message('کد اشتراک معتبرِ مشتری را وارد کنید')
            return
            
        if editing_id:
            try:
                due_date = (
                    _check_date_to_iso(check_due_date)
                    if payment_type == 'check' else ''
                )
            except ValueError:
                show_message('تاریخ سررسید چک را به شکل شمسی وارد کنید')
                return
            if await run_action(
                state.update_invoice(
                    editing_id,
                    customer.id,
                    cart,
                    payment_type,
                    payment_account_id or None,
                    check_number,
                    due_date,
                )
            ):
                on_prepared(None)
                set_cart([])
                set_editing_id(None)
                _clear_inputs()
                if on_cancel_edit:
                    on_cancel_edit()
        else:
            try:
                due_date = (
                    _check_date_to_iso(check_due_date)
                    if payment_type == 'check' else ''
                )
            except ValueError:
                show_message('تاریخ سررسید چک را به شکل شمسی وارد کنید')
                return
            invoice_id = uuid.uuid4().hex
            if await run_action(
                state.record_invoice(
                    customer.id,
                    cart,
                    invoice_id,
                    payment_type,
                    payment_account_id or None,
                    promotion_rule_id,
                    check_number,
                    due_date,
                )
            ):
                on_prepared([sale for sale in state.sales if invoice_key(sale) == invoice_id])
                set_cart([])
                _clear_inputs()

    async def prepare_invoice(e=None):
        if not customer:
            show_message('کد اشتراک معتبرِ مشتری را وارد کنید')
            return
        if editing_id:
            await save_invoice()
            return
        rule = state.eligible_promotion(customer.id, invoice_total)
        if rule:
            set_promotion_prompt(rule)
        else:
            await save_invoice()

    async def apply_promotion(e=None):
        rule = promotion_prompt
        set_promotion_prompt(None)
        if rule:
            await save_invoice(rule.id)

    async def skip_promotion(e=None):
        set_promotion_prompt(None)
        await save_invoice()

    promotion_dialog = ft.AlertDialog(
        title=ft.Text('مشتری مشمول تخفیف شد'),
        content=ft.Text(
            f'این مشتری به حد نصاب خرید رسیده است. '
            f'تخفیف {promotion_prompt.discount_percent:g}% روی این فاکتور اعمال شود؟'
            if promotion_prompt else ''
        ),
        actions=[
            ft.TextButton('بدون تخفیف ثبت شود', on_click=skip_promotion),
            ft.FilledButton('اعمال تخفیف و ثبت', on_click=apply_promotion),
        ],
        on_dismiss=lambda e: set_promotion_prompt(None),
    )
    ft.use_dialog(promotion_dialog if promotion_prompt else None)

    # --- اصلاح گزینه‌های مشتری: شامل کد انگلیسی، کد فارسی و نام برای جستجوی کامل ---
    customer_options = [
        ft.DropdownOption(
            key=str(c.sub_id),
            text=f"{c.sub_id} | {to_persian_digits(c.sub_id)} | {c.name}"
        )
        for c in state.customers
    ]
    
    customer_input = ft.Dropdown(
        label='کد اشتراک مشتری (تایپ کد یا نام برای جستجو)',
        value=(normalized_code or None),
        editable=True, 
        enable_filter=True, 
        menu_height=220,
        options=customer_options,
        on_select=lambda e: set_subscription_code(normalize_digits(str(e.control.value)).split()[0] if e.control.value else ''),
    )
    
    customer_result = ft.Text(
        "مشتری پیدا شد: " + customer.name if customer else ('مشتری با این کد اشتراک پیدا نشد' if normalized_code else 'کد اشتراک مشتری را انتخاب یا وارد کنید'), 
        color=ft.Colors.GREEN if customer else (ft.Colors.ERROR if normalized_code else ft.Colors.ON_SURFACE_VARIANT)
    )

    cart_rows = [
        cart_line(
            line,
            (lambda e, l=line: begin_edit_line(l)),
            (lambda e, key=line['key']: set_cart([x for x in cart if x['key'] != key])),
            editing_promotion_discount,
        )
        for line in cart
    ]
    
    def on_product_select(e):
        pid = e.control.value
        set_product_id(pid)
        prod = next((p for p in state.products if p.id == pid), None)
        if prod and not editing_line_key:
            suggested = getattr(prod, 'suggested_price', 0.0) or prod.buy_price
            set_sell_price(str(suggested))
            
    product_input = ft.Dropdown(
        label='انتخاب کالا', 
        value=(product_id or None), 
        enable_filter=True,
        options=[ft.DropdownOption(key=p.id, text=f"{p.name} · موجودی {p.qty:g} {p.unit}") for p in state.products if p.qty > 0], 
        on_select=on_product_select,
    )
    payment_type_input = ft.Dropdown(
        label='نحوه پرداخت',
        value=payment_type,
        options=[
            ft.DropdownOption(key='cash', text='نقدی'),
            ft.DropdownOption(key='bank', text='بانکی'),
            ft.DropdownOption(key='check', text='چکی'),
            ft.DropdownOption(key='credit', text='نسیه'),
        ],
        on_select=lambda e: (
            set_payment_type(e.control.value or 'cash'),
            set_payment_account_id(''),
            set_check_number(''),
            set_check_due_date(''),
        ),
    )
    receiving_accounts = state.payment_accounts(payment_type)
    payment_account_input = ft.Dropdown(
        label='واریز وجه به حساب',
        value=payment_account_id or None,
        options=[
            ft.DropdownOption(
                key=account.id,
                text=account_label(account),
            )
            for account in receiving_accounts
        ],
        on_select=lambda e: set_payment_account_id(e.control.value or ''),
    )

    header_controls = []
    if editing_id:
        header_controls.append(
            ft.Container(
                padding=theme.Space.S,
                border_radius=theme.Radius.S,
                bgcolor=ft.Colors.TERTIARY_CONTAINER,
                content=ft.Row([
                    ft.Icon(ft.Icons.EDIT, color=ft.Colors.ON_TERTIARY_CONTAINER),
                    ft.Text('در حال ویرایش فاکتور ثبت‌شده', weight=ft.FontWeight.BOLD, color=ft.Colors.ON_TERTIARY_CONTAINER),
                    ft.Container(expand=True),
                    ft.TextButton('انصراف از ویرایش', on_click=lambda e: (set_editing_id(None), set_cart([]), _clear_inputs(), on_cancel_edit() if on_cancel_edit else None))
                ])
            )
        )
        
    if editing_line_key:
        header_controls.append(
            ft.Container(
                padding=theme.Space.S,
                border_radius=theme.Radius.S,
                bgcolor=ft.Colors.SECONDARY_CONTAINER,
                content=ft.Row([
                    ft.Icon(ft.Icons.EDIT_NOTE, color=ft.Colors.ON_SECONDARY_CONTAINER),
                    ft.Text('در حال ویرایش یک قلم از فاکتور (مقادیر را تغییر داده و بروزرسانی قلم را بزنید)', size=12, color=ft.Colors.ON_SECONDARY_CONTAINER),
                    ft.Container(expand=True),
                    ft.TextButton('لغو ویرایش قلم', on_click=lambda e: _clear_inputs())
                ])
            )
        )

    return ft.Column(spacing=theme.Space.M, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
        *header_controls,
        customer_input, 
        customer_result, 
        payment_type_input,
        *(
            [
                ft.Row(wrap=True, controls=[
                    ft.TextField(
                        label='شماره چک',
                        value=check_number,
                        on_change=lambda e: set_check_number(e.control.value),
                    ),
                    ft.TextField(
                        label='تاریخ سررسید چک (شمسی)',
                        value=check_due_date,
                        hint_text='1405/01/01',
                        on_change=lambda e: set_check_due_date(e.control.value),
                    ),
                ])
            ]
            if payment_type == 'check' else []
        ),
        *(
            [payment_account_input]
            if payment_type in {'cash', 'bank'} and receiving_accounts else []
        ),
        product_input,
        ft.Row(wrap=True, controls=[
            ft.TextField(label=f"مقدار {product.unit if product else ''}", value=qty, keyboard_type=ft.KeyboardType.NUMBER, on_change=(lambda e: set_qty(e.control.value))), 
            ft.TextField(label='قیمت فروش واحد (تومان)', value=sell_price, keyboard_type=ft.KeyboardType.NUMBER, on_change=(lambda e: set_sell_price(e.control.value))),
            ft.TextField(label='درصد تخفیف (%)', value=discount_percent, keyboard_type=ft.KeyboardType.NUMBER, on_change=(lambda e: set_discount_percent(e.control.value)))
        ]), 
        ft.Row(controls=[
            ft.Column(spacing=2, controls=[
                ft.Text(f"جمع این قلم: {money(line_net)}", color=ft.Colors.PRIMARY, weight=ft.FontWeight.BOLD),
                ft.Text(f"قبل تخفیف: {money(line_gross)} · تخفیف: {money(line_disc)}", color=ft.Colors.ON_SURFACE_VARIANT, size=12)
            ]), 
            ft.Container(expand=True), 
            ft.FilledButton(
                'بروزرسانی قلم' if editing_line_key else 'افزودن قلم', 
                icon=ft.Icons.CHECK if editing_line_key else ft.Icons.ADD, 
                on_click=add_line
            )
        ]), 
        ft.Divider(), 
        ft.Text(f"اقلام فاکتور ({len(cart)})", theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD), 
        *(cart_rows or [ft.Text('هنوز قلمی اضافه نشده است.', color=ft.Colors.ON_SURFACE_VARIANT)]), 
        ft.Container(
            padding=theme.Space.M, 
            border_radius=theme.Radius.M, 
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, 
            content=ft.Row(controls=[
                ft.Text('مبلغ قابل پرداخت فاکتور', color=ft.Colors.ON_SURFACE_VARIANT), 
                ft.Container(expand=True), 
                ft.Text(money(invoice_total), theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY)
            ])
        ), 
        ft.FilledButton(
            'ذخیره ویرایش فاکتور' if editing_id else 'ثبت و آماده‌سازی فاکتور', 
            icon=ft.Icons.RECEIPT_LONG, 
            on_click=prepare_invoice, 
            disabled=(
                (not cart)
                or (not customer)
                or (
                    payment_type in {'cash', 'bank'}
                    and bool(receiving_accounts)
                    and not payment_account_id
                )
                or (
                    payment_type == 'bank'
                    and not payment_account_id
                )
                or (
                    payment_type == 'check'
                    and (not check_number or not check_due_date)
                )
            )
        )
    ])

@ft.component
def RecentInvoices(sales, accounts, on_view, on_edit, on_delete):
    grouped = {}
    for sale in sales:
        grouped.setdefault(invoice_key(sale), []).append(sale)
    rows = []
    for key, lines in list(grouped.items())[:30]:
        total_net = sum(x.total for x in lines)
        total_disc = sum(getattr(x, 'discount_amount', 0.0) or 0.0 for x in lines)
        total_profit = sum(getattr(x, 'profit', 0.0) or 0.0 for x in lines)
        total_cost = sum(x.qty * getattr(x, 'buy_price', 0.0) for x in lines)
        profit_pct = (total_profit / total_cost * 100.0) if total_cost > 0 else 0.0
        
        profit_text = f"سود: {money(total_profit)} ({profit_pct:g}%)"
        disc_text = f" · تخفیف: {money(total_disc)}" if total_disc > 0 else ""
        first = lines[0]
        payment_account = next(
            (
                account for account in accounts
                if account.id == getattr(first, 'payment_account_id', None)
            ),
            None,
        )
        payment_kind = getattr(first, 'payment_type', 'cash')
        payment_text = {
            'cash': 'نقدی',
            'bank': 'بانکی',
            'check': 'چکی',
            'credit': 'نسیه',
        }.get(payment_kind, 'نقدی')
        if payment_kind in {'cash', 'bank'} and payment_account:
            payment_text = account_label(payment_account)
        if payment_kind == 'check':
            check_no = getattr(first, 'check_number', '')
            if check_no:
                payment_text += f' · شماره {check_no}'
        
        rows.append(
            ft.Container(
                padding=theme.Space.S, 
                border_radius=theme.Radius.S, 
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, 
                content=ft.Row(controls=[
                    ft.Column(expand=True, spacing=theme.Space.XS, controls=[
                        ft.Text(f"{lines[0].customer_name} · {len(lines)} قلم", weight=ft.FontWeight.W_600), 
                        ft.Text(f"{shamsi_date(lines[0].date)} · جمع: {money(total_net)}{disc_text}", color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Text(f'پرداخت: {payment_text}', color=ft.Colors.ON_SURFACE_VARIANT, size=12),
                        ft.Text(profit_text, color=ft.Colors.PRIMARY, size=12)
                    ]), 
                    ft.IconButton(ft.Icons.RECEIPT_LONG, tooltip='نمایش فاکتور', on_click=(lambda e, items=lines: on_view(items))), 
                    ft.IconButton(ft.Icons.EDIT, tooltip='ویرایش فاکتور', on_click=(lambda e, items=lines: on_edit(items))),
                    ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip='حذف فاکتور', icon_color=ft.Colors.ERROR, on_click=(lambda e, invoice_id=key: on_delete(invoice_id)))
                ])
            )
        )
    return ft.Column(spacing=theme.Space.S, controls=(rows or [empty_message(ft.Icons.RECEIPT_LONG, 'فاکتوری ثبت نشده', 'پس از ثبت فروش، فاکتورها اینجا نمایش داده می‌شوند.')]))

@ft.component
def SalesScreen():
    state = ft.use_context(StateContext)
    invoice, set_invoice = ft.use_state(None)
    editing_lines, set_editing_lines = ft.use_state(None)
    delete_id, set_delete_id = ft.use_state(None)
    send_menu_open, set_send_menu_open = ft.use_state(False)
    
    customer = next((c for c in state.customers if invoice and c.id == invoice[0].customer_id), None)
    phone = customer.phone if customer else ''
    invoice_text = make_invoice_text(
        (invoice or []), phone, state.invoice_message
    )
    
    async def remove_invoice(e=None):
        if await run_action(state.delete_invoice(delete_id)):
            set_delete_id(None)
            show_message('فاکتور حذف شد و موجودی تمام اقلام آن بازگردانده شد')

    async def copy_invoice(e=None):
        try:
            await ft.Clipboard().set(invoice_text)
        except Exception:
            ft.Clipboard().set(invoice_text)
        set_invoice(None)
        show_message('متن فاکتور کپی شد')

    async def share_invoice(e=None):
        set_send_menu_open(False)
        if await run_action(state.share_invoice_text(invoice_text), 'اشتراک‌گذاری فاکتور انجام نشد'):
            show_message('فاکتور برای ارسال آماده شد')

    async def send_sms(e=None):
        set_send_menu_open(False)
        await run_action(state.send_invoice_sms(phone, invoice_text), 'باز کردن برنامهٔ پیامک ممکن نشد؛ متن فاکتور را کپی کنید')

    invoice_dialog = ft.AlertDialog(
        title=ft.Text('فاکتور فروش'), 
        content=ft.Column(height=theme.DIALOG_CONTENT_HEIGHT, scroll=ft.ScrollMode.AUTO, controls=[invoice_preview(invoice, phone, show_profit=True, invoice_message=state.invoice_message) if invoice else ft.Text('')]),
        actions=[
            ft.TextButton('بستن', on_click=(lambda e: set_invoice(None))), 
            ft.OutlinedButton('کپی متن (برای مشتری)', icon=ft.Icons.CONTENT_COPY, on_click=copy_invoice), 
            ft.FilledButton('ارسال', icon=ft.Icons.SHARE, on_click=(lambda e: set_send_menu_open(True)))
        ], 
        on_dismiss=(lambda e: set_invoice(None))
    )
    
    send_sheet = ft.BottomSheet(
        show_drag_handle=True, 
        use_safe_area=True, 
        content=ft.Container(
            padding=theme.Space.L, 
            content=ft.Column(tight=True, spacing=theme.Space.S, controls=[
                ft.Text('ارسال فاکتور به مشتری', theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD), 
                ft.Text('روش ارسال را انتخاب کنید (اطلاعات سود حذف می‌شود)', color=ft.Colors.ON_SURFACE_VARIANT), 
                ft.FilledButton('پیامک به مشتری', icon=ft.Icons.TEXTSMS, on_click=send_sms), 
                ft.OutlinedButton('شبکه‌های اجتماعی و برنامه‌های دیگر', icon=ft.Icons.SHARE, on_click=share_invoice), 
                ft.TextButton('بازگشت به فاکتور', on_click=(lambda e: set_send_menu_open(False)))
            ])
        ), 
        on_dismiss=(lambda e: set_send_menu_open(False))
    )
    
    confirm_dialog = ft.AlertDialog(
        title=ft.Text('حذف فاکتور؟'), 
        content=ft.Text('با حذف فاکتور، موجودی همهٔ اقلام آن برگردانده می‌شود.'), 
        actions=[
            ft.TextButton('انصراف', on_click=(lambda e: set_delete_id(None))), 
            ft.FilledButton('حذف فاکتور', on_click=remove_invoice)
        ], 
        on_dismiss=(lambda e: set_delete_id(None))
    )
    
    ft.use_dialog(invoice_dialog if invoice else None)
    ft.use_dialog(send_sheet if send_menu_open else None)
    ft.use_dialog(confirm_dialog if delete_id else None)
    
    body = ft.Column(
        expand=True, 
        scroll=ft.ScrollMode.AUTO, 
        spacing=theme.Space.M, 
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH, 
        controls=[
            ft.Text('ثبت فاکتور چندقلمی', theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD), 
            InvoiceComposer(
                on_prepared=set_invoice,
                editing_lines=editing_lines,
                on_cancel_edit=lambda: set_editing_lines(None)
            ), 
            ft.Divider(), 
            ft.Text('فاکتورهای اخیر', theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD), 
            RecentInvoices(
                state.sales,
                state.accounts,
                set_invoice,
                set_editing_lines,
                set_delete_id,
            )
        ]
    )
    
    return Screen('فروش و فاکتورها', body, tab='/sales')
