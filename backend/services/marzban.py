"""Marzban API client."""
import httpx
from typing import Optional, Dict, Any, List
from backend.core.config import settings
import logging

logger = logging.getLogger(__name__)


class MarzbanClient:
    """Client for Marzban API."""
    
    def __init__(self, api_url: str = None, admin_token: str = None):
        self.api_url = api_url or settings.marzban_api_url
        self.admin_token = admin_token or settings.marzban_admin_token
        self.base_url = f"{self.api_url.rstrip('/')}"
        self.headers = {
            "Authorization": f"Bearer {self.admin_token}",
            "Content-Type": "application/json",
        }
    
    async def create_user(
        self,
        username: str,
        proxies: Dict[str, Any] = None,
        inbounds: Dict[str, List[str]] = None,
        data_limit: int = 0,
        expire: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Create a new user in Marzban.

        Args:
            username: Unique username
            proxies: Proxy configuration (default: VLESS-Reality with xtls-rprx-vision)
            inbounds: Inbound names per protocol (default: VLESS_REALITY for VLESS)
            data_limit: Data limit in bytes (0 = unlimited)
            expire: Expiration timestamp (None = no expiration)

        Returns:
            User data from Marzban
        """
        if proxies is None:
            # VLESS-Reality (Marzban generates UUID; flow required for Reality)
            proxies = {"vless": {"flow": "xtls-rprx-vision"}}
        if inbounds is None:
            inbounds = (
                {"vless": ["VLESS_REALITY"]}
                if "vless" in proxies
                else {"shadowsocks": ["Shadowsocks TCP"]}
            )

        payload = {
            "username": username,
            "proxies": proxies,
            "inbounds": inbounds,
            "data_limit": data_limit,
            "expire": expire,
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/user",
                    json=payload,
                    headers=self.headers,
                )
                response.raise_for_status()
                data = response.json()
                logger.info(f"Created Marzban user: {username}")
                return data
            except httpx.HTTPStatusError as e:
                logger.error(f"Failed to create Marzban user {username}: {e.response.text}")
                raise
            except Exception as e:
                logger.error(f"Error creating Marzban user {username}: {e}")
                raise
    
    async def get_user(self, username: str) -> Optional[Dict[str, Any]]:
        """Get user information."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.get(
                    f"{self.base_url}/user/{username}",
                    headers=self.headers,
                )
                if response.status_code == 404:
                    return None
                response.raise_for_status()
                return response.json()
            except Exception as e:
                logger.error(f"Error getting Marzban user {username}: {e}")
                return None
    
    async def update_user(
        self,
        username: str,
        status: str = None,
        data_limit: int = None,
        expire: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Update user status or limits."""
        payload = {}
        if status is not None:
            payload["status"] = status
        if data_limit is not None:
            payload["data_limit"] = data_limit
        if expire is not None:
            payload["expire"] = expire
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.put(
                    f"{self.base_url}/user/{username}",
                    json=payload,
                    headers=self.headers,
                )
                response.raise_for_status()
                return response.json()
            except Exception as e:
                logger.error(f"Error updating Marzban user {username}: {e}")
                raise
    
    async def delete_user(self, username: str) -> bool:
        """Delete a user."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.delete(
                    f"{self.base_url}/user/{username}",
                    headers=self.headers,
                )
                response.raise_for_status()
                logger.info(f"Deleted Marzban user: {username}")
                return True
            except Exception as e:
                logger.error(f"Error deleting Marzban user {username}: {e}")
                return False
    
    async def get_subscription(self, username: str) -> Optional[str]:
        """
        Get subscription URL for user.
        
        Returns:
            Subscription URL or None
        """
        user = await self.get_user(username)
        if not user:
            return None
        
        # Marzban subscription URL format
        subscription_url = f"{self.base_url}/sub/{username}"
        return subscription_url
    
    async def get_system_stats(self) -> Dict[str, Any]:
        """Get system statistics."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.get(
                    f"{self.base_url}/system",
                    headers=self.headers,
                )
                response.raise_for_status()
                return response.json()
            except Exception as e:
                logger.error(f"Error getting Marzban system stats: {e}")
                return {}


def get_marzban_client(api_url: str = None, admin_token: str = None) -> MarzbanClient:
    """Get Marzban client instance."""
    return MarzbanClient(api_url=api_url, admin_token=admin_token)


