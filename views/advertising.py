from urllib.parse import quote
import logging
import flet as ft
import theme
from components.feedback import run_action, show_message
from components.screen import Screen
from components.shop_ui import money
from state import StateContext

log = logging.getLogger(__name__)


@ft.component
def AdvertisingScreen():
    state = ft.use_context(StateContext)
    text, set_text = ft.use_state(state.advertisement_text)
    selected_products, set_selected_products = ft.use_state(
        list(state.advertisement_product_ids)
    )
    selected_customers, set_selected_customers = ft.use_state([])
    product_query, set_product_query = ft.use_state('')
    customer_query, set_customer_query = ft.use_state('')

    products = [
        item
        for item in state.products
        if product_query.strip().casefold() in item.name.casefold()
    ]
    customers = [
        item
        for item in state.customers
        if customer_query.strip().casefold()
        in f'{item.name} {item.phone} {item.sub_id}'.casefold()
    ]

    def toggle_product(product_id, checked):
        if checked:
            if product_id not in selected_products:
                set_selected_products([*selected_products, product_id])
        else:
            set_selected_products(
                [item for item in selected_products if item != product_id]
            )

    def toggle_customer(customer_id, checked):
        if checked:
            if customer_id not in selected_customers:
                set_selected_customers([*selected_customers, customer_id])
        else:
            set_selected_customers(
                [item for item in selected_customers if item != customer_id]
            )

    def select_all_customers(e=None):
        set_selected_customers([item.id for item in state.customers])

    def add_selected_products(e=None):
        selected = [
            item for item in state.products if item.id in selected_products
        ]
        if not selected:
            show_message('ابتدا کالاهای موردنظر را انتخاب کنید')
            return
        product_lines = [
            f'• {item.name} — قیمت: {money(item.suggested_price)}'
            for item in selected
        ]
        addition = 'محصولات پیشنهادی:\n' + '\n'.join(product_lines)
        set_text(f'{text.rstrip()}\n\n{addition}'.strip())

    async def save_draft(e=None):
        if await run_action(
            state.save_advertisement(text, selected_products),
            'ذخیرهٔ پیش‌نویس تبلیغ انجام نشد',
        ):
            show_message('پیش‌نویس تبلیغ ذخیره شد')

    async def share_text(e=None):
        if not text.strip():
            show_message('متن تبلیغ را بنویسید')
            return
        try:
            await ft.Share().share_text(
                text,
                title='تبلیغ فروشگاه زارعی',
                subject='تبلیغ فروشگاه زارعی',
            )
        except Exception:
            log.exception('Could not share advertisement text')
            show_message('اشتراک‌گذاری تبلیغ انجام نشد')

    async def share_file(e=None):
        if not text.strip():
            show_message('متن تبلیغ را بنویسید')
            return
        try:
            await ft.Share().share_files(
                [
                    ft.ShareFile.from_bytes(
                        text.encode('utf-8'),
                        mime_type='text/plain',
                        name='تبلیغ-فروشگاه-زارعی.txt',
                    )
                ],
                title='فایل تبلیغ فروشگاه زارعی',
            )
        except Exception:
            log.exception('Could not share advertisement file')
            show_message('اشتراک‌گذاری فایل تبلیغ انجام نشد')

    async def open_sms(e=None):
        recipients = [
            item.phone for item in state.customers
            if item.id in selected_customers and item.phone.strip()
        ]
        if not recipients:
            show_message('مخاطبانی که شماره موبایل دارند انتخاب کنید')
            return
        if not text.strip():
            show_message('متن تبلیغ را بنویسید')
            return
        try:
            phone_list = ','.join(recipients)
            await ft.UrlLauncher().launch_url(
                f'sms:{phone_list}?body={quote(text)}'
            )
        except Exception:
            log.exception('Could not open SMS composer for ad recipients')
            show_message('بازکردن پیامک ممکن نشد؛ متن را اشتراک‌گذاری کنید')

    product_rows = [
        ft.Checkbox(
            label=f'{item.name} · {money(item.suggested_price)}',
            value=item.id in selected_products,
            on_change=lambda e, item_id=item.id: toggle_product(
                item_id, bool(e.control.value)
            ),
        )
        for item in products
    ]
    customer_rows = [
        ft.Checkbox(
            label=f'{item.name} · {item.phone}',
            value=item.id in selected_customers,
            on_change=lambda e, item_id=item.id: toggle_customer(
                item_id, bool(e.control.value)
            ),
        )
        for item in customers
    ]

    body = ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=theme.Space.M,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Container(
                padding=theme.Space.L,
                border_radius=theme.Radius.M,
                bgcolor=ft.Colors.PRIMARY_CONTAINER,
                content=ft.Column(
                    controls=[
                        ft.Text('ساخت تبلیغ', theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD),
                        ft.Text(
                            'متن را بنویسید، کالاها و مخاطبان را انتخاب کنید و پیش از ارسال ویرایش نهایی را انجام دهید.',
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                    ]
                ),
            ),
            ft.TextField(
                label='متن تبلیغ',
                value=text,
                multiline=True,
                min_lines=4,
                max_lines=10,
                on_change=lambda e: set_text(e.control.value),
            ),
            ft.Row(
                wrap=True,
                controls=[
                    ft.OutlinedButton('افزودن کالاهای انتخاب‌شده', icon=ft.Icons.ADD_SHOPPING_CART, on_click=add_selected_products),
                    ft.FilledButton('ذخیره پیش‌نویس', icon=ft.Icons.SAVE, on_click=save_draft),
                ],
            ),
            ft.Divider(),
            ft.Text('انتخاب کالاها', theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD),
            ft.TextField(
                label='جست‌وجوی کالا',
                prefix_icon=ft.Icons.SEARCH,
                value=product_query,
                on_change=lambda e: set_product_query(e.control.value),
            ),
            *(product_rows or [ft.Text('کالایی پیدا نشد.', color=ft.Colors.ON_SURFACE_VARIANT)]),
            ft.Divider(),
            ft.Row(
                controls=[
                    ft.Text('انتخاب مخاطبان', theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD, expand=True),
                    ft.Text(f'{len(selected_customers)} انتخاب‌شده', color=ft.Colors.PRIMARY),
                    ft.TextButton('انتخاب همه', on_click=select_all_customers),
                    ft.TextButton('پاک‌کردن انتخاب', on_click=lambda e: set_selected_customers([])),
                ]
            ),
            ft.TextField(
                label='جست‌وجوی مخاطب',
                prefix_icon=ft.Icons.SEARCH,
                value=customer_query,
                on_change=lambda e: set_customer_query(e.control.value),
            ),
            *(customer_rows or [ft.Text('مخاطبی پیدا نشد.', color=ft.Colors.ON_SURFACE_VARIANT)]),
            ft.Divider(),
            ft.Row(
                wrap=True,
                controls=[
                    ft.FilledButton('ارسال به پیام‌رسان‌ها', icon=ft.Icons.SHARE, on_click=share_text),
                    ft.OutlinedButton('اشتراک‌گذاری فایل متنی', icon=ft.Icons.ATTACH_FILE, on_click=share_file),
                    ft.OutlinedButton('آماده‌سازی پیامک مخاطبان', icon=ft.Icons.TEXTSMS, on_click=open_sms),
                ],
            ),
            ft.Text(
                'ارسال پیامک پس از بازشدن برنامهٔ پیامک، نیازمند تأیید و ارسال شماست.',
                color=ft.Colors.ON_SURFACE_VARIANT,
                size=12,
            ),
        ],
    )
    return Screen('تبلیغات', body)
