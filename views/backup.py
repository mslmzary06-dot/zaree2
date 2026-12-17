import json
import logging
from datetime import datetime
import flet as ft
import theme
from components.feedback import run_action, show_message
from components.screen import Screen
from state import StateContext

log = logging.getLogger(__name__)


@ft.component
def BackupScreen():
    state = ft.use_context(StateContext)
    picker, _ = ft.use_state(lambda: ft.FilePicker())
    restore_confirm, set_restore_confirm = ft.use_state(False)
    pending_backup, set_pending_backup = ft.use_state(None)

    async def create_backup(e=None):
        try:
            content = json.dumps(
                state.export_data(),
                ensure_ascii=False,
                indent=2,
            ).encode('utf-8')
            stamp = datetime.now().strftime('%Y%m%d-%H%M')
            result = await picker.save_file(
                dialog_title='ذخیرهٔ پشتیبان فروشگاه',
                file_name=f'zarei-shop-backup-{stamp}.json',
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=['json'],
                src_bytes=content,
            )
            if result:
                show_message('فایل پشتیبان ذخیره شد')
        except Exception:
            log.exception('Could not export shop backup')
            show_message('ساخت فایل پشتیبان انجام نشد')

    async def choose_backup(e=None):
        try:
            files = await picker.pick_files(
                dialog_title='انتخاب فایل پشتیبان فروشگاه',
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=['json'],
                allow_multiple=False,
                with_data=True,
            )
            if not files:
                return
            if not files[0].bytes:
                show_message('خواندن فایل پشتیبان ممکن نشد')
                return
            backup = json.loads(files[0].bytes.decode('utf-8'))
            if (
                backup.get('format') != 'zarei-shop-backup'
                or not isinstance(backup.get('data'), dict)
            ):
                show_message('این فایل پشتیبان معتبر فروشگاه نیست')
                return
            set_pending_backup(backup)
            set_restore_confirm(True)
        except (UnicodeDecodeError, json.JSONDecodeError):
            show_message('فایل انتخاب‌شده JSON معتبر نیست')
        except Exception:
            log.exception('Could not read shop backup file')
            show_message('خواندن فایل پشتیبان انجام نشد')

    async def restore_backup(e=None):
        if not pending_backup:
            return
        if await run_action(
            state.import_data(pending_backup),
            'بازیابی اطلاعات از پشتیبان انجام نشد',
        ):
            set_restore_confirm(False)
            set_pending_backup(None)
            show_message('اطلاعات پشتیبان با موفقیت بازیابی شد')

    confirm = ft.AlertDialog(
        title=ft.Text('بازیابی پشتیبان؟'),
        content=ft.Text(
            'اطلاعات فعلی برنامه با اطلاعات فایل پشتیبان جایگزین می‌شود. '
            'قبل از ادامه، از داده‌های فعلی یک پشتیبان بگیرید.'
        ),
        actions=[
            ft.TextButton(
                'انصراف',
                on_click=lambda e: (
                    set_restore_confirm(False),
                    set_pending_backup(None),
                ),
            ),
            ft.FilledButton('بازیابی اطلاعات', on_click=restore_backup),
        ],
        on_dismiss=lambda e: (
            set_restore_confirm(False),
            set_pending_backup(None),
        ),
    )
    ft.use_dialog(confirm if restore_confirm else None)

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
                        ft.Text('پشتیبان امن اطلاعات', theme_style=theme.Text.TITLE, weight=ft.FontWeight.BOLD),
                        ft.Text(
                            'فایل پشتیبان شامل کالاها، مشتریان، فاکتورها، حساب‌ها، '
                            'گردش‌ها و تنظیمات برنامه است. فایل را در جای امن نگه دارید.',
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                    ]
                ),
            ),
            ft.FilledButton(
                'ذخیره پشتیبان در فایل',
                icon=ft.Icons.DOWNLOAD,
                on_click=create_backup,
            ),
            ft.OutlinedButton(
                'بازیابی از فایل پشتیبان',
                icon=ft.Icons.RESTORE,
                on_click=choose_backup,
            ),
        ],
    )
    return Screen('پشتیبان‌گیری', body)
