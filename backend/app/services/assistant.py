from threading import Lock
from time import monotonic

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.economic import EconomicObservation, EconomicSeries
from app.models.user import User

_RATE_LIMIT = 12
_WINDOW_SECONDS = 60
_request_times: dict[int, list[float]] = {}
_rate_lock = Lock()


def _check_rate_limit(user_id: int) -> None:
    now = monotonic()
    with _rate_lock:
        recent = [at for at in _request_times.get(user_id, []) if now - at < _WINDOW_SECONDS]
        if len(recent) >= _RATE_LIMIT:
            raise HTTPException(status_code=429, detail="Assistant limit reached. Try again in a minute.")
        recent.append(now)
        _request_times[user_id] = recent


def answer_from_observations(question: str, user: User, db: Session) -> dict:
    _check_rate_limit(user.id)
    normalized = question.lower()
    if any(word in normalized for word in ("fuel", "petrol", "diesel", "oil")):
        relevant = {"brent-oil", "india-cpi"}
    elif any(word in normalized for word in ("vegetable", "food", "price", "inflation", "cpi")):
        relevant = {"india-cpi", "global-cpi"}
    elif any(word in normalized for word in ("gdp", "growth", "economy")):
        relevant = {"india-gdp", "global-gdp"}
    elif any(word in normalized for word in ("rate", "interest", "rbi", "fed")):
        relevant = {"rbi-repo", "us-fed-rate"}
    else:
        relevant = {"india-cpi", "india-gdp", "brent-oil", "rbi-repo"}

    series = db.scalars(
        select(EconomicSeries).where(EconomicSeries.id.in_(relevant))
    ).all()
    facts: list[dict] = []
    for item in series:
        observation = db.scalar(
            select(EconomicObservation)
            .where(EconomicObservation.series_id == item.id)
            .order_by(EconomicObservation.period.desc(), EconomicObservation.retrieved_at.desc())
            .limit(1)
        )
        if observation is not None:
            facts.append(
                {
                    "label": item.name,
                    "value": observation.value,
                    "unit": observation.unit,
                    "period": observation.period,
                    "source": item.provider,
                    "source_url": item.source_url,
                }
            )

    if not facts:
        answer = (
            "I don’t have a stored observation for the indicators relevant to that question, "
            "so I can’t give a data-backed explanation. Try refreshing the provider data; "
            "I won’t fill gaps with estimates."
        )
    else:
        readings = "; ".join(
            f"{fact['label']}: {fact['value']:g} {fact['unit']} ({fact['period']})"
            for fact in facts
        )
        answer = (
            f"Stored provider observations: {readings}. These readings describe what was "
            "observed, but they do not establish why a change occurred or predict what happens next. "
            "Correlation is not causation; the cited source links and periods are provided below."
        )
        if any(word in normalized for word in ("fuel", "petrol", "diesel")):
            answer += (
                " No city-level petrol or diesel price series is available here, so I can’t "
                "calculate the effect on your monthly fuel spending."
            )
    return {
        "answer": answer,
        "disclaimer": "Educational information only; not investment advice.",
        "sources": facts,
    }
