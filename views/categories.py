import flet as ft
import theme
from components.feedback import run_action
from components.screen import Screen
from components.shop_ui import empty_message
from state import StateContext


@ft.component
def CategoriesScreen():
    state = ft.use_context(StateContext)
    form_open, set_form_open = ft.use_state(False)
    delete_id, set_delete_id = ft.use_state(None)
    editing_id, set_editing_id = ft.use_state(None)
    name, set_name = ft.use_state('')
    query, set_query = ft.use_state('')

    def begin_edit(item=None):
        set_editing_id(item.id if item else None)
        set_name(item.name if item else '')
        set_form_open(True)

    async def save(e=None):
        if await run_action(state.save_category(name, editing_id)):
            set_form_open(False)

    async def remove(e=None):
        if await run_action(state.delete_category(delete_id)):
            set_delete_id(None)

    dialog = ft.AlertDialog(
        title=ft.Text('ویرایش دسته‌بندی' if editing_id else 'دسته‌بندی جدید'),
        content=ft.TextField(
            label='نام دسته‌بندی',
            value=name,
            autofocus=True,
            on_change=lambda e: set_name(e.control.value),
            on_submit=save,
        ),
        actions=[
            ft.TextButton('انصراف', on_click=lambda e: set_form_open(False)),
            ft.FilledButton('ذخیره', on_click=save),
        ],
        on_dismiss=lambda e: set_form_open(False),
    )
    confirm = ft.AlertDialog(
        title=ft.Text('حذف دسته‌بندی؟'),
        content=ft.Text('دسته‌بندی فقط وقتی حذف می‌شود که هیچ کالایی در آن نباشد.'),
        actions=[
            ft.TextButton('انصراف', on_click=lambda e: set_delete_id(None)),
            ft.FilledButton('حذف', on_click=remove),
        ],
        on_dismiss=lambda e: set_delete_id(None),
    )
    ft.use_dialog(dialog if form_open else None)
    ft.use_dialog(confirm if delete_id else None)

    search_term = query.strip().casefold()
    visible_categories = [
        category
        for category in state.categories
        if search_term in category.name.casefold()
    ]

    category_tiles = []
    for category in visible_categories:
        products = [
            product
            for product in state.products
            if product.category_id == category.id
        ]
        product_rows = [
            ft.ListTile(
                leading=ft.Icon(ft.Icons.INVENTORY_2, color=ft.Colors.PRIMARY),
                title=ft.Text(product.name),
                subtitle=ft.Text(
                    f'موجودی: {product.qty:g} {product.unit}'
                ),
                dense=True,
            )
            for product in products
        ]
        category_tiles.append(
            ft.ExpansionTile(
                leading=ft.Icon(ft.Icons.FOLDER, color=ft.Colors.PRIMARY),
                title=ft.Text(category.name, weight=ft.FontWeight.W_600),
                subtitle=ft.Text(f'{len(products)} کالا'),
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.END,
                        controls=[
                            ft.IconButton(
                                ft.Icons.EDIT,
                                tooltip='ویرایش دسته‌بندی',
                                on_click=lambda e, item=category: begin_edit(item),
                            ),
                            ft.IconButton(
                                ft.Icons.DELETE_OUTLINE,
                                tooltip='حذف دسته‌بندی',
                                icon_color=ft.Colors.ERROR,
                                on_click=lambda e, item=category: set_delete_id(item.id),
                            ),
                        ],
                    ),
                    *(
                        product_rows
                        if product_rows
                        else [
                            ft.Text(
                                'کالایی در این دسته ثبت نشده است.',
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            )
                        ]
                    ),
                ],
                collapsed_bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                maintain_state=True,
            )
        )

    content = [
        ft.Row(
            controls=[
                ft.Text(
                    f'{len(state.categories)} دسته‌بندی',
                    theme_style=theme.Text.TITLE,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Container(expand=True),
                ft.FilledButton(
                    'افزودن دسته',
                    icon=ft.Icons.CREATE_NEW_FOLDER,
                    on_click=lambda e: begin_edit(),
                ),
            ]
        ),
        ft.TextField(
            label='جست‌وجوی دسته‌بندی',
            prefix_icon=ft.Icons.SEARCH,
            value=query,
            on_change=lambda e: set_query(e.control.value),
        ),
        ft.Divider(),
    ]
    if category_tiles:
        content.extend(category_tiles)
    elif search_term:
        content.append(
            ft.Text(
                'دسته‌بندی مطابق جست‌وجو پیدا نشد.',
                color=ft.Colors.ON_SURFACE_VARIANT,
            )
        )
    else:
        content.append(
            empty_message(
                ft.Icons.FOLDER,
                'دسته‌بندی‌ای ثبت نشده',
                'برای مرتب‌کردن کالاها، یک دسته‌بندی بسازید.',
            )
        )

    body = ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=theme.Space.M,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=content,
    )
    return Screen('دسته‌بندی‌ها', body, tab='/categories')
