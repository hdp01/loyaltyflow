from fastapi import FastAPI

from app.routers import members, rewards, transactions

app = FastAPI(
    title="LoyaltyFlow API",
    description="A REST API for a customer loyalty & rewards program.",
    version="1.0.0",
)

app.include_router(members.router)
app.include_router(rewards.router)
app.include_router(transactions.router)


@app.get("/health", tags=["health"])
def health_check():
    """Used by load balancers / uptime checks."""
    return {"status": "ok"}
