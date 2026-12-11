import csv
import io
from calendar import monthrange
from datetime import date
from decimal import Decimal, InvalidOperation

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import Budget, Expense, User
from app.schemas.personal import (
    BudgetInput,
    BudgetRead,
    ExpenseCreate,
    ExpenseRead,
    LoginRequest,
    ProfileUpdate,
    RegisterRequest,
)
from app.services.assistant import answer_from_observations
from app.services.auth import create_access_token, current_user, hash_password, verify_password
from app.services.expense_ml import evaluation_metrics, find_anomalies, predict_category

router = APIRouter(prefix="/api/v1", tags=["personal finance"])


class CsvImportRequest(BaseModel):
    csv_text: str = Field(min_length=1, max_length=1_000_000)


class AssistantQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


class CategorizeRequest(BaseModel):
    merchant: str = Field(min_length=1, max_length=160)
    note: str | None = Field(default=None, max_length=1000)


def _session_bounds(today: date) -> tuple[date, date]:
    return today.replace(day=1), today.replace(day=monthrange(today.year, today.month)[1])


def _monthly_spend(db: Session, user_id: int, category: str, today: date) -> Decimal:
    start, end = _session_bounds(today)
    spent = db.scalar(
        select(func.sum(Expense.amount)).where(
            Expense.user_id == user_id,
            Expense.category == category,
            Expense.spent_on >= start,
            Expense.spent_on <= end,
        )
    )
    return spent or Decimal("0.00")


def _auth_response(user: User) -> dict:
    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "city": user.city,
            "monthly_income": user.monthly_income,
        },
    }


@router.post("/auth/register", status_code=201)
def register(body: RegisterRequest, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(status_code=409, detail="An account with that email already exists.")
    user = User(email=email, name=body.name.strip(), password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
        db.refresh(user)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail="An account with that email already exists.") from error
    return _auth_response(user)


@router.post("/auth/login")
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    return _auth_response(user)


@router.get("/auth/me")
def get_me(user: User = Depends(current_user)):
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "city": user.city,
        "monthly_income": user.monthly_income,
    }


@router.post("/assistant/ask")
def ask_assistant(
    body: AssistantQuestion,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    return answer_from_observations(body.question, user, db)


@router.get("/ml/metrics")
def get_ml_metrics():
    return {
        "expense_categorization": evaluation_metrics(),
        "expense_anomaly_detection": {
            "model": "Isolation Forest",
            "evaluation": "Unsupervised; no labelled personal anomalies are available for a valid precision/recall score.",
        },
    }


@router.post("/expenses/categorize")
def categorize_expense(
    body: CategorizeRequest,
    _user: User = Depends(current_user),
):
    return predict_category(body.merchant, body.note)


@router.get("/expenses/anomalies")
def expense_anomalies(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(Expense)
        .where(Expense.user_id == user.id)
        .order_by(Expense.spent_on.desc(), Expense.id.desc())
        .limit(500)
    ).all()
    return find_anomalies([{"id": row.id, "amount": row.amount} for row in rows])


@router.put("/profile")
def update_profile(
    body: ProfileUpdate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    user.city = body.city.strip()
    user.monthly_income = body.monthly_income
    db.commit()
    return {"city": user.city, "monthly_income": user.monthly_income}


@router.get("/expenses", response_model=list[ExpenseRead])
def list_expenses(
    month: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    limit: int = Query(default=100, ge=1, le=500),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    query = select(Expense).where(Expense.user_id == user.id)
    if month:
        try:
            year, month_number = (int(value) for value in month.split("-"))
            start = date(year, month_number, 1)
            end = date(year, month_number, monthrange(year, month_number)[1])
        except ValueError as error:
            raise HTTPException(status_code=422, detail="Month must be a valid YYYY-MM date.") from error
        query = query.where(Expense.spent_on >= start, Expense.spent_on <= end)
    return db.scalars(query.order_by(Expense.spent_on.desc(), Expense.id.desc()).limit(limit)).all()


@router.post("/expenses", response_model=ExpenseRead, status_code=201)
def create_expense(
    body: ExpenseCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    expense = Expense(
        user_id=user.id,
        spent_on=body.spent_on,
        merchant=body.merchant.strip(),
        category=body.category.strip(),
        amount=body.amount,
        note=body.note.strip() if body.note else None,
        source="manual",
    )
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return expense


@router.delete("/expenses/{expense_id}", status_code=204)
def delete_expense(
    expense_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    expense = db.scalar(select(Expense).where(Expense.id == expense_id, Expense.user_id == user.id))
    if expense is None:
        raise HTTPException(status_code=404, detail="Expense not found.")
    db.delete(expense)
    db.commit()
    return Response(status_code=204)


@router.post("/expenses/import", response_model=list[ExpenseRead], status_code=201)
def import_expenses(
    body: CsvImportRequest,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    reader = csv.DictReader(io.StringIO(body.csv_text))
    required = {"date", "merchant", "category", "amount"}
    if reader.fieldnames is None or not required.issubset({name.strip().lower() for name in reader.fieldnames}):
        raise HTTPException(status_code=422, detail="CSV must include date, merchant, category, and amount columns.")

    fields = {name.strip().lower(): name for name in reader.fieldnames}
    expenses: list[Expense] = []
    for row_number, row in enumerate(reader, start=2):
        if row_number > 501:
            raise HTTPException(status_code=422, detail="A CSV upload may contain at most 500 expenses.")
        try:
            spent_on = date.fromisoformat((row.get(fields["date"]) or "").strip())
            merchant = (row.get(fields["merchant"]) or "").strip()
            category = (row.get(fields["category"]) or "").strip()
            amount = Decimal((row.get(fields["amount"]) or "").strip())
            if (
                not merchant
                or not amount.is_finite()
                or amount <= 0
                or amount > Decimal("9999999999.99")
                or amount.as_tuple().exponent < -2
            ):
                raise ValueError("Invalid expense fields.")
        except (ValueError, InvalidOperation):
            raise HTTPException(status_code=422, detail=f"Invalid expense data on CSV row {row_number}.")
        if not category:
            category = predict_category(merchant, (row.get(fields.get("note", "")) or "").strip())["category"]
        note_key = fields.get("note")
        expenses.append(
            Expense(
                user_id=user.id,
                spent_on=spent_on,
                merchant=merchant[:160],
                category=category[:80],
                amount=amount,
                note=(row.get(note_key) or "").strip()[:1000] if note_key else None,
                source="csv",
            )
        )
    if not expenses:
        raise HTTPException(status_code=422, detail="CSV contains no expense rows.")
    db.add_all(expenses)
    db.commit()
    for expense in expenses:
        db.refresh(expense)
    return expenses


@router.get("/budgets", response_model=list[BudgetRead])
def list_budgets(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    budgets = db.scalars(select(Budget).where(Budget.user_id == user.id).order_by(Budget.category)).all()
    return [
        {
            "id": budget.id,
            "category": budget.category,
            "monthly_limit": budget.monthly_limit,
            "spent": _monthly_spend(db, user.id, budget.category, date.today()),
        }
        for budget in budgets
    ]


@router.get("/alerts")
def list_personal_alerts(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    today = date.today()
    budgets = db.scalars(select(Budget).where(Budget.user_id == user.id).order_by(Budget.category)).all()
    alerts = []
    for budget in budgets:
        spent = _monthly_spend(db, user.id, budget.category, today)
        ratio = float(spent / budget.monthly_limit) if budget.monthly_limit else 0
        if ratio >= 0.8:
            alerts.append(
                {
                    "category": budget.category,
                    "spent": spent,
                    "monthly_limit": budget.monthly_limit,
                    "ratio": round(ratio, 3),
                    "severity": "overrun" if ratio >= 1 else "warning",
                }
            )
    return {"period": today.strftime("%Y-%m"), "alerts": alerts}


@router.put("/budgets", response_model=BudgetRead)
def set_budget(
    body: BudgetInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    category = body.category.strip()
    budget = db.scalar(
        select(Budget).where(Budget.user_id == user.id, Budget.category == category)
    )
    if budget is None:
        budget = Budget(user_id=user.id, category=category, monthly_limit=body.monthly_limit)
        db.add(budget)
    else:
        budget.monthly_limit = body.monthly_limit
    db.commit()
    db.refresh(budget)
    return {
        "id": budget.id,
        "category": budget.category,
        "monthly_limit": budget.monthly_limit,
        "spent": _monthly_spend(db, user.id, category, date.today()),
    }
