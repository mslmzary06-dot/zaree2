import flet as ft
import theme
from components.feedback import run_action, show_message
from components.screen import Screen
from components.shop_ui import empty_message, money
from models import invoice_key
from state import StateContext

@ft.component
def CustomersScreen():
    state = ft.use_context(StateContext)
    form_open, set_form_open = ft.use_state(False)
    delete_id, set_delete_id = ft.use_state(None)
    editing_id, set_editing_id = ft.use_state(None)
    sub_id, set_sub_id = ft.use_state('')
    name, set_name = ft.use_state('')
    phone, set_phone = ft.use_state('')
    query, set_query = ft.use_state('')
    promotion_disabled, set_promotion_disabled = ft.use_state(False)
    
    def begin_edit(item=None):
        set_editing_id(item.id if item else None)
        set_sub_id(str(item.sub_id) if item else '')
        set_name(item.name if item else '')
        set_phone(item.phone if item else '')
        set_promotion_disabled(getattr(item, 'promotion_disabled', False) if item else False)
        set_form_open(True)

    async def save(e=None):
        if not sub_id or not name or not phone:
            show_message('لطفا تمام فیلدها را پر کنید')
            return
            
        try:
            number = int(sub_id)
        except ValueError:
            show_message('شمارهٔ اشتراک باید عدد باشد')
            return
            
        # بررسی تکراری نبودن کد اشتراک و شماره موبایل
        for customer in state.customers:
            if customer.id != editing_id:
                if customer.sub_id == number:
                    show_message('این شماره اشتراک قبلا برای مشتری دیگری ثبت شده است')
                    return
                if customer.phone == phone:
                    show_message('این شماره موبایل قبلا برای مشتری دیگری ثبت شده است')
                    return

        if await run_action(
            state.save_customer(
                number, name, phone, editing_id, promotion_disabled
            )
        ):
            set_form_open(False)

    async def remove(e=None):
        if await run_action(state.delete_customer(delete_id)):
            set_delete_id(None)

    search_term = query.strip().casefold()
    visible_customers = [
        item
        for item in state.customers
        if search_term in f'{item.name} {item.sub_id} {item.phone}'.casefold()
    ]

    def customer_sales(customer_id):
        rows = [sale for sale in state.sales if sale.customer_id == customer_id]
        invoices = {invoice_key(sale) for sale in rows}
        total = sum(sale.total for sale in rows)
        return len(invoices), total

    async def share_customers(e=None):
        if not visible_customers:
            show_message('مشتری‌ای برای اشتراک‌گذاری پیدا نشد')
            return
        lines = ['فهرست مشتریان فروشگاه زارعی']
        for item in visible_customers:
            count, total = customer_sales(item.id)
            lines.append(
                f'{item.name} · اشتراک {item.sub_id} · {item.phone}\n'
                f'تعداد فاکتور: {count} · مبلغ کل خرید: {money(total)}'
            )
        await run_action(
            state.share_text('\n\n'.join(lines), 'فهرست مشتریان فروشگاه زارعی'),
            'اشتراک‌گذاری فهرست مشتریان انجام نشد',
        )

    dialog = ft.AlertDialog(
        title=ft.Text('ویرایش مشتری' if editing_id else 'مشتری جدید'), 
        content=ft.Column(tight=True, controls=[
            ft.TextField(label='شمارهٔ اشتراک', value=sub_id, keyboard_type=ft.KeyboardType.NUMBER, autofocus=True, on_change=(lambda e: set_sub_id(e.control.value))), 
            ft.TextField(label='نام و نام خانوادگی', value=name, on_change=(lambda e: set_name(e.control.value))), 
            ft.TextField(label='شمارهٔ موبایل', value=phone, keyboard_type=ft.KeyboardType.PHONE, on_change=(lambda e: set_phone(e.control.value))),
            ft.Checkbox(
                label='عدم اعمال تخفیف برای این مشتری',
                value=promotion_disabled,
                on_change=lambda e: set_promotion_disabled(e.control.value),
            ),
        ]), 
        actions=[
            ft.TextButton('انصراف', on_click=(lambda e: set_form_open(False))), 
            ft.FilledButton('ذخیره', on_click=save)
        ], 
        on_dismiss=(lambda e: set_form_open(False))
    )
    
    confirm = ft.AlertDialog(
        title=ft.Text('حذف مشتری؟'), 
        content=ft.Text('مشتریانی که سابقهٔ خرید دارند قابل حذف نیستند.'), 
        actions=[
            ft.TextButton('انصراف', on_click=(lambda e: set_delete_id(None))), 
            ft.FilledButton('حذف', on_click=remove)
        ], 
        on_dismiss=(lambda e: set_delete_id(None))
    )
    
    ft.use_dialog(dialog if form_open else None)
    ft.use_dialog(confirm if delete_id else None)
    
    rows = []
    for item in visible_customers:
        invoice_count, total_spent = customer_sales(item.id)
        rows.append(
            ft.Container(
                padding=theme.Space.S, 
                border_radius=theme.Radius.S, 
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, 
                content=ft.Row(controls=[
                    ft.Icon(ft.Icons.PERSON, color=ft.Colors.PRIMARY), 
                    ft.Column(expand=True, spacing=theme.Space.XS, controls=[
                        ft.Text(item.name, weight=ft.FontWeight.W_600), 
                        ft.Text(
                            f"اشتراک {item.sub_id} · {item.phone}",
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                        ft.Text(
                            f'خریدها: {invoice_count} فاکتور · {money(total_spent)}',
                            color=ft.Colors.PRIMARY,
                            size=12,
                        ),
                        *(
                            [
                                ft.Text(
                                    f'شمارندهٔ تخفیف: {item.promotion_count} خرید',
                                    color=ft.Colors.ON_SURFACE_VARIANT,
                                    size=12,
                                )
                            ]
                            if state.promotion_rules else []
                        ),
                    ]), 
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
                ft.Text(f"{len(visible_customers)} مشتری", theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD),
                ft.Container(expand=True), 
                ft.OutlinedButton(
                    'اشتراک‌گذاری متنی',
                    icon=ft.Icons.SHARE,
                    on_click=share_customers,
                ),
                ft.FilledButton('افزودن', icon=ft.Icons.PERSON_ADD, on_click=(lambda e: begin_edit()))
            ]), 
            ft.TextField(
                label='جست‌وجوی مشتری',
                prefix_icon=ft.Icons.SEARCH,
                value=query,
                on_change=lambda e: set_query(e.control.value),
            ),
            ft.Divider(), 
            *(rows if rows else [
                empty_message(
                    ft.Icons.GROUPS,
                    'مشتری‌ای پیدا نشد',
                    'نام، شمارهٔ اشتراک یا موبایل را جست‌وجو کنید.',
                )
            ])
        ]
    )
    
    return Screen('مشتریان', body, tab='/customers')