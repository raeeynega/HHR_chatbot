# duckduckgo_search.py - ENHANCED with fallbacks
import requests
import json
import time

class DuckDuckGoSearch:
    def __init__(self):
        """Initialize DuckDuckGo Search - COMPLETELY FREE, NO API KEY"""
        self.available = True
        print("✅ DuckDuckGo Search READY!")
        print("   • 100% FREE - No API key needed")
        print("   • Unlimited searches")
        print("   • Enhanced fallback system")
    
    def search(self, query):
        """Search DuckDuckGo and return answer with multiple fallback methods"""
        if not query or len(query.strip()) < 3:
            return None
        
        query = query.strip()
        print(f"🦆 DuckDuckGo searching: '{query[:50]}...'")
        
        # ===== METHOD 1: Instant Answer API =====
        url = "https://api.duckduckgo.com/"
        params = {
            'q': query,
            'format': 'json',
            'no_html': 1,
            'skip_disambig': 1,
            't': 'hhr_chatbot'
        }
        
        try:
            response = requests.get(url, params=params, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                
                # Check for Instant Answer
                if data.get('AbstractText'):
                    answer = data['AbstractText']
                    source = data.get('AbstractSource', 'DuckDuckGo')
                    print(f"✅ Method 1: Instant Answer")
                    return f"{answer}\n\n📚 Source: {source}"
                
                # Check for Definition
                elif data.get('Definition'):
                    print(f"✅ Method 1: Definition")
                    return f"{data['Definition']}\n\n📚 Source: {data.get('DefinitionSource', 'DuckDuckGo')}"
                
                # Check for Related Topics
                elif data.get('RelatedTopics') and len(data['RelatedTopics']) > 0:
                    topic = data['RelatedTopics'][0]
                    if isinstance(topic, dict):
                        text = topic.get('Text', '')
                        if text:
                            print(f"✅ Method 1: Related Topic")
                            return f"{text}\n\n📚 Source: DuckDuckGo"
            
            # ===== METHOD 2: HTML Search (Fallback) =====
            print(f"🦆 Method 1 failed, trying HTML search...")
            html_url = f"https://html.duckduckgo.com/html/"
            html_params = {'q': query}
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            html_response = requests.post(html_url, data=html_params, headers=headers, timeout=5)
            
            if html_response.status_code == 200:
                html = html_response.text
                
                # Extract first result title
                import re
                title_match = re.search(r'<a[^>]*class="result__a"[^>]*>(.*?)</a>', html)
                snippet_match = re.search(r'<a[^>]*class="result__snippet"[^>]*>(.*?)</a>', html)
                
                if title_match:
                    title = re.sub(r'<[^>]+>', '', title_match.group(1))
                    snippet = re.sub(r'<[^>]+>', '', snippet_match.group(1)) if snippet_match else ''
                    
                    print(f"✅ Method 2: HTML Search")
                    return f"{title}\n\n{snippet}\n\n📚 Source: DuckDuckGo"
            
            # ===== METHOD 3: Lite Version (Last Resort) =====
            print(f"🦆 Method 2 failed, trying Lite version...")
            lite_url = f"https://lite.duckduckgo.com/lite/"
            lite_params = {'q': query}
            
            lite_response = requests.post(lite_url, data=lite_params, headers=headers, timeout=5)
            
            if lite_response.status_code == 200:
                lines = lite_response.text.split('\n')
                for i, line in enumerate(lines):
                    if 'https://' in line and i + 1 < len(lines):
                        title = lines[i + 1].strip()
                        if title and len(title) > 5:
                            print(f"✅ Method 3: Lite Search")
                            return f"{title}\n\n📚 Source: DuckDuckGo Lite"
            
            print(f"❌ All DuckDuckGo methods failed")
            return None
            
        except Exception as e:
            print(f"❌ DuckDuckGo search error: {e}")
            return None
    
    def safe_search(self, query):
        """Safe wrapper that always returns a string or None"""
        try:
            result = self.search(query)
            
            # Handle very short queries
            if not result and len(query.split()) <= 2:
                return f"I searched for '{query}' but didn't get a clear answer. Could you please ask a more specific question?"
            
            return result
        except:
            return None

# Global instance
duckduckgo = DuckDuckGoSearch()