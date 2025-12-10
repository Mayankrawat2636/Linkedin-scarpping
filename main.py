# from fastapi import FastAPI, HTTPException, Query
# from pydantic import BaseModel
# import requests
# from datetime import datetime
# import os
# import re
# from transformers import AutoTokenizer
# import gspread
# from google.oauth2.service_account import Credentials

# # Import scraper with error handling
# try:
#     from scraper import scrape_linkedin_company
#     SCRAPER_AVAILABLE = True
#     print("Scraper module loaded successfully")
# except ImportError as e:
#     print(f"Could not import scraper: {e}")
#     SCRAPER_AVAILABLE = False

# # Initialize tokenizer for Llama-3 compatible
# try:
#     tokenizer_used = "unsloth/llama-3-8b-Instruct"
#     tokenizer = AutoTokenizer.from_pretrained(tokenizer_used)
#     TOKENIZER_AVAILABLE = True
#     print("Llama-3 compatible tokenizer loaded successfully")
# except Exception as e:
#     try:
#         tokenizer = AutoTokenizer.from_pretrained("NousResearch/Meta-Llama-3-8B")
#         TOKENIZER_AVAILABLE = True
#         print("Fallback Llama-3 tokenizer loaded successfully")
#     except Exception as e2:
#         print(f"Could not load any Llama-3 tokenizer: {e}, {e2}")
#         TOKENIZER_AVAILABLE = False
#         tokenizer = None

# # Create FastAPI app instance
# app = FastAPI(
#     title="LinkedIn Scraper API - Enhanced with Link Removal",
#     description="API for scraping LinkedIn company data with NO reposts, emoji removal, link removal, and improved about section extraction",
#     version="2.3.0"
# )

# class LinkedInURL(BaseModel):
#     url: str

# # MongoDB configuration
# MONGO_API_URL = "http://4.240.112.254:8080/api/v1/data/ingest"
# MONGO_API_HEADERS = {
#     "Content-Type": "application/json",
#     "Authorization": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpZCI6IjY4YWQ0NzE3NDdkZmIyZTU5ZmZmNzIyOSIsImlhdCI6MTc1NjI3NjAzNywiZXhwIjoxNzU2MzYyNDM3fQ.i1fSS_qknOWwm9UrMLl2uqP7-Ok2eEi2ym2NpRCLfTM"
# }

# # Google Sheets configuration
# GOOGLE_SHEETS_SCOPE = [
#     'https://www.googleapis.com/auth/spreadsheets',
#     'https://www.googleapis.com/auth/drive'
# ]

# def remove_emojis(text):
#     """Remove emojis from text"""
#     if not text:
#         return ""
    
#     emoji_pattern = re.compile("["
#         u"\U0001F600-\U0001F64F"  # emoticons
#         u"\U0001F300-\U0001F5FF"  # symbols & pictographs
#         u"\U0001F680-\U0001F6FF"  # transport & map symbols
#         u"\U0001F1E0-\U0001F1FF"  # flags (iOS)
#         u"\U00002702-\U000027B0"
#         u"\U000024C2-\U0001F251"
#         u"\U0001F900-\U0001F9FF"  # Supplemental Symbols and Pictographs
#         u"\U0001FA70-\U0001FAFF"  # Symbols and Pictographs Extended-A
#         "]+", flags=re.UNICODE)
    
#     return emoji_pattern.sub(r'', text)

# def remove_links(text):
#     """Remove all types of links and URLs from text"""
#     if not text:
#         return ""
    
#     # Remove URLs (http, https, www, ftp, etc.)
#     text = re.sub(r'https?://[^\s<>"{}|\\^`[\]]+', '', text)
#     text = re.sub(r'www\.[^\s<>"{}|\\^`[\]]+', '', text)
#     text = re.sub(r'ftp://[^\s<>"{}|\\^`[\]]+', '', text)
    
#     # Remove email-like patterns that might be links
#     text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '', text)
    
#     # Remove common social media handles and hashtags that might be links
#     text = re.sub(r'@[A-Za-z0-9_]+', '', text)
#     text = re.sub(r'#[A-Za-z0-9_]+', '', text)
    
#     # Remove any remaining hyperlink text patterns
#     text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)  # Markdown links [text](url)
#     text = re.sub(r'<a[^>]*>([^<]+)</a>', r'\1', text)    # HTML links <a href="url">text</a>
    
#     # Remove "bit.ly" and other short URL patterns
#     text = re.sub(r'\b(?:bit\.ly|tinyurl|t\.co|goo\.gl|ow\.ly|short\.link)/\S+', '', text)
    
#     # Remove domain-like patterns (something.com, something.org, etc.)
#     text = re.sub(r'\b[a-zA-Z0-9.-]+\.(?:com|org|net|edu|gov|co|io|ai|tech|app|dev)\b', '', text)
    
#     # Clean up extra spaces left by link removal
#     text = re.sub(r'\s+', ' ', text).strip()
    
#     return text

# def count_tokens(text):
#     """Count tokens in text using the loaded Llama-3 tokenizer after removing emojis and links"""
#     if not TOKENIZER_AVAILABLE or not tokenizer or not text:
#         return 0
    
#     try:
#         # Remove emojis and links before counting tokens
#         clean_text = remove_emojis(text)
#         clean_text = remove_links(clean_text)
#         tokens = tokenizer.tokenize(clean_text)
#         return len(tokens)
#     except Exception as e:
#         print(f"Error counting tokens: {e}")
#         return 0

# def setup_google_sheets():
#     """Setup Google Sheets client"""
#     try:
#         creds_path = "google_credentials.json"
#         if not os.path.exists(creds_path):
#             print("Google credentials file not found. Creating template...")
#             create_credentials_template()
#             return None
        
#         credentials = Credentials.from_service_account_file(
#             creds_path, scopes=GOOGLE_SHEETS_SCOPE
#         )
#         client = gspread.authorize(credentials)
#         print("Google Sheets client setup successfully")
#         return client
#     except Exception as e:
#         print(f"Error setting up Google Sheets: {e}")
#         return None

# def create_credentials_template():
#     """Create a template for Google credentials"""
#     template = {
#         "type": "service_account",
#         "project_id": "your-project-id",
#         "private_key_id": "your-private-key-id",
#         "private_key": "your-private-key",
#         "client_email": "your-service-account-email",
#         "client_id": "your-client-id",
#         "auth_uri": "https://accounts.google.com/o/oauth2/auth",
#         "token_uri": "https://oauth2.googleapis.com/token",
#         "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
#         "client_x509_cert_url": "your-cert-url"
#     }
    
#     with open("google_credentials_template.json", "w") as f:
#         import json
#         json.dump(template, f, indent=2)
    
#     print("Created google_credentials_template.json - Please fill in your actual credentials and rename to google_credentials.json")

# def log_to_google_sheets(company_name, num_posts, total_tokens, tokens_per_post, scrape_date, engagement_data, about_length=0):
#     """Log scraping information to Google Sheets with about section length"""
#     try:
#         client = setup_google_sheets()
#         if not client:
#             return {"success": False, "error": "Google Sheets client not available"}
        
#         spreadsheet_name = "LinkedIn Scraping Log Enhanced"
#         try:
#             sheet = client.open(spreadsheet_name).sheet1
#         except gspread.SpreadsheetNotFound:
#             spreadsheet = client.create(spreadsheet_name)
#             sheet = spreadsheet.sheet1
            
#             headers = [
#                 "Company Name", 
#                 "Number of Posts", 
#                 "Total Tokens", 
#                 "Average Tokens per Post",
#                 "About Section Length (chars)",
#                 "Scraping Date",
#                 "Total Likes",
#                 "Total Comments",
#                 "Individual Post Tokens",
#                 "Engagement Details",
#                 "Data Quality Score"
#             ]
#             sheet.append_row(headers)
#             print(f"Created new Google Sheet: {spreadsheet_name}")
        
#         avg_tokens_per_post = total_tokens / num_posts if num_posts > 0 else 0
        
#         # Extract engagement data (likes and comments only)
#         total_likes = sum(post.get('likes', 0) for post in engagement_data)
#         total_comments = sum(post.get('comments', 0) for post in engagement_data)
        
#         # Calculate data quality score based on about section and posts
#         quality_score = 0
#         if about_length > 50:
#             quality_score += 25  # Good about section
#         if num_posts > 5:
#             quality_score += 25  # Good number of posts
#         if total_likes > 0:
#             quality_score += 25  # Has engagement
#         if avg_tokens_per_post > 20:
#             quality_score += 25  # Meaningful post content
        
#         print(f"Logging to sheets - L:{total_likes} C:{total_comments}, About:{about_length} chars, Quality:{quality_score}%")
        
#         row_data = [
#             company_name,
#             num_posts,
#             total_tokens,
#             round(avg_tokens_per_post, 2),
#             about_length,
#             scrape_date,
#             total_likes,
#             total_comments,
#             str(tokens_per_post),
#             str(engagement_data),
#             f"{quality_score}%"
#         ]
        
#         sheet.append_row(row_data)
        
#         return {
#             "success": True,
#             "message": f"Data logged to Google Sheets: {spreadsheet_name}",
#             "sheet_url": f"https://docs.google.com/spreadsheets/d/{sheet.spreadsheet.id}",
#             "engagement_summary": {
#                 "total_likes": total_likes,
#                 "total_comments": total_comments
#             }
#         }
        
#     except Exception as e:
#         return {
#             "success": False,
#             "error": f"Failed to log to Google Sheets: {str(e)}"
#         }

# def format_scraped_data_to_modified_format(scraped_data):
#     """Format scraped data with enhanced cleaning (emojis and links removal)"""
#     try:
#         if not scraped_data or "data" not in scraped_data:
#             return []
        
#         formatted_result = []
        
#         for company_data in scraped_data["data"]:
#             company_details = company_data.get("companyDetails", {})
#             posts = company_data.get("Posts", [])
#             metadata = company_data.get("metadata", {})
            
#             # 1. Company details object with enhanced cleaning
#             company_name_clean = remove_emojis(remove_links(company_details.get("name", "")))
#             company_about_clean = remove_emojis(remove_links(company_details.get("about", "")))
#             company_location_clean = remove_emojis(remove_links(company_details.get("location", "")))
            
#             company_info = {
#                 "name": {
#                     "text": company_name_clean,
#                     "tokens": count_tokens(company_name_clean)
#                 },
#                 "about": {
#                     "text": company_about_clean,
#                     "tokens": count_tokens(company_about_clean)
#                 },
#                 "location": {
#                     "text": company_location_clean,
#                     "tokens": count_tokens(company_location_clean)
#                 }
#             }
#             formatted_result.append(company_info)
            
#             # 2. Posts object with enhanced cleaning
#             posts_data = {"Posts": []}
#             total_post_tokens = 0
            
#             for post in posts:
#                 # Remove emojis and links from post text
#                 original_text = post.get("text", "")
#                 cleaned_text = remove_emojis(remove_links(original_text))
#                 post_tokens = count_tokens(cleaned_text)
#                 total_post_tokens += post_tokens
                
#                 stats = post.get("stats", {})
                
#                 post_obj = {
#                     "text": cleaned_text,
#                     "tokens": post_tokens,
#                     "stats": {
#                         "likes": stats.get("likes", 0),
#                         "comments": stats.get("comments", 0)
#                         # NO reposts field
#                     },
#                     "date": post.get("date", "unknown")
#                 }
#                 posts_data["Posts"].append(post_obj)
#                 print(f"API formatting post: {len(cleaned_text)} chars -> {post_tokens} tokens, L:{post_obj['stats']['likes']} C:{post_obj['stats']['comments']}")
            
#             formatted_result.append(posts_data)
            
#             # 3. Enhanced metadata object with total tokens calculation
#             company_tokens = (company_info["name"]["tokens"] + 
#                             company_info["about"]["tokens"] + 
#                             company_info["location"]["tokens"])
#             total_tokens = company_tokens + total_post_tokens
            
#             metadata_obj = {
#                 "metadata": {
#                     "numberOfPosts": len(posts),
#                     "scrapingDate": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
#                     "totalTokens": total_tokens,
#                     "tokenizerUsed": tokenizer_used,
#                     "tokenizerAvailable": TOKENIZER_AVAILABLE
#                 }
#             }
#             formatted_result.append(metadata_obj)
        
#         return formatted_result
        
#     except Exception as e:
#         print(f"Error formatting scraped data: {e}")
#         return []

# def upload_data_to_mongodb(data):
#     """Upload enhanced data to MongoDB via API"""
#     try:
#         print(f"Uploading enhanced data to MongoDB: {MONGO_API_URL}")
        
#         # Log some details about what we're uploading
#         if data and len(data) >= 3:
#             company_info = data[0]
#             posts_info = data[1]
#             metadata_info = data[2]
            
#             print(f"Company: {company_info.get('name', {}).get('text', 'Unknown')[:50]}...")
#             print(f"About length: {len(company_info.get('about', {}).get('text', ''))} chars")
#             print(f"Posts: {len(posts_info.get('Posts', []))}")
#             print(f"Total tokens: {metadata_info.get('metadata', {}).get('totalTokens', 0)}")
        
#         response = requests.post(
#             MONGO_API_URL,
#             headers=MONGO_API_HEADERS,
#             json=data,
#             timeout=30
#         )
#         response.raise_for_status()
        
#         result = {
#             "message": "Enhanced data uploaded successfully to MongoDB",
#             "status_code": response.status_code
#         }
        
#         try:
#             result["mongodb_response"] = response.json()
#         except:
#             result["mongodb_response"] = {"message": "Upload successful"}
            
#         print("MongoDB upload successful with enhanced data")
#         return result
        
#     except requests.exceptions.RequestException as e:
#         error_result = {
#             "error": f"MongoDB upload failed: {str(e)}",
#             "mongodb_response": None
#         }
#         print(f"MongoDB upload failed: {e}")
#         return error_result

# @app.get("/")
# def root():
#     """Root endpoint - API status"""
#     return {
#         "message": "LinkedIn Scraper API v2.3 - Enhanced with Link Removal & Improved About Section",
#         "status": "active",
#         "scraper_available": SCRAPER_AVAILABLE,
#         "tokenizer_available": TOKENIZER_AVAILABLE,
#         "tokenizer_model": "Llama-3 compatible",
#         "enhancements": [
#             "Removed reposts from output completely",
#             "Added emoji removal from all text content", 
#             "Added comprehensive link removal functionality",
#             "Enhanced about section extraction with multiple strategies",
#             "Improved token counting after text cleaning",
#             "Enhanced data quality scoring in Google Sheets",
#             "Better filtering to ensure about content is not post content"
#         ],
#         "features": [
#             "LinkedIn company scraping with enhanced cleaning",
#             "Likes and comments extraction only (no reposts)",
#             "Comprehensive emoji and link removal",
#             "Improved about section extraction",
#             "Enhanced token counting accuracy",
#             "Data quality assessment",
#             "MongoDB integration with enhanced data",
#             "Google Sheets logging with quality metrics"
#         ],
#         "cleaning_features": {
#             "emoji_removal": "Unicode ranges for all emoji types",
#             "link_removal": [
#                 "HTTP/HTTPS URLs",
#                 "WWW links", 
#                 "FTP links",
#                 "Email addresses",
#                 "Social media handles (@username)",
#                 "Hashtags (#hashtag)",
#                 "Short URLs (bit.ly, t.co, etc.)",
#                 "Domain patterns (.com, .org, etc.)",
#                 "Markdown and HTML link formats"
#             ],
#             "about_section": [
#                 "Multiple extraction strategies",
#                 "Content filtering to avoid post data",
#                 "Meta description fallback",
#                 "Company-specific keyword validation"
#             ]
#         }
#     }

# @app.get("/health")
# def health_check():
#     """Health check endpoint"""
#     return {
#         "status": "healthy",
#         "service": "linkedin-scraper-api-v2.3-enhanced",
#         "scraper_module": "loaded" if SCRAPER_AVAILABLE else "not loaded",
#         "tokenizer_module": "loaded (Llama-3)" if TOKENIZER_AVAILABLE else "not loaded",
#         "features": "Enhanced: No reposts, emoji removal, link removal, improved about extraction",
#         "data_quality": "Enhanced cleaning and validation"
#     }

# @app.post("/test")
# def test_mongodb():
#     """Test MongoDB connection with enhanced sample data"""
#     sample_text_with_emojis_and_links = "This is a test company with emojis and links https://example.com for testing! Visit www.test.com"
#     cleaned_sample = remove_emojis(remove_links(sample_text_with_emojis_and_links))
    
#     sample_data = [
#         {
#             "name": {
#                 "text": "Test Company Enhanced",
#                 "tokens": count_tokens("Test Company Enhanced")
#             },
#             "about": {
#                 "text": cleaned_sample,
#                 "tokens": count_tokens(cleaned_sample)
#             },
#             "location": {
#                 "text": "Test Location, Country",
#                 "tokens": count_tokens("Test Location, Country")
#             }
#         },
#         {
#             "Posts": [
#                 {
#                     "text": remove_emojis(remove_links("Sample post content for testing https://link.com")),
#                     "tokens": count_tokens(remove_emojis(remove_links("Sample post content for testing https://link.com"))),
#                     "stats": {
#                         "likes": 15,
#                         "comments": 3
#                     },
#                     "date": "1w"
#                 }
#             ]
#         },
#         {
#             "metadata": {
#                 "numberOfPosts": 1,
#                 "scrapingDate": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
#                 "totalTokens": 25,
#                 "tokenizerUsed": tokenizer_used,
#                 "tokenizerAvailable": TOKENIZER_AVAILABLE
#             }
#         }
#     ]
    
#     upload_result = upload_data_to_mongodb(sample_data)
    
#     return {
#         "message": "Test endpoint with enhanced cleaning executed",
#         "sample_data": sample_data,
#         "mongodb_upload": upload_result,
#         "test_status": "passed" if "error" not in upload_result else "failed",
#         "cleaning_demo": {
#             "original": sample_text_with_emojis_and_links,
#             "cleaned": cleaned_sample,
#             "tokens_after_cleaning": count_tokens(cleaned_sample)
#         }
#     }

# @app.post("/scrape")
# def scrape_linkedin_company_endpoint(
#     data: LinkedInURL,
#     upload_to_db: bool = Query(True, description="Whether to upload scraped data to MongoDB"),
#     log_to_sheets: bool = Query(True, description="Whether to log scraping info to Google Sheets")
# ):
#     """Main scraping endpoint with enhanced cleaning and about section extraction"""
    
#     if not SCRAPER_AVAILABLE:
#         raise HTTPException(
#             status_code=503,
#             detail="Scraper module not available. Please check scraper.py and dependencies."
#         )
    
#     if not data.url.startswith("https://www.linkedin.com/company/"):
#         raise HTTPException(
#             status_code=400,
#             detail="Please provide a valid LinkedIn company URL (https://www.linkedin.com/company/...)"
#         )
    
#     try:
#         print(f"Starting enhanced scraping for: {data.url}")
#         print(f"MongoDB upload: {'Enabled' if upload_to_db else 'Disabled'}")
#         print(f"Google Sheets logging: {'Enabled' if log_to_sheets else 'Disabled'}")
#         print("Enhanced features: Emoji removal, link removal, improved about extraction")
        
#         # Scrape LinkedIn data with enhanced features
#         scraped_data = scrape_linkedin_company(data.url)
#         print("Enhanced scraping completed")
        
#         # Format data with enhanced cleaning
#         formatted_data = format_scraped_data_to_modified_format(scraped_data)
#         print("Data formatting completed with enhanced cleaning")
        
#         response = {
#             "data": formatted_data,
#             "url_scraped": data.url,
#             "mongodb_upload_requested": upload_to_db,
#             "google_sheets_logging_requested": log_to_sheets
#         }
        
#         # Extract enhanced metadata for logging
#         if formatted_data and len(formatted_data) >= 3:
#             company_info = formatted_data[0]
#             posts_info = formatted_data[1]
#             metadata_info = formatted_data[2]
            
#             company_name = company_info.get("name", {}).get("text", "Unknown")
#             about_text = company_info.get("about", {}).get("text", "")
#             about_length = len(about_text)
#             num_posts = metadata_info.get("metadata", {}).get("numberOfPosts", 0)
#             total_tokens = metadata_info.get("metadata", {}).get("totalTokens", 0)
            
#             tokens_per_post = []
#             engagement_data = []
#             for post in posts_info.get("Posts", []):
#                 post_tokens = post.get("tokens", 0)
#                 tokens_per_post.append(post_tokens)
                
#                 stats = post.get("stats", {})
#                 engagement_data.append({
#                     "likes": stats.get("likes", 0),
#                     "comments": stats.get("comments", 0)
#                 })
            
#             scrape_date = metadata_info.get("metadata", {}).get("scrapingDate", "")
            
#             # Enhanced Google Sheets logging
#             if log_to_sheets:
#                 print(f"Logging to Google Sheets with enhanced data - About: {about_length} chars")
#                 sheets_result = log_to_google_sheets(
#                     company_name, num_posts, total_tokens, tokens_per_post, 
#                     scrape_date, engagement_data, about_length
#                 )
#                 response["google_sheets_logging"] = sheets_result
        
#         # Enhanced MongoDB upload
#         if upload_to_db:
#             print("Uploading enhanced data to MongoDB...")
#             upload_result = upload_data_to_mongodb(formatted_data)
#             response["mongodb_upload"] = upload_result
        
#         return response
        
#     except Exception as e:
#         print(f"Enhanced scraping error: {e}")
#         raise HTTPException(
#             status_code=500,
#             detail=f"Enhanced scraping failed: {str(e)}"
#         )

# @app.get("/text-cleaning-demo")
# def text_cleaning_demo():
#     """Demo endpoint to show text cleaning capabilities"""
#     sample_texts = [
#         "Check out our amazing product! Visit https://oursite.com for more info",
#         "We're hiring! Apply at jobs.company.com or email us at hr@company.com",
#         "Great news everyone! Read more: bit.ly/news123",
#         "Follow us on social media! www.company.com/social"
#     ]
    
#     cleaned_results = []
#     for text in sample_texts:
#         cleaned = remove_emojis(remove_links(text))
#         cleaned_results.append({
#             "original": text,
#             "after_emoji_removal": remove_emojis(text),
#             "after_link_removal": remove_links(text),
#             "fully_cleaned": cleaned,
#             "tokens": count_tokens(cleaned)
#         })
    
#     return {
#         "message": "Text cleaning demonstration",
#         "cleaning_capabilities": {
#             "emojis": "All Unicode emoji ranges",
#             "links": "URLs, domains, emails, social handles, hashtags",
#             "tokenization": "Llama-3 compatible after cleaning"
#         },
#         "demo_results": cleaned_results
#     }

# # Startup event
# @app.on_event("startup")
# async def startup_event():
#     print("LinkedIn Scraper API v2.3 Enhanced starting up...")
#     print(f"Scraper module: {'Available' if SCRAPER_AVAILABLE else 'Not Available'}")
#     print(f"Tokenizer module: {'Available (Llama-3)' if TOKENIZER_AVAILABLE else 'Not Available'}")
#     print(f"MongoDB endpoint: {MONGO_API_URL}")
#     print("Enhanced features: Emoji removal, Link removal, Improved about section extraction")
#     print("Data quality: Enhanced cleaning and validation")
    
#     if os.path.exists("google_credentials.json"):
#         print("Google Sheets: Credentials file found")
#     else:
#         print("Google Sheets: Credentials file not found")

# # Shutdown event  
# @app.on_event("shutdown")
# async def shutdown_event():
#     print("LinkedIn Scraper API v2.3 Enhanced shutting down...")

# if __name__ == "__main__":
#     import uvicorn
#     print("Starting enhanced development server...")
#     uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
import requests
from datetime import datetime
import os
import re
from transformers import AutoTokenizer
import gspread
from google.oauth2.service_account import Credentials

# Import scraper with error handling
try:
    from scraper import scrape_linkedin_company
    SCRAPER_AVAILABLE = True
    print("Scraper module loaded successfully")
except ImportError as e:
    print(f"Could not import scraper: {e}")
    SCRAPER_AVAILABLE = False

# Initialize tokenizer for Llama-3 compatible
try:
    tokenizer_used = "unsloth/llama-3-8b-Instruct"
    tokenizer = AutoTokenizer.from_pretrained(tokenizer_used)
    TOKENIZER_AVAILABLE = True
    print("Llama-3 compatible tokenizer loaded successfully")
except Exception as e:
    try:
        tokenizer = AutoTokenizer.from_pretrained("NousResearch/Meta-Llama-3-8B")
        TOKENIZER_AVAILABLE = True
        print("Fallback Llama-3 tokenizer loaded successfully")
    except Exception as e2:
        print(f"Could not load any Llama-3 tokenizer: {e}, {e2}")
        TOKENIZER_AVAILABLE = False
        tokenizer = None

# Create FastAPI app instance
app = FastAPI(
    title="LinkedIn Scraper API - Enhanced with Link Removal",
    description="API for scraping LinkedIn company data with NO reposts, emoji removal, link removal, and improved about section extraction",
    version="2.3.0"
)

class LinkedInURL(BaseModel):
    url: str

# MongoDB configuration
MONGO_API_URL = "http://4.240.112.254:8080/api/v1/data/ingest"
MONGO_API_HEADERS = {
    "Content-Type": "application/json",
    "Authorization": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpZCI6IjY4YWQ0NzE3NDdkZmIyZTU5ZmZmNzIyOSIsImlhdCI6MTc1NjI3NjAzNywiZXhwIjoxNzU2MzYyNDM3fQ.i1fSS_qknOWwm9UrMLl2uqP7-Ok2eEi2ym2NpRCLfTM"
}

# Google Sheets configuration
GOOGLE_SHEETS_SCOPE = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive'
]

def remove_emojis(text):
    """Remove emojis from text"""
    if not text:
        return ""
    
    emoji_pattern = re.compile("["
        u"\U0001F600-\U0001F64F"  # emoticons
        u"\U0001F300-\U0001F5FF"  # symbols & pictographs
        u"\U0001F680-\U0001F6FF"  # transport & map symbols
        u"\U0001F1E0-\U0001F1FF"  # flags (iOS)
        u"\U00002702-\U000027B0"
        u"\U000024C2-\U0001F251"
        u"\U0001F900-\U0001F9FF"  # Supplemental Symbols and Pictographs
        u"\U0001FA70-\U0001FAFF"  # Symbols and Pictographs Extended-A
        "]+", flags=re.UNICODE)
    
    return emoji_pattern.sub(r'', text)

def remove_links(text):
    """Remove all types of links and URLs from text"""
    if not text:
        return ""
    
    # Remove URLs (http, https, www, ftp, etc.)
    text = re.sub(r'https?://[^\s<>"{}|\\^`[\]]+', '', text)
    text = re.sub(r'www\.[^\s<>"{}|\\^`[\]]+', '', text)
    text = re.sub(r'ftp://[^\s<>"{}|\\^`[\]]+', '', text)
    
    # Remove email-like patterns that might be links
    text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '', text)
    
    # Remove common social media handles and hashtags that might be links
    text = re.sub(r'@[A-Za-z0-9_]+', '', text)
    text = re.sub(r'#[A-Za-z0-9_]+', '', text)
    
    # Remove any remaining hyperlink text patterns
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)  # Markdown links [text](url)
    text = re.sub(r'<a[^>]*>([^<]+)</a>', r'\1', text)    # HTML links <a href="url">text</a>
    
    # Remove "bit.ly" and other short URL patterns
    text = re.sub(r'\b(?:bit\.ly|tinyurl|t\.co|goo\.gl|ow\.ly|short\.link)/\S+', '', text)
    
    # Remove domain-like patterns (something.com, something.org, etc.)
    text = re.sub(r'\b[a-zA-Z0-9.-]+\.(?:com|org|net|edu|gov|co|io|ai|tech|app|dev)\b', '', text)
    
    # Clean up extra spaces left by link removal
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text

def count_tokens(text):
    """Count tokens in text using the loaded Llama-3 tokenizer after removing emojis and links"""
    if not TOKENIZER_AVAILABLE or not tokenizer or not text:
        return 0
    
    try:
        # Remove emojis and links before counting tokens
        clean_text = remove_emojis(text)
        clean_text = remove_links(clean_text)
        tokens = tokenizer.tokenize(clean_text)
        return len(tokens)
    except Exception as e:
        print(f"Error counting tokens: {e}")
        return 0

def setup_google_sheets():
    """Setup Google Sheets client"""
    try:
        creds_path = "google_credentials.json"
        if not os.path.exists(creds_path):
            print("Google credentials file not found. Creating template...")
            create_credentials_template()
            return None
        
        credentials = Credentials.from_service_account_file(
            creds_path, scopes=GOOGLE_SHEETS_SCOPE
        )
        client = gspread.authorize(credentials)
        print("Google Sheets client setup successfully")
        return client
    except Exception as e:
        print(f"Error setting up Google Sheets: {e}")
        return None

def create_credentials_template():
    """Create a template for Google credentials"""
    template = {
        "type": "service_account",
        "project_id": "your-project-id",
        "private_key_id": "your-private-key-id",
        "private_key": "your-private-key",
        "client_email": "your-service-account-email",
        "client_id": "your-client-id",
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
        "client_x509_cert_url": "your-cert-url"
    }
    
    with open("google_credentials_template.json", "w") as f:
        import json
        json.dump(template, f, indent=2)
    
    print("Created google_credentials_template.json - Please fill in your actual credentials and rename to google_credentials.json")

def log_to_google_sheets(company_name, num_posts, total_tokens, tokens_per_post, scrape_date, engagement_data, about_length=0):
    """Log scraping information to Google Sheets with about section length"""
    try:
        client = setup_google_sheets()
        if not client:
            return {"success": False, "error": "Google Sheets client not available"}
        
        spreadsheet_name = "LinkedIn Scraping Log Enhanced"
        try:
            sheet = client.open(spreadsheet_name).sheet1
        except gspread.SpreadsheetNotFound:
            spreadsheet = client.create(spreadsheet_name)
            sheet = spreadsheet.sheet1
            
            headers = [
                "Company Name", 
                "Number of Posts", 
                "Total Tokens", 
                "Average Tokens per Post",
                "About Section Length (chars)",
                "Scraping Date",
                "Total Likes",
                "Total Comments",
                "Individual Post Tokens",
                "Engagement Details",
                "Data Quality Score"
            ]
            sheet.append_row(headers)
            print(f"Created new Google Sheet: {spreadsheet_name}")
        
        avg_tokens_per_post = total_tokens / num_posts if num_posts > 0 else 0
        
        # Extract engagement data (likes and comments only)
        total_likes = sum(post.get('likes', 0) for post in engagement_data)
        total_comments = sum(post.get('comments', 0) for post in engagement_data)
        
        # Calculate data quality score based on about section and posts
        quality_score = 0
        if about_length > 50:
            quality_score += 25  # Good about section
        if num_posts > 5:
            quality_score += 25  # Good number of posts
        if total_likes > 0:
            quality_score += 25  # Has engagement
        if avg_tokens_per_post > 20:
            quality_score += 25  # Meaningful post content
        
        print(f"Logging to sheets - L:{total_likes} C:{total_comments}, About:{about_length} chars, Quality:{quality_score}%")
        
        row_data = [
            company_name,
            num_posts,
            total_tokens,
            round(avg_tokens_per_post, 2),
            about_length,
            scrape_date,
            total_likes,
            total_comments,
            str(tokens_per_post),
            str(engagement_data),
            f"{quality_score}%"
        ]
        
        sheet.append_row(row_data)
        
        return {
            "success": True,
            "message": f"Data logged to Google Sheets: {spreadsheet_name}",
            "sheet_url": f"https://docs.google.com/spreadsheets/d/{sheet.spreadsheet.id}",
            "engagement_summary": {
                "total_likes": total_likes,
                "total_comments": total_comments
            }
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to log to Google Sheets: {str(e)}"
        }

def format_scraped_data_to_modified_format(scraped_data):
    """Format scraped data to the new nested structure"""
    try:
        if not scraped_data or "data" not in scraped_data:
            return {"data": {}}
        
        company_data = scraped_data["data"][0]
        company_details = company_data.get("companyDetails", {})
        posts = company_data.get("Posts", [])
        metadata = company_data.get("metadata", {})
        
        # Clean company details
        company_name_clean = remove_emojis(remove_links(company_details.get("name", "")))
        company_about_clean = remove_emojis(remove_links(company_details.get("about", "")))
        company_location_clean = remove_emojis(remove_links(company_details.get("location", "")))
        
        # Format company info
        company_info = {
            "name": {
                "text": company_name_clean,
                "tokens": count_tokens(company_name_clean)
            },
            "about": {
                "text": company_about_clean,
                "tokens": count_tokens(company_about_clean)
            },
            "location": {
                "text": company_location_clean,
                "tokens": count_tokens(company_location_clean)
            }
        }
        
        # Format posts
        formatted_posts = []
        for post in posts:
            original_text = post.get("text", "")
            cleaned_text = remove_emojis(remove_links(original_text))
            post_tokens = count_tokens(cleaned_text)
            
            stats = post.get("stats", {})
            
            post_obj = {
                "text": cleaned_text,
                "tokens": post_tokens,
                "stats": {
                    "likes": stats.get("likes", 0),
                    "comments": stats.get("comments", 0)
                },
                "date": post.get("date", "unknown")
            }
            formatted_posts.append(post_obj)
            print(f"API formatting post: {len(cleaned_text)} chars -> {post_tokens} tokens, L:{post_obj['stats']['likes']} C:{post_obj['stats']['comments']}")
        
        # Format metadata
        metadata_obj = {
            "tokenizer_used": tokenizer_used,
            "scraping_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        # Create the new nested structure
        result = {
            "data": {
                "company_info": company_info,
                "posts": formatted_posts,
                "key_contacts": [],  # Empty array as per format
                "metadata": metadata_obj
            }
        }
        
        return result
        
    except Exception as e:
        print(f"Error formatting scraped data: {e}")
        return {"data": {}}

def upload_data_to_mongodb(data):
    """Upload enhanced data to MongoDB via API"""
    try:
        print(f"Uploading enhanced data to MongoDB: {MONGO_API_URL}")
        
        # Log some details about what we're uploading
        if data and "data" in data:
            company_info = data["data"].get("company_info", {})
            posts_info = data["data"].get("posts", [])
            
            print(f"Company: {company_info.get('name', {}).get('text', 'Unknown')[:50]}...")
            print(f"About length: {len(company_info.get('about', {}).get('text', ''))} chars")
            print(f"Posts: {len(posts_info)}")
        
        response = requests.post(
            MONGO_API_URL,
            headers=MONGO_API_HEADERS,
            json=data,
            timeout=30
        )
        response.raise_for_status()
        
        result = {
            "message": "Enhanced data uploaded successfully to MongoDB",
            "status_code": response.status_code
        }
        
        try:
            result["mongodb_response"] = response.json()
        except:
            result["mongodb_response"] = {"message": "Upload successful"}
            
        print("MongoDB upload successful with enhanced data")
        return result
        
    except requests.exceptions.RequestException as e:
        error_result = {
            "error": f"MongoDB upload failed: {str(e)}",
            "mongodb_response": None
        }
        print(f"MongoDB upload failed: {e}")
        return error_result

@app.get("/")
def root():
    """Root endpoint - API status"""
    return {
        "message": "LinkedIn Scraper API v2.3 - Enhanced with Link Removal & Improved About Section",
        "status": "active",
        "scraper_available": SCRAPER_AVAILABLE,
        "tokenizer_available": TOKENIZER_AVAILABLE,
        "tokenizer_model": "Llama-3 compatible",
        "enhancements": [
            "Removed reposts from output completely",
            "Added emoji removal from all text content", 
            "Added comprehensive link removal functionality",
            "Enhanced about section extraction with multiple strategies",
            "Improved token counting after text cleaning",
            "Enhanced data quality scoring in Google Sheets",
            "Better filtering to ensure about content is not post content"
        ],
        "features": [
            "LinkedIn company scraping with enhanced cleaning",
            "Likes and comments extraction only (no reposts)",
            "Comprehensive emoji and link removal",
            "Improved about section extraction",
            "Enhanced token counting accuracy",
            "Data quality assessment",
            "MongoDB integration with enhanced data",
            "Google Sheets logging with quality metrics"
        ],
        "cleaning_features": {
            "emoji_removal": "Unicode ranges for all emoji types",
            "link_removal": [
                "HTTP/HTTPS URLs",
                "WWW links", 
                "FTP links",
                "Email addresses",
                "Social media handles (@username)",
                "Hashtags (#hashtag)",
                "Short URLs (bit.ly, t.co, etc.)",
                "Domain patterns (.com, .org, etc.)",
                "Markdown and HTML link formats"
            ],
            "about_section": [
                "Multiple extraction strategies",
                "Content filtering to avoid post data",
                "Meta description fallback",
                "Company-specific keyword validation"
            ]
        }
    }

@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "linkedin-scraper-api-v2.3-enhanced",
        "scraper_module": "loaded" if SCRAPER_AVAILABLE else "not loaded",
        "tokenizer_module": "loaded (Llama-3)" if TOKENIZER_AVAILABLE else "not loaded",
        "features": "Enhanced: No reposts, emoji removal, link removal, improved about extraction",
        "data_quality": "Enhanced cleaning and validation"
    }

@app.post("/test")
def test_mongodb():
    """Test MongoDB connection with enhanced sample data"""
    sample_text_with_emojis_and_links = "This is a test company with emojis and links https://example.com for testing! Visit www.test.com"
    cleaned_sample = remove_emojis(remove_links(sample_text_with_emojis_and_links))
    
    sample_data = {
        "data": {
            "company_info": {
                "name": {
                    "text": "Test Company Enhanced",
                    "tokens": count_tokens("Test Company Enhanced")
                },
                "about": {
                    "text": cleaned_sample,
                    "tokens": count_tokens(cleaned_sample)
                },
                "location": {
                    "text": "Test Location, Country",
                    "tokens": count_tokens("Test Location, Country")
                }
            },
            "posts": [
                {
                    "text": remove_emojis(remove_links("Sample post content for testing https://link.com")),
                    "tokens": count_tokens(remove_emojis(remove_links("Sample post content for testing https://link.com"))),
                    "stats": {
                        "likes": 15,
                        "comments": 3
                    },
                    "date": "1w"
                }
            ],
            "key_contacts": [],
            "metadata": {
                "tokenizer_used": tokenizer_used,
                "scraping_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
        }
    }
    
    upload_result = upload_data_to_mongodb(sample_data)
    
    return {
        "message": "Test endpoint with enhanced cleaning executed",
        "sample_data": sample_data,
        "mongodb_upload": upload_result,
        "test_status": "passed" if "error" not in upload_result else "failed",
        "cleaning_demo": {
            "original": sample_text_with_emojis_and_links,
            "cleaned": cleaned_sample,
            "tokens_after_cleaning": count_tokens(cleaned_sample)
        }
    }

@app.post("/scrape")
def scrape_linkedin_company_endpoint(
    data: LinkedInURL,
    upload_to_db: bool = Query(True, description="Whether to upload scraped data to MongoDB"),
    log_to_sheets: bool = Query(True, description="Whether to log scraping info to Google Sheets")
):
    """Main scraping endpoint with enhanced cleaning and about section extraction"""
    
    if not SCRAPER_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Scraper module not available. Please check scraper.py and dependencies."
        )
    
    if not data.url.startswith("https://www.linkedin.com/company/"):
        raise HTTPException(
            status_code=400,
            detail="Please provide a valid LinkedIn company URL (https://www.linkedin.com/company/...)"
        )
    
    try:
        print(f"Starting enhanced scraping for: {data.url}")
        print(f"MongoDB upload: {'Enabled' if upload_to_db else 'Disabled'}")
        print(f"Google Sheets logging: {'Enabled' if log_to_sheets else 'Disabled'}")
        print("Enhanced features: Emoji removal, link removal, improved about extraction")
        
        # Scrape LinkedIn data with enhanced features
        scraped_data = scrape_linkedin_company(data.url)
        print("Enhanced scraping completed")
        
        # Format data with enhanced cleaning
        formatted_data = format_scraped_data_to_modified_format(scraped_data)
        print("Data formatting completed with enhanced cleaning")
        
        response = {
            "data": formatted_data["data"],
            "url_scraped": data.url,
            "mongodb_upload_requested": upload_to_db,
            "google_sheets_logging_requested": log_to_sheets
        }
        
        # Extract enhanced metadata for logging
        if formatted_data and "data" in formatted_data:
            company_info = formatted_data["data"].get("company_info", {})
            posts_info = formatted_data["data"].get("posts", [])
            
            company_name = company_info.get("name", {}).get("text", "Unknown")
            about_text = company_info.get("about", {}).get("text", "")
            about_length = len(about_text)
            num_posts = len(posts_info)
            
            total_tokens = (company_info.get("name", {}).get("tokens", 0) + 
                          company_info.get("about", {}).get("tokens", 0) + 
                          company_info.get("location", {}).get("tokens", 0))
            
            tokens_per_post = []
            engagement_data = []
            for post in posts_info:
                post_tokens = post.get("tokens", 0)
                total_tokens += post_tokens
                tokens_per_post.append(post_tokens)
                
                stats = post.get("stats", {})
                engagement_data.append({
                    "likes": stats.get("likes", 0),
                    "comments": stats.get("comments", 0)
                })
            
            scrape_date = formatted_data["data"].get("metadata", {}).get("scraping_date", "")
            
            # Enhanced Google Sheets logging
            if log_to_sheets:
                print(f"Logging to Google Sheets with enhanced data - About: {about_length} chars")
                sheets_result = log_to_google_sheets(
                    company_name, num_posts, total_tokens, tokens_per_post, 
                    scrape_date, engagement_data, about_length
                )
                response["google_sheets_logging"] = sheets_result
        
        # Enhanced MongoDB upload
        if upload_to_db:
            print("Uploading enhanced data to MongoDB...")
            upload_result = upload_data_to_mongodb(formatted_data)
            response["mongodb_upload"] = upload_result
        
        return response
        
    except Exception as e:
        print(f"Enhanced scraping error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Enhanced scraping failed: {str(e)}"
        )

@app.get("/text-cleaning-demo")
def text_cleaning_demo():
    """Demo endpoint to show text cleaning capabilities"""
    sample_texts = [
        "Check out our amazing product! Visit https://oursite.com for more info",
        "We're hiring! Apply at jobs.company.com or email us at hr@company.com",
        "Great news everyone! Read more: bit.ly/news123",
        "Follow us on social media! www.company.com/social"
    ]
    
    cleaned_results = []
    for text in sample_texts:
        cleaned = remove_emojis(remove_links(text))
        cleaned_results.append({
            "original": text,
            "after_emoji_removal": remove_emojis(text),
            "after_link_removal": remove_links(text),
            "fully_cleaned": cleaned,
            "tokens": count_tokens(cleaned)
        })
    
    return {
        "message": "Text cleaning demonstration",
        "cleaning_capabilities": {
            "emojis": "All Unicode emoji ranges",
            "links": "URLs, domains, emails, social handles, hashtags",
            "tokenization": "Llama-3 compatible after cleaning"
        },
        "demo_results": cleaned_results
    }

# Startup event
@app.on_event("startup")
async def startup_event():
    print("LinkedIn Scraper API v2.3 Enhanced starting up...")
    print(f"Scraper module: {'Available' if SCRAPER_AVAILABLE else 'Not Available'}")
    print(f"Tokenizer module: {'Available (Llama-3)' if TOKENIZER_AVAILABLE else 'Not Available'}")
    print(f"MongoDB endpoint: {MONGO_API_URL}")
    print("Enhanced features: Emoji removal, Link removal, Improved about section extraction")
    print("Data quality: Enhanced cleaning and validation")
    
    if os.path.exists("google_credentials.json"):
        print("Google Sheets: Credentials file found")
    else:
        print("Google Sheets: Credentials file not found")

# Shutdown event  
@app.on_event("shutdown")
async def shutdown_event():
    print("LinkedIn Scraper API v2.3 Enhanced shutting down...")

if __name__ == "__main__":
    import uvicorn
    print("Starting enhanced development server...")
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)