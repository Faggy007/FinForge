from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import verify_service_token
from app.models import ProductQuoteRequest
from app.state import store


router = APIRouter(
    prefix="/internal/product-catalog/v1",
    tags=["2. Product Catalog Mock"],
    dependencies=[Depends(verify_service_token)],
)

PRODUCTS = [
    {"productCode": "OVERDRAFT", "name": "Овердрафт", "purposes": ["CASH_GAP", "WORKING_CAPITAL"], "amount": {"min": 100000, "max": 3000000}, "termMonths": {"min": 1, "max": 12}, "rate": {"min": 22.5, "max": 29.0}, "collateralPolicy": "NOT_REQUIRED"},
    {"productCode": "REVOLVING_CREDIT_LINE", "name": "Возобновляемая кредитная линия", "purposes": ["CASH_GAP", "WORKING_CAPITAL", "CONTRACT"], "amount": {"min": 500000, "max": 10000000}, "termMonths": {"min": 6, "max": 36}, "rate": {"min": 20.9, "max": 27.5}, "collateralPolicy": "DEPENDS_ON_AMOUNT"},
    {"productCode": "WORKING_CAPITAL_LOAN", "name": "Оборотный кредит", "purposes": ["WORKING_CAPITAL", "PURCHASE"], "amount": {"min": 500000, "max": 15000000}, "termMonths": {"min": 6, "max": 36}, "rate": {"min": 19.9, "max": 26.0}, "collateralPolicy": "DEPENDS_ON_AMOUNT"},
    {"productCode": "INVESTMENT_LOAN", "name": "Инвестиционный кредит", "purposes": ["EQUIPMENT", "EXPANSION", "VEHICLE"], "amount": {"min": 1000000, "max": 50000000}, "termMonths": {"min": 12, "max": 84}, "rate": {"min": 18.9, "max": 25.0}, "collateralPolicy": "REQUIRED"},
]


@router.get("/products")
async def get_products(segment: str = "MICRO", purpose: str | None = None) -> dict:
    products = [p for p in PRODUCTS if not purpose or purpose in p["purposes"]]
    store.log("Product Catalog", "GET", "/products", 200, f"Подобрано продуктов: {len(products)}")
    return {"segment": segment, "products": products}


@router.get("/products/{product_code}")
async def get_product(product_code: str) -> dict:
    product = next((p for p in PRODUCTS if p["productCode"] == product_code), None)
    if not product:
        raise HTTPException(status_code=404, detail={"code": "PRODUCT_NOT_FOUND"})
    return product


@router.post("/quotes", status_code=201)
async def create_quote(request: ProductQuoteRequest) -> dict:
    product = next((p for p in PRODUCTS if p["productCode"] == request.productCode), None)
    if not product:
        raise HTTPException(status_code=404, detail={"code": "PRODUCT_NOT_FOUND"})
    eligible = product["amount"]["min"] <= request.requestedAmount <= product["amount"]["max"] and product["termMonths"]["min"] <= request.termMonths <= product["termMonths"]["max"]
    rate = product["rate"]["min"] + 2.5
    monthly = round(request.requestedAmount * (1 + rate / 100 * request.termMonths / 12) / request.termMonths)
    quote = {"quoteId": store.new_id("quote"), "productCode": request.productCode, "eligibleByProductRules": eligible, "estimatedRate": rate, "estimatedMonthlyPayment": monthly, "estimatedTotalPayment": monthly * request.termMonths, "expiresAt": "2026-10-21T18:00:00+07:00", "disclaimer": "Предварительный расчет не является решением банка"}
    store.log("Product Catalog", "POST", "/quotes", 201, f"Quote для {request.productCode}")
    return quote

