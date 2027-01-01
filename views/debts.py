from datetime import date

import flet as ft
import jdatetime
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
    if len(parts) != 3:
        raise ValueError('فرمت تاریخ شمسی باید مثل 1405/01/01 باشد')
    return jdatetime.date(
        int(parts[0]), int(parts[1]), int(parts[2])
    ).togregorian().isoformat()


def _shamsi(value):
    try:
        return jdatetime.date.fromgregorian(
            date=date.fromisoformat(value)
        ).strftime('%Y/%m/%d')
    except ValueError:
        return value


@ft.component
def DebtManagementScreen():
    state = ft.use_context(StateContext)
    direction, set_direction = ft.use_state('receivable')
    payment_filter, set_payment_filter = ft.use_state('all')
    selected_debt_id, set_selected_debt_id = ft.use_state(None)
    amount, set_amount = ft.use_state('')
    account_id, set_account_id = ft.use_state('')
    payment_date, set_payment_date = ft.use_state(_today_shamsi())
    description, set_description = ft.use_state('')

    selected_debt = next(
        (debt for debt in state.debts if debt.id == selected_debt_id),
        None,
    )

    def begin_payment(debt):
        set_selected_debt_id(debt.id)
        set_amount('')
        set_account_id(
            next(
                (
                    account.id for account in state.accounts
                    if account.kind == 'cash'
                ),
                next(
                    (
                        account.id for account in state.accounts
                        if account.kind == 'bank'
                    ),
                    '',
                ),
            )
        )
        set_payment_date(_today_shamsi())
        set_description('')

    async def save_payment(e=None):
        try:
            parsed_amount = float(amount)
            iso_date = _to_iso(payment_date)
        except (ValueError, TypeError):
            show_message('مبلغ یا تاریخ پرداخت را بررسی کنید')
            return
        if not account_id:
            show_message('حساب نقدی یا بانکی را انتخاب کنید')
            return
        if await run_action(
            state.record_debt_payment(
                selected_debt_id,
                parsed_amount,
                account_id,
                iso_date,
                description,
            )
        ):
            set_selected_debt_id(None)
            show_message('پرداخت ثبت شد و ماندهٔ بدهی بروزرسانی شد')

    payment_accounts = [
        account for account in state.accounts
        if account.kind in {'cash', 'bank'}
    ]
    account_dropdown = ft.Dropdown(
        label='دریافت / پرداخت از حساب',
        value=account_id or None,
        options=[
            ft.DropdownOption(key=item.id, text=account_label(item))
            for item in payment_accounts
        ],
        on_select=lambda e: set_account_id(e.control.value or ''),
    )
    payment_dialog = ft.AlertDialog(
        title=ft.Text(
            f'ثبت پرداخت: {selected_debt.person_name}'
            if selected_debt else 'ثبت پرداخت'
        ),
        content=ft.Column(
            tight=True,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Text(
                    f'ماندهٔ بدهی: {money(state.debt_remaining(selected_debt))}'
                    if selected_debt else ''
                ),
                ft.TextField(
                    label='مبلغ پرداخت (تومان)',
                    value=amount,
                    keyboard_type=ft.KeyboardType.NUMBER,
                    on_change=lambda e: set_amount(e.control.value),
                ),
                account_dropdown,
                ft.TextField(
                    label='تاریخ پرداخت (شمسی)',
                    value=payment_date,
                    hint_text='1405/01/01',
                    on_change=lambda e: set_payment_date(e.control.value),
                ),
                ft.TextField(
                    label='توضیحات',
                    value=description,
                    on_change=lambda e: set_description(e.control.value),
                ),
            ],
        ),
        actions=[
            ft.TextButton(
                'انصراف',
                on_click=lambda e: set_selected_debt_id(None),
            ),
            ft.FilledButton('ثبت پرداخت', on_click=save_payment),
        ],
        on_dismiss=lambda e: set_selected_debt_id(None),
    )
    ft.use_dialog(payment_dialog if selected_debt_id else None)

    filter_options = [
        ft.DropdownOption(key='all', text='همهٔ بدهی‌ها'),
        ft.DropdownOption(key='credit', text='نسیه'),
        ft.DropdownOption(key='check', text='چک'),
    ]
    debts = [
        debt for debt in state.open_debts(
            direction,
            None if payment_filter == 'all' else payment_filter,
        )
    ]
    debts.sort(key=lambda debt: (debt.check_due_date or debt.date, debt.date))

    rows = []
    for debt in debts:
        remaining = state.debt_remaining(debt)
        paid = state.debt_paid(debt.id)
        history = [
            payment for payment in state.debt_payments
            if payment.debt_id == debt.id
        ]
        payment_label = 'چک' if debt.payment_type == 'check' else 'نسیه'
        details = [
            ft.Text(
                f'{payment_label} · ثبت‌شده: {_shamsi(debt.date)} · '
                f'اصل بدهی: {money(debt.amount)}',
                color=ft.Colors.ON_SURFACE_VARIANT,
                size=12,
            ),
            ft.Text(
                f'پرداخت‌شده: {money(paid)} · مانده: {money(remaining)}',
                color=ft.Colors.PRIMARY,
                weight=ft.FontWeight.W_600,
            ),
        ]
        if debt.check_number:
            details.append(
                ft.Text(
                    f'شماره چک: {debt.check_number} · سررسید: '
                    f'{_shamsi(debt.check_due_date)}',
                    color=ft.Colors.ERROR,
                    size=12,
                )
            )
        if history:
            details.append(
                ft.Text(
                    'سوابق پرداخت: ' + '، '.join(
                        f'{_shamsi(payment.date)}: {money(payment.amount)}'
                        for payment in history
                    ),
                    color=ft.Colors.ON_SURFACE_VARIANT,
                    size=12,
                )
            )
        rows.append(
            ft.Container(
                padding=theme.Space.M,
                border_radius=theme.Radius.M,
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                content=ft.Row(
                    controls=[
                        ft.Icon(
                            ft.Icons.ARROW_DOWNWARD
                            if direction == 'receivable'
                            else ft.Icons.ARROW_UPWARD,
                            color=(
                                ft.Colors.PRIMARY
                                if direction == 'receivable'
                                else ft.Colors.ERROR
                            ),
                        ),
                        ft.Column(
                            expand=True,
                            spacing=theme.Space.XS,
                            controls=[
                                ft.Text(
                                    debt.person_name,
                                    weight=ft.FontWeight.W_600,
                                ),
                                ft.Text(debt.description),
                                *details,
                            ],
                        ),
                        ft.FilledButton(
                            'ثبت پرداخت',
                            icon=ft.Icons.PAYMENTS,
                            on_click=lambda e, item=debt: begin_payment(item),
                        ),
                    ],
                ),
            )
        )

    receivable_total = state.debt_total('receivable')
    payable_total = state.debt_total('payable')
    check_reminders = state.upcoming_checks(1)
    body = ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=theme.Space.M,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Row(
                wrap=True,
                controls=[
                    ft.Container(
                        expand=True,
                        padding=theme.Space.M,
                        bgcolor=ft.Colors.PRIMARY_CONTAINER,
                        border_radius=theme.Radius.M,
                        content=ft.Column(
                            controls=[
                                ft.Text('بدهی مشتریان'),
                                ft.Text(
                                    money(receivable_total),
                                    size=20,
                                    weight=ft.FontWeight.BOLD,
                                ),
                            ]
                        ),
                    ),
                    ft.Container(
                        expand=True,
                        padding=theme.Space.M,
                        bgcolor=ft.Colors.ERROR_CONTAINER,
                        border_radius=theme.Radius.M,
                        content=ft.Column(
                            controls=[
                                ft.Text('بدهی به دیگران'),
                                ft.Text(
                                    money(payable_total),
                                    size=20,
                                    weight=ft.FontWeight.BOLD,
                                ),
                            ]
                        ),
                    ),
                ],
            ),
            *(
                [
                    ft.Container(
                        padding=theme.Space.S,
                        bgcolor=ft.Colors.TERTIARY_CONTAINER,
                        border_radius=theme.Radius.S,
                        content=ft.Text(
                            f'{len(check_reminders)} چک تا فردا سررسید می‌شود؛ '
                            'برای مشاهده، فیلتر چک را انتخاب کنید.'
                        ),
                    )
                ]
                if check_reminders else []
            ),
            ft.Dropdown(
                label='نوع بدهی',
                value=direction,
                options=[
                    ft.DropdownOption(key='receivable', text='از مشتریان دریافتنی'),
                    ft.DropdownOption(key='payable', text='به فروشندگان پرداختنی'),
                ],
                on_select=lambda e: set_direction(
                    e.control.value or 'receivable'
                ),
            ),
            ft.Dropdown(
                label='روش پرداخت',
                value=payment_filter,
                options=filter_options,
                on_select=lambda e: set_payment_filter(
                    e.control.value or 'all'
                ),
            ),
            ft.Text(
                f'{len(debts)} مورد باز',
                theme_style=theme.Text.TITLE,
                weight=ft.FontWeight.BOLD,
            ),
            *(
                rows or [
                    empty_message(
                        ft.Icons.PAYMENTS,
                        'بدهی بازی وجود ندارد',
                        'بدهی‌های نسیه و چکی ثبت‌شده در اینجا نمایش داده می‌شوند.',
                    )
                ]
            ),
        ],
    )
    return Screen('مدیریت بدهی‌ها', body)
