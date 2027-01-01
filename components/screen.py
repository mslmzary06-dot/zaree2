"""Phone-first shell and navigation for every top-level shop screen."""

from dataclasses import dataclass
import flet as ft
import theme

@dataclass(frozen=True)
class Tab:
    path: str
    label: str
    icon: ft.IconData

# دکمه جدید هزینه‌ها به این لیست اضافه شد
TABS = [
    Tab('/', 'خانه', ft.Icons.DASHBOARD), 
    Tab('/categories', 'دسته‌ها', ft.Icons.FOLDER), 
    Tab('/products', 'کالاها', ft.Icons.INVENTORY_2), 
    Tab('/customers', 'مشتری‌ها', ft.Icons.GROUPS), 
    Tab('/sales', 'فروش', ft.Icons.SHOPPING_CART),
    Tab('/expenses', 'هزینه‌ها', ft.Icons.MONEY_OFF) # <--- تب جدید
]

MENU_ROUTES = [
    ('/debts', 'مدیریت بدهی‌ها'),
    ('/accounts', 'حساب‌ها'),
    ('/capital', 'مدیریت سرمایه'),
    ('/backup', 'پشتیبان‌گیری'),
    ('/advertising', 'تبلیغات'),
    ('/sales-rules', 'قوانین فروش'),
    ('/invoice-message', 'پیام فاکتور'),
]

@ft.component
def Screen(title, body, *, tab=None):
    page = ft.context.page
    
    # پیدا کردن ایندکس تب فعلی (اگر پیدا نشد، پیش‌فرض صفر)
    tab_index = next((i for i, item in enumerate(TABS) if item.path == tab), 0)
    
    def navigate(e):
        # هدایت به مسیر تب انتخاب شده
        page.navigate(TABS[e.control.selected_index].path)

    menu = ft.PopupMenuButton(
        icon=ft.Icons.MENU,
        tooltip='سایر بخش‌ها',
        items=[
            ft.PopupMenuItem(
                content=label,
                on_click=lambda e, path=path: page.navigate(path),
            )
            for path, label in MENU_ROUTES
        ],
    )

    content = ft.SafeArea(
        expand=True, 
        content=ft.Container(
            expand=True, 
            alignment=ft.Alignment.TOP_CENTER, 
            padding=ft.Padding.symmetric(horizontal=theme.Space.L), 
            content=ft.Container(content=body, max_width=theme.MAX_CONTENT_WIDTH, expand=True)
        )
    )
    
    # ساخت اسکلت اصلی صفحه (اصلاح خرابی‌های دیکامپایلر)
    return ft.View(
        route=tab or '/',
        padding=0,
        spacing=0,
        appbar=ft.AppBar(
            title=ft.Text(title),
            center_title=False,
            actions=[menu],
        ),
        navigation_bar=ft.NavigationBar(
            selected_index=tab_index,
            destinations=[
                ft.NavigationBarDestination(icon=item.icon, label=item.label) 
                for item in TABS
            ],
            on_change=navigate
        ),
        controls=[content]
    )