"""FSM states for bot."""
from aiogram.fsm.state import State, StatesGroup


class PurchaseStates(StatesGroup):
    """States for purchase flow."""
    selecting_plan = State()
    selecting_currency = State()
    waiting_payment = State()


