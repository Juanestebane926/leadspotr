"""
AI Analyzer for website analysis using LangChain.

Supports multiple AI providers:
- Google Gemini (FREE tier available) - https://aistudio.google.com/app/apikey
- OpenAI GPT models

Configure in .env:
    AI_PROVIDER=gemini  # or "openai"
    AI_MODEL=gemini-2.0-flash  # or "gpt-4o-mini"
    GOOGLE_GEMINI_API_KEY=your_key
    OPENAI_API_KEY=your_key  # if using OpenAI
"""
import os
import json
import asyncio
from typing import Optional, List, Dict, Any, Literal
from dataclasses import dataclass, asdict
from datetime import datetime

import httpx
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# LangChain imports
from langchain_core.messages import HumanMessage
from langchain_core.language_models.chat_models import BaseChatModel

load_dotenv()


# Common models for each provider (for reference only)
# NOTE: You can use ANY model name - these are just examples shown in the CLI.
# LangChain passes the model name directly to the API, so new models
# will work as long as they exist in the API.
AVAILABLE_MODELS = {
    "gemini": [
        "gemini-3.0-flash-preview",   # Latest model (recommended)
        "gemini-2.0-flash",           # Stable flash model
        "gemini-2.0-flash-lite",      # Lighter/faster version
        "gemini-1.5-flash",           # Previous generation
        "gemini-1.5-pro",             # Pro version (slower but more capable)
        # Add any new model here or just use it directly with --model
    ],
    "openai": [
        "gpt-5.2",                    # Latest GPT (recommended)
        "gpt-5.1",                    # GPT 5.1
        "gpt-5",                      # GPT 5 base
        "gpt-4o-mini",                # Fast and economical
        "gpt-4o",                     # Best quality (previous gen)
        # Add any new model here or just use it directly with --model
    ]
}

# Default models (used when no model is specified)
DEFAULT_MODELS = {
    "gemini": "gemini-3.0-flash-preview",
    "openai": "gpt-5.2"
}


@dataclass
class WebsiteAnalysis:
    """Result of AI analysis of a website."""
    business_name: str
    website_url: str
    
    # Scores (0-100)
    overall_score: int
    design_score: int
    functionality_score: int
    lead_score: int
    
    # Status
    is_accessible: bool
    is_mobile_friendly: bool
    has_ssl: bool
    
    # AI Analysis
    summary: str
    issues: List[str]
    opportunities: List[str]
    recommendation: str
    
    # Metadata
    analyzed_at: str
    ai_provider: str
    ai_model: str
    
    @property
    def is_good_lead(self) -> bool:
        """Check if this business is a good lead for web services."""
        return self.lead_score >= 60
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def get_llm(
    provider: Optional[str] = None,
    model: Optional[str] = None
) -> BaseChatModel:
    """
    Get a LangChain LLM based on provider and model.
    
    Args:
        provider: "gemini" or "openai". Defaults to AI_PROVIDER env var or "gemini"
        model: Model name. Defaults to AI_MODEL env var or provider's default
    
    Returns:
        LangChain chat model
    """
    provider = provider or os.getenv("AI_PROVIDER", "gemini").lower()
    model = model or os.getenv("AI_MODEL") or DEFAULT_MODELS.get(provider)
    
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        
        api_key = os.getenv("GOOGLE_GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError(
                "Gemini API key required.\n"
                "Get a FREE key at: https://aistudio.google.com/app/apikey\n"
                "Set as GOOGLE_GEMINI_API_KEY in .env"
            )
        
        return ChatGoogleGenerativeAI(
            model=model,
            google_api_key=api_key,
            temperature=0.3,
            max_output_tokens=1000
        )
    
    elif provider == "openai":
        from langchain_openai import ChatOpenAI
        
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError(
                "OpenAI API key required.\n"
                "Get a key at: https://platform.openai.com/api-keys\n"
                "Set as OPENAI_API_KEY in .env"
            )
        
        return ChatOpenAI(
            model=model,
            api_key=api_key,
            temperature=0.3,
            max_tokens=1000
        )
    
    else:
        raise ValueError(f"Unknown provider: {provider}. Use 'gemini' or 'openai'")


class AIWebsiteAnalyzer:
    """
    AI-powered website analyzer using LangChain.
    
    Supports multiple AI providers (Gemini, OpenAI) with easy switching.
    """
    
    def __init__(
        self,
        provider: Optional[str] = None,
        model: Optional[str] = None
    ):
        """
        Initialize the analyzer.
        
        Args:
            provider: AI provider ("gemini" or "openai")
            model: Model name (e.g., "gemini-2.0-flash", "gpt-4o-mini")
        """
        self.provider = provider or os.getenv("AI_PROVIDER", "gemini").lower()
        self.model = model or os.getenv("AI_MODEL") or DEFAULT_MODELS.get(self.provider)
        
        self.llm = get_llm(self.provider, self.model)
        self.http_client = httpx.AsyncClient(timeout=30.0)
    
    async def close(self):
        """Close the HTTP client."""
        await self.http_client.aclose()
    
    async def analyze_website(
        self,
        business_name: str,
        website_url: str
    ) -> WebsiteAnalysis:
        """
        Analyze a website using AI.
        
        Args:
            business_name: Name of the business
            website_url: URL of the website to analyze
        
        Returns:
            WebsiteAnalysis with scores and recommendations
        """
        # First, scrape the website content
        website_content = await self._scrape_website(website_url)
        
        if not website_content["accessible"]:
            return WebsiteAnalysis(
                business_name=business_name,
                website_url=website_url,
                overall_score=0,
                design_score=0,
                functionality_score=0,
                lead_score=100,  # Great lead - they need a new website!
                is_accessible=False,
                is_mobile_friendly=False,
                has_ssl=website_url.startswith("https"),
                summary="Website is not accessible or is broken.",
                issues=["Website could not be accessed"],
                opportunities=["Complete website redesign needed"],
                recommendation="PRIORITY LEAD - Website is broken/inaccessible. Offer complete website development.",
                analyzed_at=datetime.now().isoformat(),
                ai_provider=self.provider,
                ai_model=self.model
            )
        
        # Analyze with LLM
        analysis = await self._analyze_with_llm(
            business_name,
            website_url,
            website_content
        )
        
        return analysis
    
    async def analyze_multiple(
        self,
        businesses: List[Dict[str, Any]],
        on_progress: Optional[callable] = None
    ) -> List[WebsiteAnalysis]:
        """
        Analyze multiple businesses with websites.
        
        Args:
            businesses: List of business dicts with 'name' and 'website' keys
            on_progress: Optional callback(index, total, business_name, result)
        
        Returns:
            List of WebsiteAnalysis results
        """
        results = []
        
        for i, business in enumerate(businesses):
            name = business.get("name", "Unknown")
            website = business.get("website")
            
            if not website:
                continue
            
            try:
                result = await self.analyze_website(name, website)
                results.append(result)
                
                if on_progress:
                    on_progress(i + 1, len(businesses), name, result)
                    
            except Exception as e:
                print(f"  ⚠️ Error analyzing {name}: {e}")
            
            # Small delay to respect rate limits
            await asyncio.sleep(1)
        
        return results
    
    async def _scrape_website(self, url: str) -> Dict[str, Any]:
        """Scrape basic content from a website."""
        try:
            # Ensure URL has protocol
            if not url.startswith(("http://", "https://")):
                url = "https://" + url
            
            response = await self.http_client.get(
                url,
                follow_redirects=True,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                }
            )
            
            if response.status_code != 200:
                return {"accessible": False, "error": f"HTTP {response.status_code}"}
            
            html = response.text
            soup = BeautifulSoup(html, "html.parser")
            
            # Extract relevant content
            title = soup.title.string if soup.title else ""
            
            # Get meta description
            meta_desc = ""
            meta_tag = soup.find("meta", attrs={"name": "description"})
            if meta_tag:
                meta_desc = meta_tag.get("content", "")
            
            # Check for viewport meta (mobile-friendly indicator)
            has_viewport = soup.find("meta", attrs={"name": "viewport"}) is not None
            
            # Get main text content (limited)
            text_content = soup.get_text(separator=" ", strip=True)[:3000]
            
            # Check for common modern frameworks
            has_react = "react" in html.lower() or "_next" in html.lower()
            has_wordpress = "wp-content" in html.lower()
            has_bootstrap = "bootstrap" in html.lower()
            
            # Check for basic features
            has_forms = len(soup.find_all("form")) > 0
            has_images = len(soup.find_all("img")) > 0
            num_links = len(soup.find_all("a"))
            
            return {
                "accessible": True,
                "title": title,
                "meta_description": meta_desc,
                "has_viewport": has_viewport,
                "has_ssl": url.startswith("https"),
                "text_preview": text_content[:1500],
                "technologies": {
                    "react_or_next": has_react,
                    "wordpress": has_wordpress,
                    "bootstrap": has_bootstrap
                },
                "features": {
                    "has_forms": has_forms,
                    "has_images": has_images,
                    "num_links": num_links
                }
            }
            
        except Exception as e:
            return {"accessible": False, "error": str(e)}
    
    async def _analyze_with_llm(
        self,
        business_name: str,
        website_url: str,
        website_content: Dict[str, Any]
    ) -> WebsiteAnalysis:
        """Send website content to LLM for analysis."""
        
        prompt = f"""Analyze this business website and provide a JSON response.

Business: {business_name}
Website: {website_url}

Website Information:
- Title: {website_content.get('title', 'N/A')}
- Has SSL (HTTPS): {website_content.get('has_ssl', False)}
- Mobile-friendly (has viewport): {website_content.get('has_viewport', False)}
- Technologies: {website_content.get('technologies', {})}
- Features: {website_content.get('features', {})}
- Content preview: {website_content.get('text_preview', '')[:800]}

Analyze this website and respond with ONLY a valid JSON object (no markdown, no explanation):
{{
    "overall_score": <0-100 score for overall website quality>,
    "design_score": <0-100 score for visual design>,
    "functionality_score": <0-100 score for functionality>,
    "lead_score": <0-100 score indicating how good a lead this is for web services, higher = needs more help>,
    "is_mobile_friendly": <true/false>,
    "summary": "<brief 1-2 sentence summary of the website>",
    "issues": ["<issue 1>", "<issue 2>", ...],
    "opportunities": ["<opportunity 1>", "<opportunity 2>", ...],
    "recommendation": "<specific recommendation for approaching this business>"
}}

Consider:
- Outdated design = high lead score (they need help)
- Missing mobile support = high lead score  
- Broken features = high lead score
- Modern, well-designed site = low lead score (harder to sell to)
"""

        try:
            # Use LangChain to invoke the model
            message = HumanMessage(content=prompt)
            response = await asyncio.to_thread(
                self.llm.invoke,
                [message]
            )
            
            text = response.content
            
            # Clean and parse JSON
            text = text.strip()
            if text.startswith("```"):
                import re
                text = re.sub(r"```json?\n?", "", text)
                text = text.replace("```", "")
            
            analysis_data = json.loads(text)
            
            return WebsiteAnalysis(
                business_name=business_name,
                website_url=website_url,
                overall_score=analysis_data.get("overall_score", 50),
                design_score=analysis_data.get("design_score", 50),
                functionality_score=analysis_data.get("functionality_score", 50),
                lead_score=analysis_data.get("lead_score", 50),
                is_accessible=True,
                is_mobile_friendly=analysis_data.get("is_mobile_friendly", False),
                has_ssl=website_content.get("has_ssl", False),
                summary=analysis_data.get("summary", ""),
                issues=analysis_data.get("issues", []),
                opportunities=analysis_data.get("opportunities", []),
                recommendation=analysis_data.get("recommendation", ""),
                analyzed_at=datetime.now().isoformat(),
                ai_provider=self.provider,
                ai_model=self.model
            )
            
        except json.JSONDecodeError:
            return WebsiteAnalysis(
                business_name=business_name,
                website_url=website_url,
                overall_score=50,
                design_score=50,
                functionality_score=50,
                lead_score=50,
                is_accessible=True,
                is_mobile_friendly=website_content.get("has_viewport", False),
                has_ssl=website_content.get("has_ssl", False),
                summary="Analysis completed but parsing failed.",
                issues=["Could not fully analyze website"],
                opportunities=["Manual review recommended"],
                recommendation="Review this website manually.",
                analyzed_at=datetime.now().isoformat(),
                ai_provider=self.provider,
                ai_model=self.model
            )
        except Exception as e:
            raise Exception(f"LLM analysis failed: {e}")


# Backward compatibility alias
GeminiAnalyzer = AIWebsiteAnalyzer
