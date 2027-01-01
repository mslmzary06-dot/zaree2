import flet as ft
import theme
import jdatetime
from datetime import date
from components.feedback import run_action, show_message
from components.screen import Screen
from components.shop_ui import empty_message, money
from models import account_label
from state import StateContext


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
def ExpensesScreen():
    state = ft.use_context(StateContext)
    form_open, set_form_open = ft.use_state(False)
    delete_id, set_delete_id = ft.use_state(None)
    editing_id, set_editing_id = ft.use_state(None)
    
    # فیلدها
    title, set_title = ft.use_state('')
    amount, set_amount = ft.use_state('')
    account_id, set_account_id = ft.use_state('')
    payment_type, set_payment_type = ft.use_state('cash')
    check_number, set_check_number = ft.use_state('')
    check_due_date, set_check_due_date = ft.use_state('')
    person_name, set_person_name = ft.use_state('')
    
    # تاریخ پیش‌فرض شمسی
    today_shamsi = jdatetime.date.fromgregorian(date=date.today()).strftime("%Y/%m/%d")
    exp_date, set_exp_date = ft.use_state(today_shamsi)

    def begin_edit(item=None):
        set_editing_id(item.id if item else None)
        set_title(item.title if item else '')
        set_amount(str(item.amount) if item else '')
        set_account_id(item.account_id if item else '')
        set_payment_type(getattr(item, 'payment_type', 'cash') if item else 'cash')
        set_check_number(getattr(item, 'check_number', '') if item else '')
        set_check_due_date(
            _check_date_to_shamsi(getattr(item, 'check_due_date', ''))
            if item else ''
        )
        set_person_name(getattr(item, 'person_name', '') if item else '')
        
        # تبدیل تاریخ میلادی ذخیره شده به شمسی برای نمایش در فرم
        if item and item.date:
            try:
                g_date = date.fromisoformat(item.date)
                shamsi_date = jdatetime.date.fromgregorian(date=g_date).strftime("%Y/%m/%d")
                set_exp_date(shamsi_date)
            except:
                set_exp_date(item.date)
        else:
            set_exp_date(today_shamsi)
            
        set_form_open(True)

    async def save(e=None):
        if not title or not amount:
            show_message('عنوان و مبلغ را وارد کنید')
            return
            
        try:
            amt = float(amount)
        except ValueError:
            show_message('مبلغ باید عدد باشد')
            return
            
        # تبدیل تاریخ شمسی وارد شده به میلادی برای ذخیره در دیتابیس
        try:
            parts = exp_date.replace('-', '/').split('/')
            s_year, s_month, s_day = int(parts[0]), int(parts[1]), int(parts[2])
            g_date = jdatetime.date(s_year, s_month, s_day).togregorian()
            final_date = g_date.isoformat()
            final_check_due_date = (
                _check_date_to_iso(check_due_date)
                if payment_type == 'check' else ''
            )
        except (ValueError, IndexError):
            show_message('تاریخ شمسی یا تاریخ سررسید چک را بررسی کنید')
            return

        if await run_action(
            state.save_expense(
                title,
                amt,
                final_date,
                editing_id,
                account_id or None,
                payment_type,
                check_number,
                final_check_due_date,
                person_name,
            )
        ):
            set_form_open(False)

    async def remove(e=None):
        if await run_action(state.delete_expense(delete_id)):
            set_delete_id(None)
            show_message('هزینه حذف شد')

    payable_accounts = state.payment_accounts(payment_type)
    account_dropdown = ft.Dropdown(
        label='پرداخت از حساب',
        value=account_id or None,
        options=[
            ft.DropdownOption(
                key=item.id,
                text=account_label(item),
            )
            for item in payable_accounts
        ],
        on_select=lambda e: set_account_id(e.control.value or ''),
    )
    payment_dropdown = ft.Dropdown(
        label='روش پرداخت',
        value=payment_type,
        options=[
            ft.DropdownOption(key='cash', text='نقدی'),
            ft.DropdownOption(key='bank', text='بانکی'),
            ft.DropdownOption(key='check', text='چکی'),
            ft.DropdownOption(key='credit', text='نسیه'),
        ],
        on_select=lambda e: (
            set_payment_type(e.control.value or 'cash'),
            set_account_id(''),
            set_check_number(''),
            set_check_due_date(''),
        ),
    )

    dialog = ft.AlertDialog(
        title=ft.Text('ویرایش هزینه' if editing_id else 'ثبت هزینه جدید'), 
        content=ft.Column(tight=True, controls=[
            ft.TextField(label='عنوان هزینه (مثلا قبض برق)', value=title, on_change=(lambda e: set_title(e.control.value))), 
            ft.TextField(label='مبلغ (تومان)', value=amount, keyboard_type=ft.KeyboardType.NUMBER, on_change=(lambda e: set_amount(e.control.value))), 
            ft.TextField(label='تاریخ (شمسی)', value=exp_date, on_change=(lambda e: set_exp_date(e.control.value)), hint_text="1403/05/12"),
            payment_dropdown,
            *(
                [
                    ft.TextField(
                        label='طرف حساب / فروشنده',
                        value=person_name,
                        on_change=lambda e: set_person_name(e.control.value),
                    )
                ]
                if payment_type in {'check', 'credit'} else []
            ),
            *(
                [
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
                ]
                if payment_type == 'check' else []
            ),
            *(
                [account_dropdown]
                if payment_type in {'cash', 'bank'} and payable_accounts
                else []
            )
        ]), 
        actions=[
            ft.TextButton('انصراف', on_click=(lambda e: set_form_open(False))), 
            ft.FilledButton('ذخیره', on_click=save)
        ], 
        on_dismiss=(lambda e: set_form_open(False))
    )
    
    confirm = ft.AlertDialog(
        title=ft.Text('حذف هزینه؟'), 
        content=ft.Text('آیا از حذف این هزینه مطمئن هستید؟'), 
        actions=[
            ft.TextButton('انصراف', on_click=(lambda e: set_delete_id(None))), 
            ft.FilledButton('حذف', on_click=remove)
        ], 
        on_dismiss=(lambda e: set_delete_id(None))
    )
    
    ft.use_dialog(dialog if form_open else None)
    ft.use_dialog(confirm if delete_id else None)
    
    rows = []
    # مرتب سازی لیست هزینه‌ها از جدید به قدیم
    sorted_expenses = sorted(state.expenses, key=lambda x: x.date, reverse=True)
    
    for item in sorted_expenses:
        # نمایش تاریخ به شمسی
        try:
            g_date = date.fromisoformat(item.date)
            display_date = jdatetime.date.fromgregorian(date=g_date).strftime("%Y/%m/%d")
        except:
            display_date = item.date
        account = next(
            (account for account in state.accounts if account.id == item.account_id),
            None,
        )

        rows.append(
            ft.Container(
                padding=theme.Space.S, 
                border_radius=theme.Radius.S, 
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, 
                content=ft.Row(controls=[
                    ft.Icon(ft.Icons.MONEY_OFF, color=ft.Colors.ERROR), 
                    ft.Column(expand=True, spacing=theme.Space.XS, controls=[
                        ft.Text(item.title, weight=ft.FontWeight.W_600), 
                        ft.Text(f"تاریخ: {display_date}", color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Text(
                            'روش پرداخت: ' + {
                                'cash': 'نقدی',
                                'bank': 'بانکی',
                                'check': f'چکی · {item.check_number}',
                                'credit': 'نسیه',
                            }.get(getattr(item, 'payment_type', 'cash'), 'نقدی'),
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                        *(
                            [
                                ft.Text(
                                    f'پرداخت از: {account_label(account)}',
                                    color=ft.Colors.ON_SURFACE_VARIANT,
                                    size=12,
                                )
                            ]
                            if account else []
                        )
                    ]), 
                    ft.Text(money(item.amount), color=ft.Colors.ERROR, weight=ft.FontWeight.BOLD),
                    ft.IconButton(ft.Icons.EDIT, tooltip='ویرایش', on_click=(lambda e, item=item: begin_edit(item))), 
                    ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip='حذف', icon_color=ft.Colors.ERROR, on_click=(lambda e, item=item: set_delete_id(item.id)))
                ])
            )
        )

    total_expenses = sum(item.amount for item in state.expenses)

    body = ft.Column(
        expand=True, 
        scroll=ft.ScrollMode.AUTO, 
        spacing=theme.Space.M, 
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH, 
        controls=[
            ft.Row(controls=[
                ft.Text(f"{len(state.expenses)} هزینه ثبت شده", theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD), 
                ft.Container(expand=True), 
                ft.FilledButton('ثبت هزینه', icon=ft.Icons.ADD, on_click=(lambda e: begin_edit()))
            ]), 
            ft.Container(
                padding=theme.Space.M,
                border_radius=theme.Radius.M,
                bgcolor=ft.Colors.ERROR_CONTAINER,
                content=ft.Row(controls=[
                    ft.Text('مجموع کل هزینه‌ها', weight=ft.FontWeight.BOLD, color=ft.Colors.ON_ERROR_CONTAINER),
                    ft.Container(expand=True),
                    ft.Text(money(total_expenses), weight=ft.FontWeight.BOLD, color=ft.Colors.ERROR)
                ])
            ),
            ft.Divider(), 
            *(rows if rows else [empty_message(ft.Icons.RECEIPT, 'هزینه‌ای ثبت نشده', 'برای ثبت قبض برق، شارژ یا سایر هزینه‌ها از دکمه بالا استفاده کنید.')])
        ]
    )
    
    return Screen('هزینه‌های جاری', body, tab='/expenses')