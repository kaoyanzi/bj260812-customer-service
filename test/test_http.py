import asyncio

from atguigu.clients import http_client
from atguigu.conf.config import settings


async def test_order():
    order_number = "A20260410001"
    url = f"{settings.commerce_api_base_url}/orders/{order_number}"
    response = await http_client.http_client.get(url)
    print(response.json().get("data"))
    await http_client.close_http_client()


if __name__ == '__main__':
    http_client.init_http_client()
    asyncio.run(test_order())