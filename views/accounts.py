from datetime import date
import jdatetime
import flet as ft
import theme
from components.feedback import run_action, show_message
from components.screen import Screen
from components.shop_ui import empty_message, money
from state import StateContext


def _today_shamsi():
    return jdatetime.date.fromgregorian(date=date.today()).strftime('%Y/%m/%d')


def _to_iso(value):
    parts = value.replace('-', '/').split('/')
    return jdatetime.date(
        int(parts[0]), int(parts[1]), int(parts[2])
    ).togregorian().isoformat()


def _account_type(kind):
    return {'cash': 'نقدی', 'bank': 'بانکی', 'credit': 'اعتباری'}.get(kind, kind)


@ft.component
def AccountsScreen():
    state = ft.use_context(StateContext)
    form_open, set_form_open = ft.use_state(False)
    delete_id, set_delete_id = ft.use_state(None)
    editing_id, set_editing_id = ft.use_state(None)
    kind, set_kind = ft.use_state('cash')
    created_date, set_created_date = ft.use_state(_today_shamsi())
    owner_name, set_owner_name = ft.use_state('')
    opening_balance, set_opening_balance = ft.use_state('')
    account_number, set_account_number = ft.use_state('')
    card_number, set_card_number = ft.use_state('')
    iban, set_iban = ft.use_state('')
    description, set_description = ft.use_state('')
    credit_type, set_credit_type = ft.use_state('check')

    def begin_edit(account=None):
        set_editing_id(account.id if account else None)
        set_kind(account.kind if account else 'cash')
        set_created_date(
            jdatetime.date.fromgregorian(
                date=date.fromisoformat(account.created_date)
            ).strftime('%Y/%m/%d')
            if account and account.created_date else _today_shamsi()
        )
        set_owner_name(account.owner_name if account else '')
        set_opening_balance(str(account.opening_balance) if account else '')
        set_account_number(account.account_number if account else '')
        set_card_number(account.card_number if account else '')
        set_iban(account.iban if account else '')
        set_description(account.description if account else '')
        set_credit_type(account.credit_type if account else 'check')
        set_form_open(True)

    async def save(e=None):
        try:
            iso_date = _to_iso(created_date)
            balance = float(opening_balance or 0)
        except (ValueError, TypeError):
            show_message('تاریخ شمسی یا موجودی اولیه را بررسی کنید')
            return
        if await run_action(
            state.save_account(
                kind,
                iso_date,
                owner_name.strip(),
                balance,
                account_number.strip(),
                card_number.strip(),
                iban.strip(),
                description.strip(),
                credit_type if kind == 'credit' else '',
                editing_id,
            )
        ):
            set_form_open(False)

    async def remove(e=None):
        if await run_action(state.delete_account(delete_id)):
            set_delete_id(None)

    type_dropdown = ft.Dropdown(
        label='نوع حساب',
        value=kind,
        options=[
            ft.DropdownOption(key='cash', text='نقدی'),
            ft.DropdownOption(key='bank', text='بانکی'),
            ft.DropdownOption(key='credit', text='اعتباری'),
        ],
        on_select=lambda e: set_kind(e.control.value or 'cash'),
    )
    fields = [
        type_dropdown,
        ft.TextField(
            label='تاریخ افتتاح (شمسی)',
            value=created_date,
            hint_text='1405/01/01',
            on_change=lambda e: set_created_date(e.control.value),
        ),
        ft.TextField(
            label='نام و نام خانوادگی صاحب حساب',
            value=owner_name,
            on_change=lambda e: set_owner_name(e.control.value),
        ),
    ]
    if kind == 'bank':
        fields.extend([
            ft.TextField(label='شماره حساب', value=account_number, on_change=lambda e: set_account_number(e.control.value)),
            ft.TextField(label='شماره کارت', value=card_number, keyboard_type=ft.KeyboardType.NUMBER, on_change=lambda e: set_card_number(e.control.value)),
            ft.TextField(label='شماره شبا', value=iban, on_change=lambda e: set_iban(e.control.value)),
            ft.TextField(label='موجودی اولیه', value=opening_balance, keyboard_type=ft.KeyboardType.NUMBER, on_change=lambda e: set_opening_balance(e.control.value)),
            ft.TextField(label='توضیحات', value=description, multiline=True, min_lines=2, on_change=lambda e: set_description(e.control.value)),
        ])
    elif kind == 'cash':
        fields.extend([
            ft.TextField(label='مبلغ واریزی اولیه', value=opening_balance, keyboard_type=ft.KeyboardType.NUMBER, on_change=lambda e: set_opening_balance(e.control.value)),
        ])
    else:
        fields.extend([
            ft.Dropdown(
                label='نوع اعتبار',
                value=credit_type,
                options=[
                    ft.DropdownOption(key='check', text='چک'),
                    ft.DropdownOption(key='credit', text='نسیه'),
                ],
                on_select=lambda e: set_credit_type(e.control.value or 'check'),
            ),
            ft.TextField(label='توضیحات', value=description, multiline=True, min_lines=2, on_change=lambda e: set_description(e.control.value)),
        ])

    dialog = ft.AlertDialog(
        title=ft.Text('ویرایش حساب' if editing_id else 'افتتاح حساب'),
        content=ft.Column(tight=True, scroll=ft.ScrollMode.AUTO, controls=fields),
        actions=[
            ft.TextButton('انصراف', on_click=lambda e: set_form_open(False)),
            ft.FilledButton('ذخیره حساب', on_click=save),
        ],
        on_dismiss=lambda e: set_form_open(False),
    )
    confirm = ft.AlertDialog(
        title=ft.Text('حذف حساب؟'),
        content=ft.Text('برای حفظ سوابق، فقط حساب با موجودی صفر قابل حذف است.'),
        actions=[
            ft.TextButton('انصراف', on_click=lambda e: set_delete_id(None)),
            ft.FilledButton('حذف', on_click=remove),
        ],
        on_dismiss=lambda e: set_delete_id(None),
    )
    ft.use_dialog(dialog if form_open else None)
    ft.use_dialog(confirm if delete_id else None)

    rows = []
    for account in state.accounts:
        extra = (
            f' · کارت {account.card_number}'
            if account.card_number else ''
        )
        rows.append(
            ft.Container(
                padding=theme.Space.M,
                border_radius=theme.Radius.M,
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                content=ft.Row(
                    controls=[
                        ft.Icon(
                            ft.Icons.ACCOUNT_BALANCE
                            if account.kind == 'bank'
                            else ft.Icons.WALLET
                            if account.kind == 'cash'
                            else ft.Icons.CREDIT_CARD,
                            color=ft.Colors.PRIMARY,
                        ),
                        ft.Column(
                            expand=True,
                            spacing=theme.Space.XS,
                            controls=[
                                ft.Text(
                                    account.owner_name or _account_type(account.kind),
                                    weight=ft.FontWeight.W_600,
                                ),
                                ft.Text(
                                    f'{_account_type(account.kind)}{extra}',
                                    color=ft.Colors.ON_SURFACE_VARIANT,
                                ),
                                ft.Text(
                                    f'موجودی: {money(state.account_balance(account.id))}',
                                    color=ft.Colors.PRIMARY,
                                    weight=ft.FontWeight.BOLD,
                                ),
                            ],
                        ),
                        ft.IconButton(ft.Icons.EDIT, tooltip='ویرایش', on_click=lambda e, item=account: begin_edit(item)),
                        ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip='حذف', icon_color=ft.Colors.ERROR, on_click=lambda e, item=account: set_delete_id(item.id)),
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
                                ft.Text(
                                    money(state.total_account_balances()),
                                    size=24,
                                    weight=ft.FontWeight.BOLD,
                                    color=ft.Colors.PRIMARY,
                                ),
                            ],
                        ),
                        ft.FilledButton('افتتاح حساب', icon=ft.Icons.ADD, on_click=lambda e: begin_edit()),
                    ]
                ),
            ),
            ft.Text('حساب‌های ثبت‌شده', theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD),
            *(rows or [empty_message(ft.Icons.ACCOUNT_BALANCE_WALLET, 'حسابی ثبت نشده', 'حساب نقدی، بانکی یا اعتباری بسازید.')]),
        ],
    )
    return Screen('حساب‌ها', body)
