"""FSM состояния для административных сценариев."""

from aiogram.fsm.state import State, StatesGroup


class AdminServiceStates(StatesGroup):
    waiting_title = State()
    waiting_desc = State()
    waiting_price = State()
    waiting_duration = State()


class AdminGalleryStates(StatesGroup):
    add = State()


class AdminScheduleStates(StatesGroup):
    waiting_start = State()
    waiting_end = State()
    waiting_break_start = State()
    waiting_break_end = State()


class AdminSettingsStates(StatesGroup):
    waiting_value = State()
