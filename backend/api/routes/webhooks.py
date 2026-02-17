"""Webhook handlers."""
import json
from fastapi import APIRouter, Request, HTTPException, Header
from sqlalchemy import select
from backend.core.database import AsyncSessionLocal
from backend.models import Order, Transaction, User
from backend.services.cryptomus import get_cryptomus_client
from backend.services.subscription import SubscriptionService
from backend.services.marzban import get_marzban_client
from backend.bot import create_bot
from datetime import datetime
import logging

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/cryptomus")
async def cryptomus_webhook(
    request: Request,
    sign: str = Header(..., alias="sign"),
):
    """
    Handle Cryptomus payment webhook.

    Verifies signature and processes payment confirmation.
    """
    try:
        body_raw = (await request.body()).decode("utf-8")
        body = json.loads(body_raw)

        # Validate required fields
        if "order_id" not in body:
            logger.error("Missing order_id in webhook")
            raise HTTPException(status_code=400, detail="Missing order_id")

        # Verify signature (use raw body - key order matters)
        cryptomus = get_cryptomus_client()
        if not cryptomus.verify_webhook_signature(body_raw, sign):
            logger.warning(f"Invalid webhook signature for order {body.get('order_id')}")
            raise HTTPException(status_code=401, detail="Invalid signature")
        
        # Extract order ID
        order_id = body.get("order_id")

        async with AsyncSessionLocal() as db:
            # Find order
            result = await db.execute(
                select(Order).where(Order.cryptomus_order_id == order_id)
            )
            order = result.scalar_one_or_none()

            if not order:
                logger.warning(f"Order not found: {order_id}")
                # Still save transaction for record
                transaction = Transaction(
                    cryptomus_order_id=order_id,
                    status=body.get("payment_status", "unknown"),
                    amount=float(body.get("amount", 0)),
                    currency=body.get("currency", ""),
                    network=body.get("network"),
                    transaction_hash=body.get("transaction_hash"),
                    wallet_address=body.get("wallet_address"),
                    webhook_data=body,
                )
                db.add(transaction)
                await db.commit()
                return {"status": "ok", "message": "Order not found, transaction saved"}

            # Save transaction
            transaction = Transaction(
                cryptomus_order_id=order_id,
                order_id=order.id,
                status=body.get("payment_status", "pending"),
                amount=float(body.get("amount", 0)),
                currency=body.get("currency", ""),
                network=body.get("network"),
                transaction_hash=body.get("transaction_hash"),
                wallet_address=body.get("wallet_address"),
                webhook_data=body,
            )
            db.add(transaction)

            # Process payment
            payment_status = body.get("payment_status")

            if payment_status == "paid" and order.status != "paid":
                # Mark order as paid
                order.status = "paid"
                order.paid_at = datetime.utcnow()
                order.transaction_hash = body.get("transaction_hash")

                # Create subscription
                service = SubscriptionService(db)
                subscription = await service.create_subscription(
                    user_telegram_id=order.user_telegram_id,
                    plan_id=order.plan_id,
                )

                if subscription:
                    # Send notification to user via Telegram
                    try:
                        bot, _ = await create_bot()
                        user_result = await db.execute(
                            select(User).where(User.telegram_id == order.user_telegram_id)
                        )
                        user = user_result.scalar_one_or_none()

                        if user:
                            message_text = (
                                "✅ Платеж подтвержден!\n\n"
                                f"Ваша подписка активирована на {subscription.plan.period_days} дней.\n\n"
                                "Перейдите в «👤 Мой профиль» для получения ссылки на подписку."
                            )
                            await bot.send_message(
                                chat_id=order.user_telegram_id,
                                text=message_text,
                            )
                    except Exception as e:
                        logger.error(f"Failed to send notification: {e}")

                await db.commit()
                logger.info(f"Payment processed for order {order.id}")

        return {"status": "ok"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing webhook: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")
