import json

import flet as ft


class Storage:
    """Persist shop records using the existing app preferences key."""

    KEY = 'zarei-shop.records.v1'

    def __init__(self):
        self._prefs = ft.SharedPreferences()

    async def load(self):
        raw = await self._prefs.get(self.KEY)
        if not raw:
            return {}
        return json.loads(raw)

    async def save(self, data):
        await self._prefs.set(
            self.KEY,
            json.dumps(data, ensure_ascii=False, separators=(',', ':')),
        )
