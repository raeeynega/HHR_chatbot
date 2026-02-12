
# translator.py
from transformers import MarianMTModel, MarianTokenizer
import torch

class EthiopianTranslator:
    def __init__(self):
        self.device = "cpu"
        print("🌍 Initializing Afaan Oromo Translator...")
        
        # Load Oromo models
        print("📚 Loading English→Oromo model...")
        self.en_om_tokenizer = MarianTokenizer.from_pretrained("Helsinki-NLP/opus-mt-en-om")
        self.en_om_model = MarianMTModel.from_pretrained("Helsinki-NLP/opus-mt-en-om")
        
        print("📚 Loading Oromo→English model...")
        self.om_en_tokenizer = MarianTokenizer.from_pretrained("Helsinki-NLP/opus-mt-om-en")
        self.om_en_model = MarianMTModel.from_pretrained("Helsinki-NLP/opus-mt-om-en")
        
        print("✅ Afaan Oromo models ready!")
    
    def en_to_om(self, text):
        """Translate English to Afaan Oromo"""
        try:
            inputs = self.en_om_tokenizer(text, return_tensors="pt", padding=True, truncation=True, max_length=512)
            translated = self.en_om_model.generate(**inputs, max_length=512, num_beams=4, early_stopping=True)
            result = self.en_om_tokenizer.decode(translated[0], skip_special_tokens=True)
            print(f"✅ en→om: '{text[:50]}...' -> '{result[:50]}...'")
            return result
        except Exception as e:
            print(f"❌ en→om error: {e}")
            return text
    
    def om_to_en(self, text):
        """Translate Afaan Oromo to English"""
        try:
            inputs = self.om_en_tokenizer(text, return_tensors="pt", padding=True, truncation=True, max_length=512)
            translated = self.om_en_model.generate(**inputs, max_length=512, num_beams=4, early_stopping=True)
            result = self.om_en_tokenizer.decode(translated[0], skip_special_tokens=True)
            print(f"✅ om→en: '{text[:50]}...' -> '{result[:50]}...'")
            return result
        except Exception as e:
            print(f"❌ om→en error: {e}")
            return text

# Create translator instance
print("🚀 Starting Afaan Oromo Translator...")
translator = EthiopianTranslator()
print("🎯 Translator ready!")
