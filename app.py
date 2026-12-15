"""App state and route declarations."""

import flet as ft
from state import AppState, StateContext
from storage import Storage
from views.categories import CategoriesScreen
from views.customers import CustomersScreen
from views.home import HomeScreen
from views.products import ProductsScreen
from views.sales import SalesScreen
from views.expenses import ExpensesScreen # اضافه شد

ROUTES = [
    ft.Route(component=HomeScreen),
    ft.Route(path='/categories', component=CategoriesScreen),
    ft.Route(path='/products', component=ProductsScreen),
    ft.Route(path='/customers', component=CustomersScreen),
    ft.Route(path='/sales', component=SalesScreen),
    ft.Route(path='/expenses', component=ExpensesScreen) # روت جدید برای هزینه‌ها
]

@ft.component
def App():
    state, _ = ft.use_state((lambda: AppState(Storage())))
    ft.use_effect(state.load, [])
    return StateContext(state, (lambda: ft.Router(ROUTES, manage_views=True)))