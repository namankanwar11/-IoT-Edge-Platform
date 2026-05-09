import httpx
import asyncio
from bs4 import BeautifulSoup

class NetrunnerAgent:
    def __init__(self, swarm_bus=None, db_path=None):
        self.swarm_bus = swarm_bus
        self.db_path = db_path
        self.search_url = "https://duckduckgo.com/html/"
        self.headers = {"User-Agent": "Mozilla/5.0"}

    async def search(self, query):
        """Privacy-focused web search using Netrunner Uplink."""
        if self.swarm_bus:
            self.swarm_bus.publish("netrunner.uplink", {"message": f"Uplink active: searching for '{query}'"})
        
        print(f"NETRUNNER: Initiating uplink for query: {query}")
        try:
            async with httpx.AsyncClient(headers=self.headers) as client:
                response = await client.post(self.search_url, data={'q': query})
                soup = BeautifulSoup(response.text, 'html.parser')
                
                results = []
                for link in soup.find_all('a', class_='result__a', limit=3):
                    results.append({
                        "title": link.get_text(),
                        "link": link.get('href'),
                        "snippet": link.parent.parent.find('a', class_='result__snippet').get_text() if link.parent.parent.find('a', class_='result__snippet') else ""
                    })
                return results
        except Exception as e:
            return [{"error": f"Uplink Failed: {str(e)}"}]

    async def fetch_real_time_data(self, query):
        results = await self.search(query)
        formatted = "\n".join([f"- {r['title']}: {r['snippet']} ({r['link']})" for r in results])
        return f"NETRUNNER UPLINK DATA:\n{formatted}"
