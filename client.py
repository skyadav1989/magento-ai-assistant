import os
import json
import logging
import requests
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class MagentoClient:
    """
    A lightweight client to interact with Magento's GraphQL API.
    """
    def __init__(self):
        self.api_url = os.getenv("MAGENTO_GRAPHQL_URL", "")
        self.token = os.getenv("MAGENTO_AUTH_TOKEN", "")
        self.headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if self.token:
            self.headers["Authorization"] = f"Bearer {self.token}"

        self.mock_mode = not bool(self.api_url)
        if self.mock_mode:
            logger.warning("MAGENTO_GRAPHQL_URL is not set. Running in MOCK Mode.")

    def execute_query(self, query: str, variables: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Executes a GraphQL query against the Magento store."""
        if self.mock_mode:
            return self._mock_data(query, variables)
            
        payload = {"query": query}
        if variables:
            payload["variables"] = variables
            
        try:
            response = requests.post(self.api_url, json=payload, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            if "errors" in data:
                logger.error(f"GraphQL Errors: {data['errors']}")
                raise Exception(f"GraphQL Error: {data['errors'][0].get('message')}")
                
            return data.get("data", {})
        except Exception as e:
            logger.error(f"Error executing GraphQL query: {e}")
            raise e

    def _mock_data(self, query: str, variables: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Provides mock data for testing locally without a live Magento instance."""
        # Simple string matching to guess the intent for mock responses
        query_lower = query.lower()
        
        if "compare" in query_lower or "multiple" in query_lower:
            return {
                "products": {
                    "items": [
                        {"sku": "APPLE-IPH14", "name": "iPhone 14", "price_range": {"minimum_price": {"regular_price": {"value": 69900, "currency": "INR"}}}, "description": {"html": "6.1 inch OLED, A15 Bionic"}},
                        {"sku": "SAM-S23", "name": "Samsung Galaxy S23", "price_range": {"minimum_price": {"regular_price": {"value": 74999, "currency": "INR"}}}, "description": {"html": "6.1 inch AMOLED, Snap 8 Gen 2"}},
                    ]
                }
            }
        
        if "stock" in query_lower:
            return {
                "products": {
                    "items": [
                        {"sku": "SAM-S23", "stock_status": "IN_STOCK", "only_x_left_in_stock": 25}
                    ]
                }
            }
        
        # Default fallback for search/details
        return {
            "products": {
                "items": [
                    {"sku": "LEN-IP3", "name": "Lenovo IdeaPad Slim 3", "price_range": {"minimum_price": {"regular_price": {"value": 45999, "currency": "INR"}}}},
                    {"sku": "HP-15S", "name": "HP 15s", "price_range": {"minimum_price": {"regular_price": {"value": 42500, "currency": "INR"}}}},
                ],
                "total_count": 2
            }
        }

magento_client = MagentoClient()
