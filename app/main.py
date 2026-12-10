from decimal import Decimal

from fastapi import Depends, FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.database import engine, get_db
from app.fee import calculate_fee
from app.models import STATUSES, Base, Customer, Recipient, Transfer

MIN_AMOUNT = Decimal("10")
MAX_AMOUNT = Decimal("1000")

# Create tables if they don't exist yet (skipped if schema.sql already made them).
Base.metadata.create_all(engine)

app = FastAPI(title="Wiremit Transfers Service")


class TransferIn(BaseModel):
    customerId: int
    recipientId: int
    amount: Decimal


def transfer_to_dict(t: Transfer) -> dict:
    # Money is returned as text like "103.00" so no precision is lost.
    return {
        "id": t.id,
        "customerId": t.customer_id,
        "recipientId": t.recipient_id,
        "amount": f"{t.amount:.2f}",
        "fee": f"{t.fee:.2f}",
        "total": f"{t.total:.2f}",
        "status": t.status,
        "createdAt": t.created_at.isoformat(),
    }


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request, exc):
    """Return 400 (not FastAPI's default 422) with readable messages."""
    messages = [
        f"{'.'.join(str(p) for p in e['loc'][1:])}: {e['msg']}" for e in exc.errors()
    ]
    return JSONResponse(status_code=400, content={"detail": messages})


@app.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="Database unreachable")
    return {"status": "ok"}


@app.post("/transfers", status_code=201)
def create_transfer(body: TransferIn, db: Session = Depends(get_db)):
    if body.amount < MIN_AMOUNT or body.amount > MAX_AMOUNT:
        raise HTTPException(400, "Amount must be between 10 and 1000")
    if body.amount.as_tuple().exponent < -2:
        raise HTTPException(400, "Amount can have at most 2 decimal places")

    customer = db.get(Customer, body.customerId)
    if customer is None:
        raise HTTPException(400, "Customer does not exist")

    recipient = db.get(Recipient, body.recipientId)
    if recipient is None or recipient.customer_id != customer.id:
        raise HTTPException(400, "Recipient does not belong to this customer")

    fee = calculate_fee(body.amount)
    transfer = Transfer(
        customer_id=customer.id,
        recipient_id=recipient.id,
        amount=body.amount,
        fee=fee,
        total=body.amount + fee,
        status="PENDING",
    )
    db.add(transfer)
    db.commit()
    db.refresh(transfer)
    return transfer_to_dict(transfer)


@app.get("/transfers/{transfer_id}")
def get_transfer(transfer_id: int, db: Session = Depends(get_db)):
    transfer = db.get(Transfer, transfer_id)
    if transfer is None:
        raise HTTPException(404, "Transfer not found")
    return transfer_to_dict(transfer)


@app.patch("/transfers/{transfer_id}/cancel")
def cancel_transfer(transfer_id: int, db: Session = Depends(get_db)):
    transfer = db.get(Transfer, transfer_id)
    if transfer is None:
        raise HTTPException(404, "Transfer not found")
    if transfer.status != "PENDING":
        raise HTTPException(409, f"Only PENDING transfers can be cancelled (this one is {transfer.status})")
    transfer.status = "CANCELLED"
    db.commit()
    db.refresh(transfer)
    return transfer_to_dict(transfer)


@app.get("/customers/{customer_id}/transfers")
def list_customer_transfers(
    customer_id: int, status: str | None = None, db: Session = Depends(get_db)
):
    if db.get(Customer, customer_id) is None:
        raise HTTPException(404, "Customer not found")
    if status is not None and status.upper() not in STATUSES:
        raise HTTPException(400, f"Status must be one of {', '.join(STATUSES)}")

    query = select(Transfer).where(Transfer.customer_id == customer_id)
    if status is not None:
        query = query.where(Transfer.status == status.upper())
    query = query.order_by(Transfer.created_at.desc(), Transfer.id.desc())

    return [transfer_to_dict(t) for t in db.scalars(query)]