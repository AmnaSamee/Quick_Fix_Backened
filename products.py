"""
Products Routes — QuickFix Backend
Seller adds products; buyers search by category.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from firebase_admin import db
from typing import Optional

router = APIRouter(prefix="/products", tags=["Products"])

# Valid socket categories matching the YOLOv8 model's class names
VALID_CATEGORIES = {"2-pin", "3-pin", "USB", "Type-C", "Round", "Industrial"}


# ─── Schemas ──────────────────────────────────────────────────────────────────

class ProductRequest(BaseModel):
    name:      str   = Field(..., min_length=2, max_length=100)
    price:     float = Field(..., gt=0, description="Price in PKR")
    stock:     int   = Field(..., ge=0)
    category:  str   = Field(..., description="Socket category (matches AI model output)")
    seller_id: str   = Field(..., description="Firebase UID of the seller")
    description: Optional[str] = Field(None, max_length=500)


# ─── Endpoints ────────────────────────────────────────────────────────────────

@router.post("/add", summary="Seller adds a new product")
def add_product(data: ProductRequest):
    """
    Seller lists a new socket product.
    Category must match one of the AI model's detected socket types.
    """
    if data.category not in VALID_CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category '{data.category}'. Must be one of: {sorted(VALID_CATEGORIES)}"
        )

    try:
        ref = db.reference("products").push({
            "name":        data.name,
            "price":       data.price,
            "stock":       data.stock,
            "category":    data.category,
            "seller_id":   data.seller_id,
            "description": data.description or "",
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

    return {
        "message":    "Product added successfully",
        "product_id": ref.key,
        "category":   data.category,
    }


@router.get("/search", summary="Search products by socket category")
def search_products(category: str):
    """
    Returns all in-stock products matching the given socket category.
    Use the 'detected_item' value from /ai/detect as the category here.
    """
    if category not in VALID_CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category '{category}'. Must be one of: {sorted(VALID_CATEGORIES)}"
        )

    try:
        all_products = db.reference("products").get()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

    if not all_products:
        return []

    result = [
        {"id": key, **value}
        for key, value in all_products.items()
        if value.get("category") == category and value.get("stock", 0) > 0
    ]

    return result


@router.get("/all", summary="List all products (admin / debug)")
def get_all_products():
    """Returns all products regardless of category or stock."""
    try:
        all_products = db.reference("products").get()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

    if not all_products:
        return []

    return [{"id": key, **value} for key, value in all_products.items()]


@router.delete("/{product_id}", summary="Delete a product")
def delete_product(product_id: str, seller_id: str):
    """Seller deletes their own product."""
    ref = db.reference("products").child(product_id)
    product = ref.get()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    if product.get("seller_id") != seller_id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this product")

    ref.delete()
    return {"message": "Product deleted successfully"}
