import flet as ft
from datetime import date
import theme
import logging
import jdatetime
from urllib.error import URLError
from components.feedback import run_action, show_message
from components.screen import Screen
from components.shop_ui import empty_message, money
from models import account_label
from state import StateContext

log = logging.getLogger('app.views.products')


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
    purchase_person_name, set_purchase_person_name = ft.use_state('')
    image_results, set_image_results = ft.use_state([])
    image_url, set_image_url = ft.use_state('')
    image_page_url, set_image_page_url = ft.use_state('')
    image_credit, set_image_credit = ft.use_state('')
    manage_id, set_manage_id = ft.use_state(None)
    movement_kind, set_movement_kind = ft.use_state('waste')
    movement_qty, set_movement_qty = ft.use_state('')
    movement_description, set_movement_description = ft.use_state('')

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
        set_purchase_check_due_date(
            _check_date_to_shamsi(
                getattr(item, 'purchase_check_due_date', '')
            )
            if item else ''
        )
        last_purchase = next(
            (
                purchase for purchase in reversed(state.product_purchases)
                if item and purchase.product_id == item.id
            ),
            None,
        )
        set_purchase_person_name(last_purchase.person_name if last_purchase else '')
        set_image_url(item.image_url if item else '')
        set_image_page_url(item.image_page_url if item else '')
        set_image_credit(item.image_credit if item else '')
        set_image_results([])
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
            check_due_iso = (
                _check_date_to_iso(purchase_check_due_date)
                if purchase_payment_type == 'check' else ''
            )
        except ValueError:
            show_message('مقدار، قیمت یا تاریخ سررسید چک را بررسی کنید')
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
                check_due_iso,
                purchase_person_name,
                image_url,
                image_page_url,
                image_credit,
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
    purchase_accounts = state.payment_accounts(purchase_payment_type)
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

    async def search_images(e=None):
        try:
            results = await state.search_product_images(name)
        except (OSError, URLError, ValueError):
            log.exception('Product image search failed')
            show_message('جست‌وجوی تصویر انجام نشد؛ اتصال اینترنت را بررسی کنید')
            return
        set_image_results(results)
        if not results:
            show_message('تصویری برای این نام پیدا نشد')

    async def select_image(result):
        set_image_url(result['image_url'])
        set_image_page_url(result['page_url'])
        set_image_credit(result['credit'])
        set_image_results([])
        if editing_id and await run_action(
            state.save_product_image(
                editing_id, result['image_url'], result['page_url'],
                result['credit'],
            ),
            'ذخیرهٔ تصویر کالا انجام نشد',
        ):
            show_message('تصویر کالا ذخیره شد')

    async def remove_image(e=None):
        set_image_url('')
        set_image_page_url('')
        set_image_credit('')
        if editing_id:
            await run_action(
                state.save_product_image(editing_id, ''),
                'حذف تصویر کالا انجام نشد',
            )

    image_result_controls = [
        ft.Container(
            padding=theme.Space.S,
            border_radius=theme.Radius.S,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            content=ft.Row(
                controls=[
                    ft.Image(
                        src=result['image_url'],
                        width=64,
                        height=64,
                        fit=ft.BoxFit.COVER,
                    ),
                    ft.Column(
                        expand=True,
                        controls=[
                            ft.Text(result['title'], max_lines=2),
                            ft.Text(
                                result['credit'] or 'Wikimedia Commons',
                                size=11,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                        ],
                    ),
                    ft.TextButton(
                        'انتخاب',
                        on_click=lambda e, item=result: select_image(item),
                    ),
                ],
            ),
        )
        for result in image_results
    ]

    dialog = ft.AlertDialog(
        title=ft.Text('ویرایش کالا' if editing_id else 'کالای جدید'),
        content=ft.Column(tight=True, scroll=ft.ScrollMode.AUTO, controls=[
            ft.TextField(label='نام کالا', value=name, autofocus=True, on_change=(lambda e: set_name(e.control.value))),
            ft.Row(controls=[
                ft.OutlinedButton(
                    'جست‌وجوی عکس در اینترنت',
                    icon=ft.Icons.IMAGE_SEARCH,
                    on_click=search_images,
                ),
                *(
                    [ft.TextButton('حذف عکس', on_click=remove_image)]
                    if image_url else []
                ),
            ]),
            *(
                [
                    ft.Row(controls=[
                        ft.Image(
                            src=image_url, width=72, height=72,
                            fit=ft.BoxFit.COVER,
                        ),
                        ft.Text(image_credit or 'تصویر انتخاب‌شده'),
                    ])
                ]
                if image_url else []
            ),
            *image_result_controls,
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
                on_select=lambda e: (
                    set_purchase_payment_type(e.control.value or 'cash'),
                    set_purchase_account_id(''),
                    set_purchase_check_number(''),
                    set_purchase_check_due_date(''),
                ),
            ),
            *(
                [purchase_account_dropdown]
                if purchase_accounts and purchase_payment_type in {'cash', 'bank'}
                else []
            ),
            *(
                [
                    ft.TextField(
                        label='فروشنده / طرف حساب',
                        value=purchase_person_name,
                        on_change=lambda e: set_purchase_person_name(e.control.value),
                    )
                ]
                if purchase_payment_type in {'check', 'credit'} else []
            ),
            *(
                [
                    ft.TextField(
                        label='شماره چک',
                        value=purchase_check_number,
                        on_change=lambda e: set_purchase_check_number(e.control.value),
                    ),
                    ft.TextField(
                        label='تاریخ سررسید چک (شمسی)',
                        value=purchase_check_due_date,
                        hint_text='1405/01/01',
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
                manage_id,
                movement_kind,
                qty_value,
                description=movement_description,
            )
        ):
            set_manage_id(None)
            set_movement_qty('')
            set_movement_description('')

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
                    f"سود پس از ضایعات و کسری: "
                    f"{money(managed_stats['profit'])}"
                    if managed_stats else ''
                ),
                ft.Text(
                    f"هزینهٔ ضایعات: {money(managed_stats['waste_cost'])} · "
                    f"هزینهٔ کسری: {money(managed_stats['shortage_cost'])}"
                    if managed_stats else ''
                ),
                *[
                    ft.Text(
                        f"{movement.date} · "
                        f"{'ضایعات' if movement.kind == 'waste' else 'کسری'} "
                        f"{movement.qty:g} {managed_product.unit}"
                        + (f' · {movement.description}' if movement.description else ''),
                        size=12,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    )
                    for movement in state.inventory_movements
                    if managed_product
                    and movement.product_id == managed_product.id
                ],
                ft.Dropdown(
                    label='نوع ثبت',
                    value=movement_kind,
                    options=[
                        ft.DropdownOption(key='waste', text='ضایعات'),
                        ft.DropdownOption(key='shortage', text='کسری'),
                    ],
                    on_select=lambda e: set_movement_kind(e.control.value or 'waste'),
                ),
                ft.TextField(
                    label='مقدار',
                    value=movement_qty,
                    keyboard_type=ft.KeyboardType.NUMBER,
                    on_change=lambda e: set_movement_qty(e.control.value),
                ),
                ft.TextField(
                    label='توضیحات',
                    value=movement_description,
                    on_change=lambda e: set_movement_description(e.control.value),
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
                    ft.Image(
                        src=item.image_url,
                        width=60,
                        height=60,
                        fit=ft.BoxFit.COVER,
                    )
                    if item.image_url
                    else ft.Icon(ft.Icons.INVENTORY_2, color=ft.Colors.PRIMARY),
                    ft.Column(expand=True, spacing=theme.Space.XS, controls=[
                        ft.Text(f"{item.name} · {cat_map.get(item.category_id, '-')}", weight=ft.FontWeight.W_600),
                        ft.Text(f"موجودی: {item.qty:g} {item.unit} · خرید: {money(item.buy_price)}", color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Text(f"سود: {item.profit_percent:g}% · فروش پیشنهادی: {money(item.suggested_price)}", color=ft.Colors.PRIMARY),
                        *(
                            [
                                ft.Text(
                                    item.image_credit,
                                    size=11,
                                    color=ft.Colors.ON_SURFACE_VARIANT,
                                )
                            ]
                            if item.image_credit else []
                        ),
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
