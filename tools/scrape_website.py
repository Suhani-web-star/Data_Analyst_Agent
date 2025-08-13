import aiohttp
import asyncio

async def scrape_website(url: str) -> str:
    """
    Asynchronously fetches the HTML content of the given URL.

    Args:
        url (str): The website URL to scrape.

    Returns:
        str: The HTML content of the page if successful, else None.
    """
    headers = {
        # Use a common browser UA string so sites like Wikipedia don't block the request
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
    }

    try:
        async with aiohttp.ClientSession(headers=headers) as session:
            async with session.get(url, timeout=30) as response:
                if response.status != 200:
                    print(f"[scrape_website] Failed to fetch {url} — Status code: {response.status}")
                    return None
                text = await response.text()
                if not text.strip():
                    print(f"[scrape_website] Empty response from {url}")
                    return None
                return text
    except asyncio.TimeoutError:
        print(f"[scrape_website] Timeout while fetching {url}")
        return None
    except aiohttp.ClientError as e:
        print(f"[scrape_website] Client error while fetching {url}: {e}")
        return None
    except Exception as e:
        print(f"[scrape_website] Unexpected error: {e}")
        return None
