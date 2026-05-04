from langchain_core.tools import tool
from typing import List, Optional, Dict, Any
from client import magento_client

@tool
def search_products(query: str, filters: Optional[Dict[str, Any]] = None) -> str:
    """
    Search the Magento catalog for products matching a query or specific filters.
    Use this to find product SKUs, prices, and names when the user asks for recommendations.
    
    Args:
        query: A free-text search term (e.g. 'laptop', 'shoes').
        filters: Dictionary of Magento filters. For ranges, use "from" and "to" as strings (e.g., {"price": {"to": "50000"}} instead of "lt"). For exact matches, use "eq".
    """
    try:
        # In a real scenario, we map this directly to Magento GraphQL products query
        gql = """
        query SearchProducts($search: String, $filter: ProductAttributeFilterInput) {
            products(search: $search, filter: $filter, pageSize: 5) {
                items {
                    sku
                    name
                    price_range {
                        minimum_price {
                            regular_price {
                                value
                                currency
                            }
                        }
                    }
                }
            }
        }
        """
        
        variables = {}
        if query:
            variables["search"] = query
        if filters:
            variables["filter"] = filters
            
        response = magento_client.execute_query(gql, variables)
        return str(response.get("products", {}))
    except Exception as e:
        return f"Error executing search: {e}"

@tool
def get_product_details(sku: str) -> str:
    """
    Get detailed information about a single product by its SKU.
    Use this to retrieve descriptions, detailed attributes, or images.
    """
    try:
        gql = """
        query ProductDetails($sku: String) {
            products(filter: {sku: {eq: $sku}}) {
                items {
                    sku
                    name
                    description { html }
                    price_range {
                        minimum_price {
                            regular_price { value currency }
                        }
                    }
                }
            }
        }
        """
        response = magento_client.execute_query(gql, {"sku": sku})
        return str(response.get("products", {}))
    except Exception as e:
        return f"Error fetching details: {e}"

@tool
def compare_products(skus: List[str]) -> str:
    """
    Retrieve multiple products by their SKUs to compare their features and prices.
    
    Args:
        skus: A list of SKUs to compare (e.g., ['APPLE-IPH14', 'SAM-S23']).
    """
    try:
        # Simplified query, a real Magento instance might need specific filter loops
        gql = """
        query CompareProducts($skus: [String]) {
            products(filter: {sku: {in: $skus}}) {
                items {
                    sku
                    name
                    description { html }
                    price_range { minimum_price { regular_price { value currency } } }
                }
            }
        }
        """
        response = magento_client.execute_query(gql, {"skus": skus})
        return str(response.get("products", {}))
    except Exception as e:
        return f"Error comparing products: {e}"

@tool
def check_stock_availability(sku: str, location: Optional[str] = None) -> str:
    """
    Verifies if a product is in stock.
    
    Args:
        sku: Product SKU.
        location: Optional city or location for Multi-Source Inventory queries.
    """
    try:
        gql = """
        query CheckStock($sku: String) {
            products(filter: {sku: {eq: $sku}}) {
                items {
                    sku
                    stock_status
                    only_x_left_in_stock
                }
            }
        }
        """
        response = magento_client.execute_query(gql, {"sku": sku})
        return str(response.get("products", {}))
    except Exception as e:
        return f"Error checking stock: {e}"

@tool
def get_faqs() -> str:
    """
    Retrieve the Store Policies and FAQs regarding Shipping, Delivery, Returns, Warranty, and Cancellations.
    Use this tool whenever a customer asks a question about policies, shipping times, or order management.
    """
    try:
        with open("faq.txt", "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"Error reading FAQs: {e}"

