from datetime import date
import jdatetime
import flet as ft
import theme
from components.feedback import run_action, show_message
from components.screen import Screen
from components.shop_ui import empty_message, money
from models import account_label
from state import StateContext


def _today_shamsi():
    return jdatetime.date.fromgregorian(date=date.today()).strftime('%Y/%m/%d')


def _to_iso(value):
    parts = value.replace('-', '/').split('/')
    return jdatetime.date(
        int(parts[0]), int(parts[1]), int(parts[2])
    ).togregorian().isoformat()


@ft.component
def CapitalScreen():
    state = ft.use_context(StateContext)
    form_open, set_form_open = ft.use_state(False)
    delete_id, set_delete_id = ft.use_state(None)
    editing_id, set_editing_id = ft.use_state(None)
    direction, set_direction = ft.use_state('in')
    entry_date, set_entry_date = ft.use_state(_today_shamsi())
    account_id, set_account_id = ft.use_state('')
    amount, set_amount = ft.use_state('')
    person, set_person = ft.use_state('')
    description, set_description = ft.use_state('')

    def begin_edit(entry=None):
        set_editing_id(entry.id if entry else None)
        set_direction(entry.direction if entry else 'in')
        set_entry_date(
            jdatetime.date.fromgregorian(
                date=date.fromisoformat(entry.date)
            ).strftime('%Y/%m/%d')
            if entry else _today_shamsi()
        )
        set_account_id(entry.account_id if entry else '')
        set_amount(str(entry.amount) if entry else '')
        set_person(entry.person if entry else '')
        set_description(entry.description if entry else '')
        set_form_open(True)

    async def save(e=None):
        try:
            iso_date = _to_iso(entry_date)
            parsed_amount = float(amount or 0)
        except (ValueError, TypeError):
            show_message('تاریخ شمسی یا مبلغ را بررسی کنید')
            return
        if not account_id:
            show_message('حساب را انتخاب کنید')
            return
        if await run_action(
            state.save_capital_entry(
                account_id,
                direction,
                parsed_amount,
                iso_date,
                person.strip(),
                description.strip(),
                editing_id,
            )
        ):
            set_form_open(False)

    async def remove(e=None):
        if await run_action(state.delete_capital_entry(delete_id)):
            set_delete_id(None)

    account_dropdown = ft.Dropdown(
        label='حساب',
        value=account_id or None,
        options=[
            ft.DropdownOption(
                key=account.id,
                text=account_label(account),
            )
            for account in state.accounts
        ],
        on_select=lambda e: set_account_id(e.control.value or ''),
    )
    direction_dropdown = ft.Dropdown(
        label='نوع گردش',
        value=direction,
        options=[
            ft.DropdownOption(key='in', text='واریز'),
            ft.DropdownOption(key='out', text='برداشت'),
        ],
        on_select=lambda e: set_direction(e.control.value or 'in'),
    )
    dialog = ft.AlertDialog(
        title=ft.Text('ویرایش گردش' if editing_id else 'ثبت گردش سرمایه'),
        content=ft.Column(
            tight=True,
            controls=[
                direction_dropdown,
                ft.TextField(label='تاریخ (شمسی)', value=entry_date, hint_text='1405/01/01', on_change=lambda e: set_entry_date(e.control.value)),
                ft.TextField(label='مبلغ (تومان)', value=amount, keyboard_type=ft.KeyboardType.NUMBER, on_change=lambda e: set_amount(e.control.value)),
                account_dropdown,
                ft.TextField(label='انجام‌شده توسط', value=person, on_change=lambda e: set_person(e.control.value)),
                ft.TextField(label='توضیحات', value=description, multiline=True, min_lines=2, on_change=lambda e: set_description(e.control.value)),
            ],
        ),
        actions=[
            ft.TextButton('انصراف', on_click=lambda e: set_form_open(False)),
            ft.FilledButton('ذخیره', on_click=save),
        ],
        on_dismiss=lambda e: set_form_open(False),
    )
    confirm = ft.AlertDialog(
        title=ft.Text('حذف گردش؟'),
        content=ft.Text('این گردش از سوابق دستی حذف می‌شود و موجودی دوباره محاسبه خواهد شد.'),
        actions=[
            ft.TextButton('انصراف', on_click=lambda e: set_delete_id(None)),
            ft.FilledButton('حذف', on_click=remove),
        ],
        on_dismiss=lambda e: set_delete_id(None),
    )
    ft.use_dialog(dialog if form_open else None)
    ft.use_dialog(confirm if delete_id else None)

    account_balances = [
        ft.Container(
            padding=theme.Space.S,
            border_radius=theme.Radius.S,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            content=ft.Row(
                controls=[
                    ft.Text(account_label(account), expand=True),
                    ft.Text(
                        money(state.account_balance(account.id)),
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.PRIMARY,
                    ),
                ]
            ),
        )
        for account in state.accounts
    ]

    entries = sorted(
        state.capital_entries,
        key=lambda item: (item.date, item.id),
        reverse=True,
    )
    rows = []
    for entry in entries:
        sign = '+' if entry.direction == 'in' else '−'
        color = ft.Colors.PRIMARY if entry.direction == 'in' else ft.Colors.ERROR
        rows.append(
            ft.Container(
                padding=theme.Space.S,
                border_radius=theme.Radius.S,
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                content=ft.Row(
                    controls=[
                        ft.Icon(
                            ft.Icons.ADD_CIRCLE_OUTLINE
                            if entry.direction == 'in'
                            else ft.Icons.REMOVE_CIRCLE_OUTLINE,
                            color=color,
                        ),
                        ft.Column(
                            expand=True,
                            spacing=theme.Space.XS,
                            controls=[
                                ft.Text(entry.description or ('واریز' if entry.direction == 'in' else 'برداشت'), weight=ft.FontWeight.W_600),
                                ft.Text(
                                    f'{entry.date} · {entry.account_name}'
                                    + (f' · {entry.person}' if entry.person else ''),
                                    color=ft.Colors.ON_SURFACE_VARIANT,
                                    size=12,
                                ),
                            ],
                        ),
                        ft.Text(f'{sign}{money(entry.amount)}', color=color, weight=ft.FontWeight.BOLD),
                        *(
                            [
                                ft.IconButton(ft.Icons.EDIT, tooltip='ویرایش', on_click=lambda e, item=entry: begin_edit(item)),
                                ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip='حذف', icon_color=ft.Colors.ERROR, on_click=lambda e, item=entry: set_delete_id(item.id)),
                            ]
                            if entry.entry_type == 'manual'
                            else []
                        ),
                    ]
                ),
            )
        )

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
                content=ft.Row(
                    controls=[
                        ft.Column(
                            expand=True,
                            controls=[
                                ft.Text('جمع موجودی حساب‌ها'),
                                ft.Text(money(state.total_account_balances()), size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.PRIMARY),
                            ],
                        ),
                        ft.FilledButton('ثبت واریز / برداشت', icon=ft.Icons.SWAP_VERT, on_click=lambda e: begin_edit()),
                    ]
                ),
            ),
            ft.Text('موجودی حساب‌ها', theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD),
            *(account_balances or [empty_message(ft.Icons.ACCOUNT_BALANCE, 'حسابی موجود نیست', 'ابتدا از منوی حساب‌ها یک حساب بسازید.')]),
            ft.Divider(),
            ft.Text('گردش سرمایه', theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD),
            *(rows or [empty_message(ft.Icons.SWAP_VERT, 'گردشی ثبت نشده', 'واریزها و برداشت‌ها در این بخش نمایش داده می‌شوند.')]),
        ],
    )
    return Screen('مدیریت سرمایه', body)
