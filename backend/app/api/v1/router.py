from fastapi import APIRouter

from app.api.v1 import auth, investigations, upload, transactions, accounts, alerts, graph, reports

api_router = APIRouter()

api_router.include_router(auth.router,            prefix="/auth",            tags=["Authentication"])
api_router.include_router(investigations.router,  prefix="/investigations",  tags=["Investigations"])
api_router.include_router(upload.router,          prefix="/upload",          tags=["Upload"])
# Transactions and accounts live under /investigations/{id}/ — registered without extra prefix
api_router.include_router(transactions.router,    tags=["Transactions"])
api_router.include_router(accounts.router,        tags=["Accounts"])
api_router.include_router(alerts.router,          tags=["Alerts"])
api_router.include_router(graph.router,           tags=["Graph"])
api_router.include_router(reports.router,         tags=["Reports"])
