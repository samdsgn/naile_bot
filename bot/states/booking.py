"""FSM состояния для сценариев записи."""

from aiogram.fsm.state import State, StatesGroup


class BookingStates(StatesGroup):
    """Сценарий записи на услугу."""

    choosing_service = State()
    choosing_date = State()
    choosing_time = State()
    confirming = State()
    entering_name = State()
    entering_phone = State()
