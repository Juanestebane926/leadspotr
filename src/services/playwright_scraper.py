"""
Google Maps Scraper using Playwright.
Free alternative to the Google Maps API - scrapes data directly from the website.
"""
import asyncio
import re
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import dataclass
from urllib.parse import quote_plus

from playwright.async_api import async_playwright, Page, Browser, Playwright


@dataclass
class ScrapedBusiness:
    """Business data scraped from Google Maps."""
    name: str
    address: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    rating: Optional[float] = None
    reviews_count: Optional[int] = None
    category: Optional[str] = None
    google_maps_url: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    
    @property
    def has_website(self) -> bool:
        return self.website is not None and len(self.website) > 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "address": self.address,
            "phone": self.phone,
            "website": self.website,
            "has_website": self.has_website,
            "rating": self.rating,
            "reviews_count": self.reviews_count,
            "category": self.category,
            "google_maps_url": self.google_maps_url,
            "latitude": self.latitude,
            "longitude": self.longitude,
        }


class GoogleMapsScraper:
    """
    Scraper for Google Maps using Playwright.
    
    This is a FREE alternative to the Google Maps API.
    It automates a browser to search Google Maps and extract business data.
    """
    
    GOOGLE_MAPS_URL = "https://www.google.com/maps"
    
    def __init__(self, headless: bool = True, slow_mo: int = 100):
        """
        Initialize the scraper.
        
        Args:
            headless: Run browser in headless mode (no visible window)
            slow_mo: Slow down actions by this many milliseconds (helps avoid detection)
        """
        self.headless = headless
        self.slow_mo = slow_mo
        self.playwright: Optional[Playwright] = None
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
    
    async def start(self):
        """Start the browser."""
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=self.headless,
            slow_mo=self.slow_mo
        )
        
        # Create context with realistic settings
        context = await self.browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            locale="es-ES"
        )
        
        self.page = await context.new_page()
        
        # Set longer default timeout for Google Maps
        self.page.set_default_timeout(60000)
    
    async def close(self):
        """Close the browser."""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
    
    async def search(
        self,
        query: str,
        location: str,
        max_results: int = 20,
        scroll_pause: float = 2.0
    ) -> List[ScrapedBusiness]:
        """
        Search for businesses on Google Maps.
        
        Args:
            query: What to search for (e.g., "restaurants", "dentists")
            location: Where to search (e.g., "Bogota, Colombia", "Paris, France")
            max_results: Maximum number of results to scrape
            scroll_pause: Seconds to wait between scrolls
        
        Returns:
            List of ScrapedBusiness objects
        """
        if not self.page:
            await self.start()
        
        # Build search URL
        search_query = f"{query} in {location}"
        search_url = f"{self.GOOGLE_MAPS_URL}/search/{quote_plus(search_query)}"
        
        print(f"🔍 Navigating to: {search_url}")
        
        # Navigate to search - use 'domcontentloaded' instead of 'networkidle'
        # Google Maps never stops loading network requests
        try:
            await self.page.goto(search_url, wait_until="domcontentloaded", timeout=60000)
        except Exception as e:
            print(f"⚠️ Navigation warning: {e}")
        
        # Wait for initial load
        print("⏳ Waiting for page to load...")
        await asyncio.sleep(5)
        
        # Accept cookies if dialog appears
        await self._handle_cookies()
        
        # Wait for results container
        print("🔍 Looking for results...")
        await self._wait_for_results()
        
        # Scroll to load more results
        businesses = []
        previous_count = 0
        scroll_attempts = 0
        max_scroll_attempts = 15
        
        while len(businesses) < max_results and scroll_attempts < max_scroll_attempts:
            # Get current business cards
            cards = await self._get_business_cards()
            
            if len(cards) == previous_count:
                scroll_attempts += 1
            else:
                scroll_attempts = 0
                previous_count = len(cards)
            
            # Extract data from new cards
            for card in cards[len(businesses):]:
                if len(businesses) >= max_results:
                    break
                
                try:
                    business = await self._extract_business_from_card(card)
                    if business and business.name and business.name != "Unknown":
                        businesses.append(business)
                        print(f"  ✓ [{len(businesses)}/{max_results}] {business.name}")
                except Exception as e:
                    print(f"  ⚠️ Error extracting: {e}")
            
            # Scroll down to load more
            await self._scroll_results()
            await asyncio.sleep(scroll_pause)
        
        print(f"\n📊 Total scraped: {len(businesses)} businesses")
        return businesses
    
    async def _handle_cookies(self):
        """Handle cookie consent dialogs."""
        try:
            # Try different cookie button selectors
            selectors = [
                'button:has-text("Aceptar todo")',
                'button:has-text("Accept all")',
                'button:has-text("Rechazar todo")',
                'button:has-text("Reject all")',
                '[aria-label*="Accept"]',
                '[aria-label*="Aceptar"]'
            ]
            
            for selector in selectors:
                try:
                    button = self.page.locator(selector).first
                    if await button.is_visible(timeout=2000):
                        await button.click()
                        await asyncio.sleep(1)
                        print("✓ Cookies handled")
                        return
                except Exception:
                    continue
        except Exception:
            pass
    
    async def _wait_for_results(self):
        """Wait for search results to appear."""
        selectors = [
            'div[role="feed"]',
            'div[role="main"] div[role="article"]',
            'a[href*="/maps/place/"]'
        ]
        
        for selector in selectors:
            try:
                await self.page.wait_for_selector(selector, timeout=15000)
                print(f"✓ Found results with selector: {selector}")
                return
            except Exception:
                continue
        
        print("⚠️ Could not confirm results container, continuing anyway...")
    
    async def _get_business_cards(self) -> List:
        """Get all business card elements from the page."""
        # Try multiple selectors for business cards
        selectors = [
            'a[href*="/maps/place/"]',
            'div[role="feed"] > div > div > a',
            '[data-value="Search Results"] a'
        ]
        
        for selector in selectors:
            try:
                cards = await self.page.locator(selector).all()
                if cards:
                    return cards
            except Exception:
                continue
        
        return []
    
    async def _scroll_results(self):
        """Scroll the results panel to load more."""
        try:
            # Try to find and scroll the feed container
            feed = self.page.locator('div[role="feed"]').first
            if await feed.count() > 0:
                await feed.evaluate("el => el.scrollBy(0, 800)")
                return
            
            # Alternative: scroll the main panel
            main = self.page.locator('div[role="main"]').first
            if await main.count() > 0:
                await main.evaluate("el => el.scrollBy(0, 800)")
                return
                
        except Exception:
            # Fallback: use keyboard
            try:
                await self.page.keyboard.press("End")
            except Exception:
                pass
    
    async def _extract_business_from_card(self, card) -> Optional[ScrapedBusiness]:
        """Extract business data from a card element."""
        try:
            # Get basic info from card without clicking
            href = await card.get_attribute("href") or ""
            aria_label = await card.get_attribute("aria-label") or ""
            
            # Click on the card to open details panel
            await card.click()
            await asyncio.sleep(2)
            
            # Extract data from the details panel
            business = await self._extract_from_details_panel()
            
            if business:
                if not business.google_maps_url:
                    business.google_maps_url = href
                return business
            
            # Fallback: return basic info only
            if aria_label:
                return ScrapedBusiness(
                    name=aria_label,
                    google_maps_url=href
                )
            
        except Exception as e:
            # Try to extract basic info without clicking
            try:
                name = await card.get_attribute("aria-label")
                href = await card.get_attribute("href")
                
                if name:
                    return ScrapedBusiness(
                        name=name,
                        google_maps_url=href
                    )
            except Exception:
                pass
        
        return None
    
    async def _extract_from_details_panel(self) -> Optional[ScrapedBusiness]:
        """Extract business data from the details panel."""
        try:
            # Wait for details panel to load - look for specific business info elements
            await asyncio.sleep(1.5)
            
            # Extract name using multiple specific selectors
            # The business name is in the details panel, NOT the generic "Resultados" heading
            name = None
            
            # Selector priority order (most specific to less specific)
            name_selectors = [
                # These target the specific business name in the details panel
                'div[role="main"] h1.DUwDvf',           # Common class for business name
                'div[role="main"] h1.fontHeadlineLarge', # Alternative class
                'div[jstcache] h1.DUwDvf',              # With jstcache parent
                'h1.DUwDvf',                            # Direct class
                'h1.fontHeadlineLarge',                 # Alternative 
                'div[role="main"] h1:not(:first-child)', # Exclude first h1 ("Resultados")
            ]
            
            for selector in name_selectors:
                try:
                    elem = self.page.locator(selector).first
                    if await elem.count() > 0:
                        text = await elem.inner_text()
                        if text and text.strip() and text.strip().lower() not in ['resultados', 'results', 'buscar']:
                            name = text.strip()
                            break
                except Exception:
                    continue
            
            # Fallback: get all h1s and find one that's NOT "Resultados"
            if not name:
                try:
                    all_h1 = await self.page.locator('h1').all()
                    for h1 in all_h1:
                        text = await h1.inner_text()
                        if text and text.strip().lower() not in ['resultados', 'results', 'buscar', '']:
                            name = text.strip()
                            break
                except Exception:
                    pass
            
            # Last resort: get from the URL or aria-label
            if not name:
                try:
                    # Try to extract from URL which contains the business name
                    url = self.page.url
                    if '/place/' in url:
                        # URL format: /maps/place/Business+Name/@coords
                        import urllib.parse
                        place_part = url.split('/place/')[-1].split('/@')[0]
                        name = urllib.parse.unquote_plus(place_part).replace('+', ' ')
                except Exception:
                    pass
            
            if not name:
                return None
            
            # Extract other details
            address = await self._extract_address()
            phone = await self._extract_phone()
            website = await self._extract_website()
            rating, reviews = await self._extract_rating()
            category = await self._extract_category()
            
            # Get current URL for coordinates
            current_url = self.page.url
            lat, lng = self._extract_coords_from_url(current_url)
            
            return ScrapedBusiness(
                name=name.strip() if name else "Unknown",
                address=address,
                phone=phone,
                website=website,
                rating=rating,
                reviews_count=reviews,
                category=category,
                google_maps_url=current_url,
                latitude=lat,
                longitude=lng
            )
            
        except Exception as e:
            return None
    
    async def _extract_address(self) -> Optional[str]:
        """Extract address."""
        try:
            # Multiple selectors for address
            selectors = [
                'button[data-item-id="address"]',
                '[data-item-id="address"]',
                'button[aria-label*="Address"]',
                'button[aria-label*="Dirección"]'
            ]
            
            for selector in selectors:
                try:
                    elem = self.page.locator(selector).first
                    if await elem.count() > 0:
                        label = await elem.get_attribute("aria-label")
                        if label:
                            # Clean up "Address: ..." or "Dirección: ..."
                            return label.split(":", 1)[-1].strip() if ":" in label else label
                except Exception:
                    continue
        except Exception:
            pass
        return None
    
    async def _extract_phone(self) -> Optional[str]:
        """Extract phone number."""
        try:
            selectors = [
                'button[data-item-id*="phone"]',
                '[data-item-id*="phone"]',
                'button[aria-label*="Phone"]',
                'button[aria-label*="Teléfono"]',
                'a[href^="tel:"]'
            ]
            
            for selector in selectors:
                try:
                    elem = self.page.locator(selector).first
                    if await elem.count() > 0:
                        # Try href first (for tel: links)
                        href = await elem.get_attribute("href")
                        if href and href.startswith("tel:"):
                            return href.replace("tel:", "")
                        
                        # Try aria-label
                        label = await elem.get_attribute("aria-label")
                        if label:
                            # Extract phone number from label
                            match = re.search(r'[\d\s\+\-\(\)]{7,}', label)
                            if match:
                                return match.group().strip()
                except Exception:
                    continue
        except Exception:
            pass
        return None
    
    async def _extract_website(self) -> Optional[str]:
        """Extract website URL."""
        try:
            selectors = [
                'a[data-item-id="authority"]',
                'a[aria-label*="Website"]',
                'a[aria-label*="Sitio web"]',
                'a[href^="http"]:not([href*="google.com"])'
            ]
            
            for selector in selectors:
                try:
                    elem = self.page.locator(selector).first
                    if await elem.count() > 0:
                        href = await elem.get_attribute("href")
                        if href and "google" not in href.lower():
                            return href
                except Exception:
                    continue
        except Exception:
            pass
        return None
    
    async def _extract_rating(self) -> Tuple[Optional[float], Optional[int]]:
        """Extract rating and review count."""
        try:
            # Look for rating
            rating_selectors = [
                'span[role="img"][aria-label*="star"]',
                'span[role="img"][aria-label*="estrella"]',
                'div[role="img"][aria-label*="star"]',
                'div[role="img"][aria-label*="estrella"]'
            ]
            
            for selector in rating_selectors:
                try:
                    elem = self.page.locator(selector).first
                    if await elem.count() > 0:
                        aria_label = await elem.get_attribute("aria-label")
                        
                        # Parse "4.5 stars" or "4,5 estrellas"
                        match = re.search(r'(\d+[.,]?\d*)', aria_label or "")
                        if match:
                            rating = float(match.group(1).replace(",", "."))
                            
                            # Try to get review count
                            reviews = None
                            review_patterns = [
                                r'(\d+[\d,\.]*)\s*(?:review|reseña)',
                                r'\((\d+[\d,\.]*)\)'
                            ]
                            
                            for pattern in review_patterns:
                                review_match = re.search(pattern, aria_label or "", re.IGNORECASE)
                                if review_match:
                                    reviews = int(review_match.group(1).replace(",", "").replace(".", ""))
                                    break
                            
                            return rating, reviews
                except Exception:
                    continue
        except Exception:
            pass
        return None, None
    
    async def _extract_category(self) -> Optional[str]:
        """Extract business category."""
        try:
            selectors = [
                'button[jsaction*="category"]',
                'button[jsaction*="categoryClick"]',
                '[data-item-id*="category"]'
            ]
            
            for selector in selectors:
                try:
                    elem = self.page.locator(selector).first
                    if await elem.count() > 0:
                        text = await elem.inner_text()
                        if text:
                            return text.strip()
                except Exception:
                    continue
        except Exception:
            pass
        return None
    
    def _extract_coords_from_url(self, url: str) -> Tuple[Optional[float], Optional[float]]:
        """Extract latitude and longitude from Google Maps URL."""
        try:
            # URL format: .../@4.6097102,-74.0817499,17z/...
            match = re.search(r'@(-?\d+\.\d+),(-?\d+\.\d+)', url)
            if match:
                return float(match.group(1)), float(match.group(2))
        except Exception:
            pass
        return None, None
    
    async def search_with_details(
        self,
        query: str,
        location: str,
        max_results: int = 20
    ) -> Dict[str, Any]:
        """
        Search and return structured results with statistics.
        
        Returns:
            Dict with businesses and statistics
        """
        businesses = await self.search(query, location, max_results)
        
        with_website = [b for b in businesses if b.has_website]
        without_website = [b for b in businesses if not b.has_website]
        
        return {
            "query": query,
            "location": location,
            "total_found": len(businesses),
            "with_website": len(with_website),
            "without_website": len(without_website),
            "businesses": [b.to_dict() for b in businesses],
            "businesses_without_website": [b.to_dict() for b in without_website],
            "businesses_with_website": [b.to_dict() for b in with_website],
        }


# Convenience function for synchronous usage
def scrape_google_maps(
    query: str,
    location: str,
    max_results: int = 20,
    headless: bool = True
) -> List[Dict[str, Any]]:
    """
    Synchronous wrapper for scraping Google Maps.
    
    Args:
        query: What to search for
        location: Where to search
        max_results: Maximum results
        headless: Run without visible browser
    
    Returns:
        List of business dictionaries
    """
    async def _run():
        scraper = GoogleMapsScraper(headless=headless)
        try:
            await scraper.start()
            businesses = await scraper.search(query, location, max_results)
            return [b.to_dict() for b in businesses]
        finally:
            await scraper.close()
    
    return asyncio.run(_run())
