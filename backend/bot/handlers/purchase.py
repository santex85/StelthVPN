"""Purchase flow handlers."""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from backend.bot.states import PurchaseStates
from backend.bot.keyboards import (
    get_plans_keyboard,
    get_currencies_keyboard,
    get_payment_keyboard,
    get_main_menu,
)
from backend.models import Plan, Order
from backend.services.cryptomus import get_cryptomus_client
from backend.core.config import settings
import uuid
import logging

router = Router()
logger = logging.getLogger(__name__)


@router.message(F.text == "🛒 Купить подписку")
async def start_purchase(message: Message, db: AsyncSession, state: FSMContext):
    """Start purchase flow."""
    # Get active plans
    result = await db.execute(
        select(Plan).where(Plan.is_active == True).order_by(Plan.period_days)
    )
    plans = result.scalars().all()
    
    if not plans:
        await message.answer(
            "❌ В данный момент нет доступных тарифов.\n"
            "Попробуйте позже.",
            reply_markup=get_main_menu()
        )
        return
    
    plans_data = [
        {
            "id": plan.id,
            "name": f"{plan.period_days} дней",
            "price_usd": float(plan.price_usd),
        }
        for plan in plans
    ]
    
    await message.answer(
        "📦 Выберите тариф:\n\n"
        "Нажмите на тариф для покупки:",
        reply_markup=get_plans_keyboard(plans_data)
    )
    await state.set_state(PurchaseStates.selecting_plan)


@router.callback_query(F.data.startswith("plan_"), PurchaseStates.selecting_plan)
async def select_plan(callback: CallbackQuery, db: AsyncSession, state: FSMContext):
    """Handle plan selection."""
    plan_id = int(callback.data.split("_")[1])
    
    result = await db.execute(select(Plan).where(Plan.id == plan_id))
    plan = result.scalar_one_or_none()
    
    if not plan:
        await callback.answer("❌ Тариф не найден", show_alert=True)
        return
    
    await state.update_data(plan_id=plan_id, plan_price_usd=float(plan.price_usd))
    await callback.message.edit_text(
        "💳 Выберите способ оплаты:\n\n"
        "Все платежи обрабатываются через Cryptomus.",
        reply_markup=get_currencies_keyboard()
    )
    await state.set_state(PurchaseStates.selecting_currency)
    await callback.answer()


@router.callback_query(F.data.startswith("currency_"), PurchaseStates.selecting_currency)
async def select_currency(
    callback: CallbackQuery,
    db: AsyncSession,
    state: FSMContext,
    db_user,
):
    """Handle currency selection and create payment."""
    currency = callback.data.split("_")[1]
    data = await state.get_data()
    plan_id = data.get("plan_id")
    plan_price_usd = data.get("plan_price_usd")
    
    if not plan_id or not plan_price_usd:
        await callback.answer("❌ Ошибка: данные не найдены", show_alert=True)
        await state.clear()
        return
    
    # Get plan for period
    result = await db.execute(select(Plan).where(Plan.id == plan_id))
    plan = result.scalar_one_or_none()
    
    # Create order
    order_id = str(uuid.uuid4())
    order = Order(
        user_telegram_id=callback.from_user.id,
        plan_id=plan_id,
        status="pending",
        amount=0,  # Will be set after payment creation
        currency=currency,
        amount_usd=plan_price_usd,
        cryptomus_order_id=order_id,
    )
    db.add(order)
    await db.commit()
    await db.refresh(order)
    
    cryptomus = get_cryptomus_client()
    try:
        webhook_url = (
            f"{settings.webhook_base_url}/webhooks/cryptomus"
            if settings.webhook_base_url
            else None
        )

        # Cryptomus: amount in USD, to_currency limits payment to user's chosen crypto
        payment_data = await cryptomus.create_payment(
            amount=float(plan_price_usd),
            currency="USD",
            order_id=order_id,
            url_callback=webhook_url,
            to_currency=currency,
        )

        # Update order with payment URL
        order.cryptomus_payment_url = payment_data.get("url")
        order.amount = float(plan_price_usd)
        await db.commit()
        
        await state.update_data(order_id=order.id, currency=currency)
        await callback.message.edit_text(
            f"💳 Оплата\n\n"
            f"Тариф: {plan.period_days} дней\n"
            f"Сумма: ${plan_price_usd:.2f} USD ({currency})\n\n"
            f"Нажмите кнопку ниже для оплаты:",
            reply_markup=get_payment_keyboard(payment_data.get("url", ""))
        )
        await state.set_state(PurchaseStates.waiting_payment)
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Error creating payment: {e}")
        await callback.answer(
            "❌ Ошибка при создании платежа. Попробуйте позже.",
            show_alert=True
        )
        await state.clear()


@router.callback_query(F.data == "check_payment", PurchaseStates.waiting_payment)
async def check_payment(callback: CallbackQuery, db: AsyncSession, state: FSMContext):
    """Check payment status."""
    data = await state.get_data()
    order_id = data.get("order_id")
    
    if not order_id:
        await callback.answer("❌ Ошибка: заказ не найден", show_alert=True)
        return
    
    result = await db.execute(select(Order).where(Order.id == order_id))
    order = result.scalar_one_or_none()
    
    if not order:
        await callback.answer("❌ Заказ не найден", show_alert=True)
        return
    
    if order.status == "paid":
        await callback.answer("✅ Платеж подтвержден!", show_alert=True)
        await callback.message.edit_text(
            "✅ Платеж успешно подтвержден!\n\n"
            "Ваша подписка активирована. "
            "Перейдите в «👤 Мой профиль» для получения ссылки."
        )
        await state.clear()
        return
    
    # Check with Cryptomus
    cryptomus = get_cryptomus_client()
    payment_status = await cryptomus.get_payment_status(order.cryptomus_order_id)
    
    if payment_status and payment_status.get("payment_status") == "paid":
        order.status = "paid"
        await db.commit()
        await callback.answer("✅ Платеж подтвержден!", show_alert=True)
        await callback.message.edit_text(
            "✅ Платеж успешно подтвержден!\n\n"
            "Ваша подписка активирована. "
            "Перейдите в «👤 Мой профиль» для получения ссылки."
        )
        await state.clear()
    else:
        await callback.answer("⏳ Платеж еще не подтвержден", show_alert=True)


@router.callback_query(F.data == "cancel")
async def cancel_purchase(callback: CallbackQuery, state: FSMContext):
    """Cancel purchase."""
    await state.clear()
    await callback.message.edit_text(
        "❌ Покупка отменена.",
        reply_markup=None
    )
    await callback.answer()

