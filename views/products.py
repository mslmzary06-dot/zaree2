import flet as ft
import theme
from components.feedback import run_action, show_message
from components.screen import Screen
from components.shop_ui import empty_message, money
from models import account_label
from state import StateContext

@ft.component
def ProductsScreen():
    state = ft.use_context(StateContext)
    form_open, set_form_open = ft.use_state(False)
    delete_id, set_delete_id = ft.use_state(None)
    editing_id, set_editing_id = ft.use_state(None)
    name, set_name = ft.use_state('')
    category_id, set_category_id = ft.use_state('')
    unit, set_unit = ft.use_state('عدد')
    qty, set_qty = ft.use_state('')
    buy_price, set_buy_price = ft.use_state('')
    profit_percent, set_profit_percent = ft.use_state('')
    purchase_account_id, set_purchase_account_id = ft.use_state('')
    query, set_query = ft.use_state('')
    purchase_payment_type, set_purchase_payment_type = ft.use_state('cash')
    purchase_check_number, set_purchase_check_number = ft.use_state('')
    purchase_check_due_date, set_purchase_check_due_date = ft.use_state('')
    manage_id, set_manage_id = ft.use_state(None)
    movement_kind, set_movement_kind = ft.use_state('waste')
    movement_qty, set_movement_qty = ft.use_state('')

    cat_map = {c.id: c.name for c in state.categories}
    fixed_units = ['عدد', 'کیلوگرم', 'لیتر']

    def begin_edit(item=None):
        set_editing_id(item.id if item else None)
        set_name(item.name if item else '')
        set_category_id(item.category_id if item else (state.categories[0].id if state.categories else ''))
        set_unit(item.unit if item else 'عدد')
        set_qty(str(item.qty) if item else '')
        set_buy_price(str(item.buy_price) if item else '')
        set_profit_percent(str(item.profit_percent) if item else '')
        set_purchase_account_id(item.purchase_account_id if item else '')
        set_purchase_payment_type(getattr(item, 'purchase_payment_type', 'cash') if item else 'cash')
        set_purchase_check_number(getattr(item, 'purchase_check_number', '') if item else '')
        set_purchase_check_due_date(getattr(item, 'purchase_check_due_date', '') if item else '')
        set_form_open(True)

    visible_products = [
        item
        for item in state.products
        if query.strip().casefold() in (
            f"{item.name} {cat_map.get(item.category_id, '')}"
        ).casefold()
    ]

    async def share_products(e=None):
        if not visible_products:
            show_message('کالایی برای اشتراک‌گذاری پیدا نشد')
            return
        text = 'فهرست کالاهای فروشگاه زارعی\n\n' + '\n'.join(
            f"{item.name} · {cat_map.get(item.category_id, '-')}\n"
            f"موجودی: {item.qty:g} {item.unit} · قیمت فروش: "
            f"{money(item.suggested_price)}"
            for item in visible_products
        )
        await run_action(
            state.share_text(text, 'فهرست کالاهای فروشگاه زارعی'),
            'اشتراک‌گذاری فهرست کالاها انجام نشد',
        )

    try:
        b_price = float(buy_price or 0)
        p_pct = float(profit_percent or 0)
        suggested_preview = b_price * (1 + p_pct / 100.0)
    except ValueError:
        suggested_preview = 0.0

    async def save(e=None):
        if not name.strip() or not category_id:
            show_message('نام کالا و دسته‌بندی را انتخاب کنید')
            return
        try:
            q_val = float(qty or 0)
            bp_val = float(buy_price or 0)
            pp_val = float(profit_percent or 0)
        except ValueError:
            show_message('مقدار، قیمت خرید و درصد سود باید عدد باشند')
            return
        final_unit = (unit or '').strip() or 'عدد'
        if await run_action(
            state.save_product(
                name,
                category_id,
                final_unit,
                q_val,
                bp_val,
                pp_val,
                editing_id,
                purchase_account_id or None,
                purchase_payment_type,
                purchase_check_number,
                purchase_check_due_date,
            )
        ):
            set_form_open(False)

    async def remove(e=None):
        if await run_action(state.delete_product(delete_id)):
            set_delete_id(None)

    cat_dropdown = ft.Dropdown(
        label='دسته‌بندی',
        value=(category_id or None),
        options=[ft.DropdownOption(key=c.id, text=c.name) for c in state.categories],
        on_select=lambda e: set_category_id(e.control.value),
    )

    # منوی کشویی واحدهای ثابت
    unit_dropdown = ft.Dropdown(
        label='واحدهای پرکاربرد',
        value=(unit if unit in fixed_units else None),
        options=[ft.DropdownOption(key=u, text=u) for u in fixed_units],
        on_select=lambda e: set_unit(str(e.control.value) if e.control.value else 'عدد'),
    )
    purchase_accounts = [
        account for account in state.accounts
        if (
            account.kind in {'cash', 'bank'}
            if purchase_payment_type in {'cash', 'bank'}
            else account.kind in {'check', 'credit'}
        )
    ]
    purchase_account_dropdown = ft.Dropdown(
        label='حساب پرداخت‌کنندهٔ خرید کالا',
        value=purchase_account_id or None,
        options=[
            ft.DropdownOption(
                key=account.id,
                text=account_label(account),
            )
            for account in purchase_accounts
        ],
        on_select=lambda e: set_purchase_account_id(e.control.value or ''),
    )

    dialog = ft.AlertDialog(
        title=ft.Text('ویرایش کالا' if editing_id else 'کالای جدید'),
        content=ft.Column(tight=True, scroll=ft.ScrollMode.AUTO, controls=[
            ft.TextField(label='نام کالا', value=name, autofocus=True, on_change=(lambda e: set_name(e.control.value))),
            cat_dropdown,
            ft.Dropdown(
                label='نحوه پرداخت خرید',
                value=purchase_payment_type,
                options=[
                    ft.DropdownOption(key='cash', text='نقدی'),
                    ft.DropdownOption(key='bank', text='بانکی'),
                    ft.DropdownOption(key='check', text='چکی'),
                    ft.DropdownOption(key='credit', text='نسیه'),
                ],
                on_select=lambda e: set_purchase_payment_type(e.control.value or 'cash'),
            ),
            *([purchase_account_dropdown] if purchase_accounts else []),
            *(
                [
                    ft.TextField(
                        label='شماره چک',
                        value=purchase_check_number,
                        on_change=lambda e: set_purchase_check_number(e.control.value),
                    ),
                    ft.TextField(
                        label='تاریخ سررسید چک (میلادی)',
                        value=purchase_check_due_date,
                        hint_text='2027-01-10',
                        on_change=lambda e: set_purchase_check_due_date(e.control.value),
                    ),
                ]
                if purchase_payment_type == 'check' else []
            ),
            unit_dropdown,
            ft.TextField(label='یا واحد دلخواه را تایپ کنید', value=unit, on_change=(lambda e: set_unit(e.control.value))),
            ft.TextField(label='موجودی', value=qty, keyboard_type=ft.KeyboardType.NUMBER, on_change=(lambda e: set_qty(e.control.value))),
            ft.TextField(label='قیمت خرید واحد (تومان)', value=buy_price, keyboard_type=ft.KeyboardType.NUMBER, on_change=(lambda e: set_buy_price(e.control.value))),
            ft.TextField(label='درصد سود پیشنهادی (%)', value=profit_percent, keyboard_type=ft.KeyboardType.NUMBER, on_change=(lambda e: set_profit_percent(e.control.value))),
            ft.Container(
                padding=theme.Space.S,
                border_radius=theme.Radius.S,
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                content=ft.Text(f"قیمت پیشنهادی فروش: {money(suggested_preview)}", weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY),
            )
        ]),
        actions=[
            ft.TextButton('انصراف', on_click=(lambda e: set_form_open(False))),
            ft.FilledButton('ذخیره', on_click=save)
        ],
        on_dismiss=(lambda e: set_form_open(False))
    )

    confirm = ft.AlertDialog(
        title=ft.Text('حذف کالا؟'),
        content=ft.Text('فقط کالای بدون موجودی حذف می‌شود؛ سابقهٔ فروش در فاکتورهای قبلی باقی می‌ماند.'),
        actions=[
            ft.TextButton('انصراف', on_click=(lambda e: set_delete_id(None))),
            ft.FilledButton('حذف', on_click=remove)
        ],
        on_dismiss=(lambda e: set_delete_id(None))
    )

    async def save_movement(e=None):
        try:
            qty_value = float(movement_qty)
        except ValueError:
            show_message('مقدار ضایعات یا کسری باید عدد باشد')
            return
        if await run_action(
            state.record_inventory_movement(
                manage_id, movement_kind, qty_value
            )
        ):
            set_manage_id(None)
            set_movement_qty('')

    managed_product = next(
        (p for p in state.products if p.id == manage_id),
        None,
    )
    managed_stats = (
        state.product_stats(manage_id) if managed_product else None
    )
    movement_dialog = ft.AlertDialog(
        title=ft.Text(
            f'مدیریت کالا: {managed_product.name}'
            if managed_product else 'مدیریت کالا'
        ),
        content=ft.Column(
            tight=True,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Text(
                    f"موجودی: {managed_product.qty:g} {managed_product.unit}"
                    if managed_product else ''
                ),
                ft.Text(
                    f"فروش: {managed_stats['sold_qty']:g} · "
                    f"ضایعات: {managed_stats['waste_qty']:g} · "
                    f"کسری: {managed_stats['shortage_qty']:g}"
                    if managed_stats else ''
                ),
                ft.Text(
                    f"فروش خالص: {money(managed_stats['revenue'])} · "
                    f"سود: {money(managed_stats['profit'])}"
                    if managed_stats else ''
                ),
                ft.Dropdown(
                    label='نوع ثبت',
                    value=movement_kind,
                    options=[
                        ft.DropdownOption(key='waste', text='ضایعات'),
                        ft.DropdownOption(key='shortage', text='کسری'),
                        ft.DropdownOption(key='adjustment', text='اصلاح موجودی'),
                    ],
                    on_select=lambda e: set_movement_kind(e.control.value or 'waste'),
                ),
                ft.TextField(
                    label='مقدار',
                    value=movement_qty,
                    keyboard_type=ft.KeyboardType.NUMBER,
                    on_change=lambda e: set_movement_qty(e.control.value),
                ),
            ],
        ),
        actions=[
            ft.TextButton('بستن', on_click=lambda e: set_manage_id(None)),
            ft.FilledButton('ثبت گردش', on_click=save_movement),
        ],
        on_dismiss=lambda e: set_manage_id(None),
    )

    ft.use_dialog(dialog if form_open else None)
    ft.use_dialog(confirm if delete_id else None)
    ft.use_dialog(movement_dialog if manage_id else None)

    rows = []
    for item in visible_products:
        rows.append(
            ft.Container(
                padding=theme.Space.S,
                border_radius=theme.Radius.S,
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                content=ft.Row(controls=[
                    ft.Icon(ft.Icons.INVENTORY_2, color=ft.Colors.PRIMARY),
                    ft.Column(expand=True, spacing=theme.Space.XS, controls=[
                        ft.Text(f"{item.name} · {cat_map.get(item.category_id, '-')}", weight=ft.FontWeight.W_600),
                        ft.Text(f"موجودی: {item.qty:g} {item.unit} · خرید: {money(item.buy_price)}", color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Text(f"سود: {item.profit_percent:g}% · فروش پیشنهادی: {money(item.suggested_price)}", color=ft.Colors.PRIMARY),
                    ]),
                    ft.IconButton(
                        ft.Icons.ANALYTICS,
                        tooltip='مدیریت ضایعات، کسری و گزارش کالا',
                        on_click=lambda e, item=item: set_manage_id(item.id),
                    ),
                    ft.IconButton(ft.Icons.EDIT, tooltip='ویرایش', on_click=(lambda e, item=item: begin_edit(item))),
                    ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip='حذف', icon_color=ft.Colors.ERROR, on_click=(lambda e, item=item: set_delete_id(item.id)))
                ])
            )
        )

    body = ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=theme.Space.M,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Row(controls=[
                ft.Text(f"{len(visible_products)} کالا", theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD),
                ft.Container(expand=True),
                ft.OutlinedButton(
                    'اشتراک‌گذاری متنی',
                    icon=ft.Icons.SHARE,
                    on_click=share_products,
                ),
                ft.FilledButton('افزودن کالا', icon=ft.Icons.ADD, on_click=(lambda e: begin_edit()))
            ]),
            ft.TextField(
                label='جست‌وجوی کالا',
                prefix_icon=ft.Icons.SEARCH,
                value=query,
                on_change=lambda e: set_query(e.control.value),
            ),
            ft.Divider(),
            *(rows if rows else [
                empty_message(
                    ft.Icons.INVENTORY_2,
                    'کالایی پیدا نشد',
                    'نام کالا یا دسته‌بندی را جست‌وجو کنید.',
                )
            ])
        ]
    )
    return Screen('کالاها', body, tab='/products')
