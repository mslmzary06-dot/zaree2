import flet as ft
import theme
from components.feedback import run_action, show_message
from components.screen import Screen
from components.shop_ui import empty_message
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
    
    def begin_edit(item=None):
        set_editing_id(item.id if item else None)
        set_sub_id(str(item.sub_id) if item else '')
        set_name(item.name if item else '')
        set_phone(item.phone if item else '')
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

        if await run_action(state.save_customer(number, name, phone, editing_id)):
            set_form_open(False)

    async def remove(e=None):
        if await run_action(state.delete_customer(delete_id)):
            set_delete_id(None)

    dialog = ft.AlertDialog(
        title=ft.Text('ویرایش مشتری' if editing_id else 'مشتری جدید'), 
        content=ft.Column(tight=True, controls=[
            ft.TextField(label='شمارهٔ اشتراک', value=sub_id, keyboard_type=ft.KeyboardType.NUMBER, autofocus=True, on_change=(lambda e: set_sub_id(e.control.value))), 
            ft.TextField(label='نام و نام خانوادگی', value=name, on_change=(lambda e: set_name(e.control.value))), 
            ft.TextField(label='شمارهٔ موبایل', value=phone, keyboard_type=ft.KeyboardType.PHONE, on_change=(lambda e: set_phone(e.control.value)))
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
    for item in state.customers:
        rows.append(
            ft.Container(
                padding=theme.Space.S, 
                border_radius=theme.Radius.S, 
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, 
                content=ft.Row(controls=[
                    ft.Icon(ft.Icons.PERSON, color=ft.Colors.PRIMARY), 
                    ft.Column(expand=True, spacing=theme.Space.XS, controls=[
                        ft.Text(item.name, weight=ft.FontWeight.W_600), 
                        ft.Text(f"اشتراک {item.sub_id} · {item.phone}", color=ft.Colors.ON_SURFACE_VARIANT)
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
                ft.Text(f"{len(state.customers)} مشتری", theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD), 
                ft.Container(expand=True), 
                ft.FilledButton('افزودن', icon=ft.Icons.PERSON_ADD, on_click=(lambda e: begin_edit()))
            ]), 
            ft.Divider(), 
            *(rows if rows else [empty_message(ft.Icons.GROUPS, 'مشتری‌ای ثبت نشده', 'مشتری‌ها را با شمارهٔ اشتراک و موبایل ثبت کنید.')])
        ]
    )
    
    return Screen('مشتریان', body, tab='/customers')