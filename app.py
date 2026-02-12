# app.py - COMPLETE FIXED VERSION
# HHR questions → RAG database
# Non-HHR questions → DuckDuckGo
# All answers translated to user's language

import os
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np
import pickle
import datetime
import json

from translator import translator
from duckduckgo_search import duckduckgo
from faq_data import FAQ_DATABASE

app = FastAPI(title="HHR Health Chatbot")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

print("\n" + "="*80)
print("🏥 HHR HEALTH CHATBOT - HYBRID SEARCH")
print("="*80)
print("📋 FAQ: Instant answers about HHR")
print("📚 RAG: HHR document retrieval")
print("🦆 DuckDuckGo: ONLY for NON-HHR questions")
print("🌍 Translation: Answers in your language")
print("="*80)

# Load RAG components
model_path = "./models/multilingual-e5-base"
print("📚 Loading HHR knowledge base...")

try:
    model = SentenceTransformer(model_path, local_files_only=True)
    index = faiss.read_index('models/champs_index.faiss')
    with open('models/chunks.pkl', 'rb') as f:
        chunks = pickle.load(f)
    print(f"✅ Loaded {len(chunks)} HHR documents")
    RAG_READY = True
except Exception as e:
    print(f"❌ RAG not loaded: {e}")
    chunks = []
    RAG_READY = False

print("🦆 DuckDuckGo: ✅ READY (for non-HHR questions)")
print("="*80)

class Query(BaseModel):
    message: str
    faq_id: str = None

@app.get("/faqs")
def get_faqs():
    return FAQ_DATABASE

# ============= STRICT HHR DETECTION =============
def is_hhr_question(text):
    """Check if question is about HHR - STRICT matching only"""
    text_lower = text.lower()
    
    # ❌ NEVER treat these as HHR questions
    non_hhr_indicators = [
        'tomorrow', 'tommorow', 'tommorrow', 'tommoro', 'today', 'date', 'time', 
        'weather', 'news', 'president', 'prime minister', 'capital', 'population',
        'covid', 'corona', 'vaccine', 'malaria', 'hiv', 'aids', 'tb', 'tuberculosis',
        'diabetes', 'cancer', 'fever', 'headache', 'treatment', 'flu', 'cold',
        'symptoms', 'causes', 'prevention', 'cure', 'medicine', 'drug', 'hospital',
        'clinic', 'doctor', 'nurse', 'what is', 'who is', 'where is', 'how to',
        'how do i', 'when did', 'why is', 'capital of', 'president of',
        'population of', 'history of'
    ]
    
    # If it contains ANY non-HHR indicators, it's NOT an HHR question
    for word in non_hhr_indicators:
        if word in text_lower:
            print(f"❌ Not HHR - contains '{word}'")
            return False
    
    # ✅ ONLY these exact terms count as HHR
    hhr_keywords = [
        'hhr', 'hararghe', 'haramaya', 'nega assefa', 'laboratory', 
        'lshtm', 'catchment', 'kenya suleyman', 'harar',
        'professor assefa', 'dr nega', 'champs', 'surveillance site',
        'eastern ethiopia', '41,997', '41997', 'household',
        'accreditation', 'iso 15189', 'leaf', 'gclp', 'cdc',
        'folate', 'microbiologic assay', 'good clinical laboratory',
        'hararghe health', 'hhr laboratory', 'hhr partnership'
    ]
    
    # Must contain at least one HHR keyword
    for word in hhr_keywords:
        if word in text_lower:
            print(f"✅ HHR detected - contains '{word}'")
            return True
    
    print("❌ Not HHR - no keywords found")
    return False

# ============= LANGUAGE DETECTION =============
def detect_language(text):
    """Detect Afaan Oromo or English"""
    text_lower = text.lower()
    
    # Oromo indicators
    oromo_words = [
        'maal', 'dha', 'kan', 'akka', 'waa', 'gaaffii', 'deebii', 
        'eenyu', 'esso', 'fayyaa', 'akkam', 'nagaa', 'baga',
        'hhr', 'hararghe', 'haramaya', 'laboratorii', 'piroofeesar',
        'nega', 'assefa', 'kenya', 'suleyman', 'waa\'ee', 'himi',
        'argama', 'quunnamuu', 'akkamitti', 'gaafadhu', 'argatta'
    ]
    
    for word in oromo_words:
        if word in text_lower:
            return 'om'
    
    # Amharic indicators (simple check for Amharic characters)
    amharic_chars = ['ሀ', 'ለ', 'ሐ', 'መ', 'ሠ', 'ረ', 'ሰ', 'ሸ', 'ቀ', 'በ', 'ተ', 'ቸ', 'ኀ', 'ነ', 'ኘ', 'አ', 'ከ', 'ኸ', 'ወ', 'ዐ', 'ዘ', 'ዠ', 'የ', 'ደ', 'ጀ', 'ገ', 'ጠ', 'ጨ', 'ጰ', 'ጸ', 'ፀ', 'ፈ', 'ፐ']
    for char in amharic_chars:
        if char in text:
            return 'am'
    
    try:
        from langdetect import detect
        return detect(text)
    except:
        return 'en'

@app.post("/chat")
def chat(query: Query):
    try:
        user_text = query.message
        faq_id = query.faq_id
        
        print(f"\n📝 USER: {user_text}")
        print("-" * 50)
        
        # ============= CASE 1: FAQ BUTTON CLICKED =============
        if faq_id:
            print(f"🔖 FAQ clicked: {faq_id}")
            if faq_id.startswith('om_'):
                lang = 'om'
                faq_key = 'om'
            elif faq_id.startswith('am_'):
                lang = 'am'
                faq_key = 'am'
            else:
                lang = 'en'
                faq_key = 'en'
            
            for faq in FAQ_DATABASE[faq_key]:
                if faq['id'] == faq_id:
                    print(f"✅ FAQ answer ready")
                    return {
                        "reply": faq['answer'],
                        "language": lang,
                        "source": "faq"
                    }
        
        # ============= DETECT LANGUAGE =============
        lang = detect_language(user_text)
        print(f"🌍 Language: {lang}")
        
        # ============= TRANSLATE TO ENGLISH IF NEEDED =============
        if lang == 'om':
            english_query = translator.om_to_en(user_text)
            print(f"🔄 Oromo→English: {english_query[:100]}...")
        elif lang == 'am':
            english_query = translator.am_to_en(user_text)
            print(f"🔄 Amharic→English: {english_query[:100]}...")
        else:
            english_query = user_text
        
        # ============= DECISION TREE =============
        reply = None
        source = None
        
        # ===== CASE 1: DATE/TIME QUESTIONS (Handle locally) =====
        date_keywords = ['date', 'today', 'day', 'month', 'year', 'time', 'clock', 
                         'tomorrow', 'tommorow', 'tommorrow', 'tommoro']
        if any(k in english_query.lower() for k in date_keywords):
            now = datetime.datetime.now()
            
            if any(word in english_query.lower() for word in ['tomorrow', 'tommorow', 'tommorrow', 'tommoro']):
                tomorrow = now + datetime.timedelta(days=1)
                reply = f"Tomorrow's date is {tomorrow.strftime('%B %d, %Y')}."
            else:
                reply = f"Today's date is {now.strftime('%B %d, %Y')}. The time is {now.strftime('%I:%M %p')}."
            
            source = "local"
            print(f"📅 Local date answer: {reply}")
        
        # ===== CASE 2: HHR QUESTION → USE RAG =====
        elif is_hhr_question(english_query) and RAG_READY:
            print(f"📚 HHR question detected - using RAG database")
            
            # Create embedding
            q_embedding = model.encode([f"query: {english_query}"], normalize_embeddings=True)
            q_embedding = np.array(q_embedding).astype('float32')
            
            # Search index
            scores, indices = index.search(q_embedding, k=1)
            
            if scores[0][0] > 0.6 and indices[0][0] < len(chunks):
                reply = chunks[indices[0][0]]
                source = "hhr"
                print(f"✅ RAG match found (confidence: {scores[0][0]:.3f})")
            else:
                reply = "I couldn't find specific information about that in the HHR database. Please try rephrasing or ask a general health question."
                source = "not_found"
                print(f"⚠️ No good RAG match")
        
        # ===== CASE 3: EVERYTHING ELSE → DUCKDUCKGO =====
        else:
            print(f"🦆 Non-HHR question - sending to DuckDuckGo: '{english_query}'")
            reply = duckduckgo.safe_search(english_query)
            source = "duckduckgo" if reply else None
            
            if not reply:
                reply = "I couldn't find information about that. Please try asking differently."
                source = "not_found"
        
        # ============= TRANSLATE ANSWER BACK TO USER'S LANGUAGE =============
        final_reply = reply
        if lang == 'om' and reply and source in ['hhr', 'duckduckgo', 'local']:
            try:
                final_reply = translator.en_to_om(reply)
                print(f"🔄 English→Oromo: {final_reply[:100]}...")
            except Exception as e:
                print(f"⚠️ Oromo translation failed: {e}")
                final_reply = reply + "\n\n[Afaan Oromootti hiikuu hin danda'amne]"
        
        elif lang == 'am' and reply and source in ['hhr', 'duckduckgo', 'local']:
            try:
                final_reply = translator.en_to_am(reply)
                print(f"🔄 English→Amharic: {final_reply[:100]}...")
            except Exception as e:
                print(f"⚠️ Amharic translation failed: {e}")
                final_reply = reply + "\n\n[አማርኛ ትርጉም አልተሳካም]"
        
        return {
            "reply": final_reply,
            "language": lang,
            "source": source
        }
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return {
            "reply": f"Error processing your request. Please try again.",
            "language": "en",
            "source": "error"
        }

@app.get("/")
def root():
    return {
        "status": "✅ HHR Chatbot Active",
        "rag_documents": len(chunks) if RAG_READY else 0,
        "duckduckgo": "✅ Ready (FREE)",
        "languages": ["English", "Afaan Oromo", "Amharic"],
        "mode": "HHR → RAG | Non-HHR → DuckDuckGo"
    }

if __name__ == "__main__":
    import uvicorn
    print("\n🚀 Server starting at http://localhost:8000")
    print("📚 HHR questions → Your RAG database")
    print("🦆 Non-HHR questions → DuckDuckGo (FULL QUESTION)")
    print("🌍 All answers translated to your language")
    print("❌ Date/time → Local handling")
    print("="*80)
    uvicorn.run(app, host="127.0.0.1", port=8000)