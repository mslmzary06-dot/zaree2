import flet as ft
import theme
from components.feedback import run_action
from components.screen import Screen
from components.shop_ui import empty_message
from state import StateContext


def _number(value):
    return str(value or '').translate(
        str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')
    )


@ft.component
def SalesRulesScreen():
    state = ft.use_context(StateContext)
    form_open, set_form_open = ft.use_state(False)
    delete_id, set_delete_id = ft.use_state(None)
    editing_id, set_editing_id = ft.use_state(None)
    purchase_count, set_purchase_count = ft.use_state('')
    discount_percent, set_discount_percent = ft.use_state('')
    minimum_amount, set_minimum_amount = ft.use_state('')
    condition_type, set_condition_type = ft.use_state('count')

    def begin_edit(rule=None):
        set_editing_id(rule.id if rule else None)
        set_purchase_count(str(rule.purchase_count) if rule else '')
        set_discount_percent(str(rule.discount_percent) if rule else '')
        set_minimum_amount(str(getattr(rule, 'minimum_amount', 0) or '') if rule else '')
        set_condition_type(getattr(rule, 'condition_type', 'count') if rule else 'count')
        set_form_open(True)

    async def save(e=None):
        try:
            count = int(_number(purchase_count) or 0)
            percent = float(_number(discount_percent))
            minimum = float(_number(minimum_amount) or 0)
        except ValueError:
            from components.feedback import show_message
            show_message('تعداد خرید و درصد تخفیف باید عدد باشند')
            return
        if await run_action(
            state.save_promotion_rule(
                count, percent, editing_id, minimum, condition_type
            )
        ):
            set_form_open(False)

    async def remove(e=None):
        if await run_action(state.delete_promotion_rule(delete_id)):
            set_delete_id(None)

    dialog = ft.AlertDialog(
        title=ft.Text('ویرایش قانون' if editing_id else 'قانون جدید'),
        content=ft.Column(
            tight=True,
            controls=[
                ft.Dropdown(
                    label='نوع شرط',
                    value=condition_type,
                    options=[
                        ft.DropdownOption(key='count', text='فقط تعداد فاکتور'),
                        ft.DropdownOption(key='amount', text='فقط حداقل مبلغ خرید'),
                        ft.DropdownOption(key='both', text='تعداد فاکتور و حداقل مبلغ'),
                    ],
                    on_select=lambda e: set_condition_type(e.control.value or 'count'),
                ),
                ft.TextField(
                    label='تعداد خرید قبل از تخفیف',
                    value=purchase_count,
                    keyboard_type=ft.KeyboardType.NUMBER,
                    on_change=lambda e: set_purchase_count(e.control.value),
                ),
                ft.TextField(
                    label='حداقل مبلغ خرید هر فاکتور (تومان)',
                    value=minimum_amount,
                    keyboard_type=ft.KeyboardType.NUMBER,
                    on_change=lambda e: set_minimum_amount(e.control.value),
                ),
                ft.TextField(
                    label='درصد تخفیف در خرید بعدی',
                    value=discount_percent,
                    keyboard_type=ft.KeyboardType.NUMBER,
                    on_change=lambda e: set_discount_percent(e.control.value),
                ),
                ft.Text(
                    'مثال: تعداد ۵ یعنی خرید ششم شامل تخفیف می‌شود.',
                    color=ft.Colors.ON_SURFACE_VARIANT,
                ),
            ],
        ),
        actions=[
            ft.TextButton('انصراف', on_click=lambda e: set_form_open(False)),
            ft.FilledButton('ذخیره قانون', on_click=save),
        ],
        on_dismiss=lambda e: set_form_open(False),
    )
    confirm = ft.AlertDialog(
        title=ft.Text('حذف قانون؟'),
        content=ft.Text('این قانون تخفیف از فهرست حذف خواهد شد.'),
        actions=[
            ft.TextButton('انصراف', on_click=lambda e: set_delete_id(None)),
            ft.FilledButton('حذف', on_click=remove),
        ],
        on_dismiss=lambda e: set_delete_id(None),
    )
    ft.use_dialog(dialog if form_open else None)
    ft.use_dialog(confirm if delete_id else None)

    rows = [
        ft.Container(
            padding=theme.Space.M,
            border_radius=theme.Radius.M,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.REDEEM, color=ft.Colors.PRIMARY),
                    ft.Column(
                        expand=True,
                        controls=[
                            ft.Text(
                                f'{rule.discount_percent:g}% تخفیف',
                                weight=ft.FontWeight.W_600,
                            ),
                            ft.Text(
                                (
                                    f'پس از {rule.purchase_count} خرید'
                                    if getattr(rule, 'condition_type', 'count') == 'count'
                                    else f'حداقل خرید: {rule.minimum_amount:g} تومان'
                                    if getattr(rule, 'condition_type', 'count') == 'amount'
                                    else f'{rule.purchase_count} خرید + حداقل {rule.minimum_amount:g} تومان'
                                ),
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                        ],
                    ),
                    ft.IconButton(ft.Icons.EDIT, tooltip='ویرایش', on_click=lambda e, item=rule: begin_edit(item)),
                    ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip='حذف', icon_color=ft.Colors.ERROR, on_click=lambda e, item=rule: set_delete_id(item.id)),
                ]
            ),
        )
        for rule in sorted(state.promotion_rules, key=lambda x: x.purchase_count)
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
                content=ft.Row(
                    controls=[
                        ft.Column(
                            expand=True,
                            controls=[
                                ft.Text('باشگاه مشتریان'),
                                ft.Text('قوانین تخفیف خریدهای تکراری', weight=ft.FontWeight.BOLD, size=18),
                            ],
                        ),
                        ft.FilledButton('افزودن قانون', icon=ft.Icons.ADD, on_click=lambda e: begin_edit()),
                    ]
                ),
            ),
            ft.Text(
                'پس از رسیدن مشتری به تعداد خرید تعیین‌شده، هنگام ثبت خرید بعدی پیشنهاد تخفیف نمایش داده می‌شود. با تأیید شما، شمارندهٔ دوره‌ای او از نو آغاز می‌شود.',
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            *(rows or [empty_message(ft.Icons.REDEEM, 'قانونی ثبت نشده', 'برای شروع، یک قانون تخفیف اضافه کنید.')]),
        ],
    )
    return Screen('قوانین فروش', body)
