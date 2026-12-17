import flet as ft
import theme
from components.feedback import run_action, show_message
from components.screen import Screen
from state import StateContext


@ft.component
def InvoiceMessageScreen():
    state = ft.use_context(StateContext)
    message, set_message = ft.use_state(state.invoice_message)

    async def save(e=None):
        if await run_action(state.save_invoice_message(message)):
            show_message('پیام ابتدای فاکتور ذخیره شد')

    async def clear(e=None):
        if await run_action(state.save_invoice_message('')):
            set_message('')
            show_message('پیام فاکتور حذف شد')

    body = ft.Column(
        expand=True,
        spacing=theme.Space.M,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Container(
                padding=theme.Space.L,
                border_radius=theme.Radius.M,
                bgcolor=ft.Colors.PRIMARY_CONTAINER,
                content=ft.Column(
                    controls=[
                        ft.Text('پیام فاکتور', theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD),
                        ft.Text(
                            'یک جملهٔ دلخواه، انگیزشی یا حدیث بنویسید. '
                            'در صورت خالی بودن، پیامی به فاکتور اضافه نمی‌شود.',
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                    ]
                ),
            ),
            ft.TextField(
                label='متن نمایش‌داده‌شده ابتدای فاکتور',
                value=message,
                multiline=True,
                min_lines=3,
                max_lines=6,
                on_change=lambda e: set_message(e.control.value),
            ),
            ft.FilledButton('ذخیره پیام', icon=ft.Icons.SAVE, on_click=save),
            ft.OutlinedButton(
                'حذف پیام',
                icon=ft.Icons.DELETE_OUTLINE,
                on_click=clear,
            ),
        ],
    )
    return Screen('پیام فاکتور', body)
