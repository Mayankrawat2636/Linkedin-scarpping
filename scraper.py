# scraper.py - Updated version with full about section extraction including "See more" expansion
import time
import re
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
import json

# Initialize tokenizer with better error handling
try:
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained("unsloth/llama-3-8b-Instruct")
    TOKENIZER_AVAILABLE = True
    print("Llama-3 compatible tokenizer loaded in scraper")
except Exception as e:
    try:
        from transformers import AutoTokenizer
        tokenizer = AutoTokenizer.from_pretrained("NousResearch/Meta-Llama-3-8B")
        TOKENIZER_AVAILABLE = True
        print("Fallback Llama-3 tokenizer loaded in scraper")
    except Exception as e2:
        print(f"Could not load any Llama-3 tokenizer in scraper: {e}, {e2}")
        tokenizer = None
        TOKENIZER_AVAILABLE = False

def remove_emojis(text):
    """Remove emojis from text"""
    if not text:
        return ""
    
    # Unicode ranges for emojis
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

def count_tokens(text: str) -> int:
    """Count tokens using the loaded Llama-3 tokenizer after removing emojis and links"""
    if not TOKENIZER_AVAILABLE or not tokenizer or not text:
        return 0
    try:
        # Remove emojis and links before counting tokens
        clean_text = remove_emojis(text)
        clean_text = remove_links(clean_text)
        return len(tokenizer.tokenize(clean_text))
    except Exception as e:
        print(f"Error counting tokens: {e}")
        return 0

def setup_driver():
    """Setup Chrome WebDriver with automatic driver management"""
    options = Options()
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-software-rasterizer")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--no-sandbox")
    options.add_argument("--start-maximized")
    options.add_argument("--headless=new")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                         "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
    except Exception as e:
        print(f"WebDriverManager failed, trying default: {e}")
        driver = webdriver.Chrome(options=options)

    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver

def clean_text(text):
    """Clean and format text content"""
    if not text:
        return ""
    return re.sub(r'\s+', ' ', text.strip())

def scroll_and_load_posts(driver, max_scrolls=10):
    """Scroll down to load more posts with intelligent detection"""
    print("Starting comprehensive post loading...")
    
    last_height = driver.execute_script("return document.body.scrollHeight")
    scrolls = 0
    no_new_content_count = 0
    
    while scrolls < max_scrolls and no_new_content_count < 3:
        # Scroll down to bottom
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(3)
        
        # Check for "Show more results" or "See more posts" buttons
        try:
            show_more_selectors = [
                "//button[contains(text(), 'Show more results')]",
                "//button[contains(text(), 'See more posts')]",
                "//button[contains(text(), 'Load more')]",
                "//button[contains(@class, 'scaffold-finite-scroll__load-button')]",
                "//button[contains(@aria-label, 'Show more')]"
            ]
            
            for selector in show_more_selectors:
                try:
                    show_more_button = driver.find_element(By.XPATH, selector)
                    if show_more_button.is_displayed() and show_more_button.is_enabled():
                        driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", show_more_button)
                        time.sleep(1)
                        driver.execute_script("arguments[0].click();", show_more_button)
                        print(f"Clicked 'Show more' button - scroll {scrolls + 1}")
                        time.sleep(4)  # Wait for content to load
                        break
                except:
                    continue
        except:
            pass
        
        # Check if new content loaded
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            no_new_content_count += 1
            print(f"No new content detected, attempt {no_new_content_count}/3")
        else:
            no_new_content_count = 0
            print(f"New content loaded - height: {last_height} -> {new_height}")
        
        last_height = new_height
        scrolls += 1
        
        # Additional wait to ensure all content is loaded
        time.sleep(2)
    
    print(f"Completed scrolling: {scrolls} scrolls, final height: {last_height}")
    return scrolls

def extract_numbers_from_post_end(post_text):
    """Extract standalone numbers that appear at the end of posts (likely engagement metrics)"""
    try:
        if not post_text:
            return []
        
        # Split into lines and work from the end
        lines = [line.strip() for line in post_text.split('\n') if line.strip()]
        found_numbers = []
        
        # Check the last few lines for standalone numbers
        for line in lines[-5:]:  # Check last 5 lines
            # Look for standalone numbers (likely engagement counts)
            if re.match(r'^\d+$', line) and len(line) <= 6:  # Reasonable engagement count
                number = int(line)
                if 1 <= number <= 999999:  # Reasonable range
                    found_numbers.append(number)
                    print(f"Found end-of-post number: {number}")
            
            # Also look for numbers with minimal text context
            number_matches = re.findall(r'\b(\d+)\b', line)
            if number_matches and len(line.split()) <= 3:  # Short line with numbers
                for num_str in number_matches:
                    number = int(num_str)
                    if 1 <= number <= 999999:
                        found_numbers.append(number)
                        print(f"Found contextual end number: {number}")
        
        # Return unique numbers, sorted descending (largest first, likely likes)
        return sorted(list(set(found_numbers)), reverse=True)
    
    except Exception as e:
        print(f"Error extracting end numbers: {e}")
        return []

def extract_engagement_metrics_comprehensive(post_element):
    """
    Extract only likes and comments (NO REPOSTS as per requirements)
    """
    engagement = {
        "likes": 0,
        "comments": 0
    }
    
    try:
        post_text = post_element.text
        post_html = post_element.get_attribute('outerHTML')
        
        print(f"Extracting engagement metrics from post (likes and comments only)...")
        
        # Strategy 1: Direct LinkedIn social counts structure
        try:
            # Find social counts containers
            social_containers = post_element.find_elements(
                By.CSS_SELECTOR,
                ".social-details-social-counts, .social-counts-reactions-comments, .feed-shared-social-activity-counts"
            )
            time.sleep(5)  
            for container in social_containers:
                print("Found social container, extracting metrics...")
                
                # Extract reactions/likes
                reaction_buttons = container.find_elements(
                    By.CSS_SELECTOR,
                    "button[aria-label*='reaction'], button[data-reaction-details], .social-details-social-counts__reactions button"
                )
                
                for button in reaction_buttons:
                    aria_label = button.get_attribute("aria-label") or ""
                    button_text = button.text or ""
                    
                    # Try to find reaction count span
                    try:
                        count_span = button.find_element(By.CSS_SELECTOR, ".social-details-social-counts__reactions-count")
                        count_text = count_span.text.strip()
                        if count_text.isdigit():
                            likes_count = int(count_text)
                            engagement["likes"] = max(engagement["likes"], likes_count)
                            print(f"Found likes from span: {likes_count}")
                    except:
                        pass
                    
                    # Parse aria-label for reactions
                    reaction_match = re.search(r'(\d{1,7})\s+reaction', aria_label, re.IGNORECASE)
                    if reaction_match:
                        likes_count = int(reaction_match.group(1).replace(",", ""))
                        engagement["likes"] = max(engagement["likes"], likes_count)
                        print(f"Found likes from aria-label: {likes_count}")

                # Extract comments
                comment_buttons = container.find_elements(
                    By.XPATH,
                    "//button[contains(@id,'ember')]/span[@aria-hidden='true']"
                )
                
                for button in comment_buttons:
                    aria_label = button.get_attribute("aria-label") or ""
                    button_text = button.text or ""
                    
                    comment_match = re.search(r'(\d{1,7})\s+comment', aria_label, re.IGNORECASE)
                    if comment_match:
                        comments_count = int(comment_match.group(1).replace(",", ""))
                        engagement["comments"] = max(engagement["comments"], comments_count)
                        print(f"Found comments: {comments_count}")
                                    
        except Exception as e:
            print(f"Strategy 1 failed: {e}")
        
        # Strategy 2: Find ALL buttons and parse for engagement data (likes and comments only)
        try:
            all_buttons = post_element.find_elements(By.TAG_NAME, "button")
            
            for button in all_buttons:
                aria_label = (button.get_attribute('aria-label') or '').lower()
                button_text = (button.text or '').lower().strip()
                
                # Enhanced pattern matching for each metric
                patterns = {
                    'likes': [
                        r'(\d{1,7})\s+reaction',
                        r'(\d{1,7})\s+like',
                        r'reaction.*?(\d{1,7})',
                        r'like.*?(\d{1,7})'
                    ],
                    'comments': [
                        r'(\d{1,7})\s+comment',
                        r'comment.*?(\d{1,7})'
                    ]
                }
                
                for metric, pattern_list in patterns.items():
                    for text_source in [aria_label, button_text]:
                        if not text_source:
                            continue
                        for pattern in pattern_list:
                            match = re.search(pattern, text_source)
                            if match:
                                count = int(match.group(1).replace(',', ''))
                                if 1 <= count <= 999999:  # Reasonable range
                                    if count > engagement[metric]:
                                        engagement[metric] = count
                                        print(f"Found {metric} from button: {count}")
                                        
        except Exception as e:
            print(f"Strategy 2 failed: {e}")
            
        # Strategy 3: Extract from post text patterns BEFORE cleaning
        try:
            # Look for engagement patterns in the raw post text
            text_patterns = {
                'likes': [
                    r'(\d{1,7}(?:,\d{3})*)\s+reaction',
                    r'(\d{1,7}(?:,\d{3})*)\s+like',
                    r'reaction\s*(\d{1,7}(?:,\d{3})*)',
                    r'like\s*(\d{1,7}(?:,\d{3})*)'
                ],
                'comments': [
                    r'(\d{1,7}(?:,\d{3})*)\s+comment',
                    r'comment\s*(\d{1,7}(?:,\d{3})*)'
                ]
            }
            
            post_text_lower = post_text.lower()
            
            for metric, pattern_list in text_patterns.items():
                for pattern in pattern_list:
                    matches = re.findall(pattern, post_text_lower)
                    for match in matches:
                        try:
                            count = int(match.replace(',', ''))
                            if 1 <= count <= 999999 and count > engagement[metric]:
                                engagement[metric] = count
                                print(f"Found {metric} from post text: {count}")
                        except:
                            continue
                            
        except Exception as e:
            print(f"Strategy 3 failed: {e}")
        
        # Strategy 4: Extract standalone numbers from end of post (likely likes)
        try:
            if engagement["likes"] == 0:  # Only if we haven't found likes yet
                end_numbers = extract_numbers_from_post_end(post_text)
                if end_numbers:
                    # The largest number is most likely likes
                    engagement["likes"] = end_numbers[0]
                    print(f"Using end number as likes: {end_numbers[0]}")
                    
                    # If there are multiple numbers, try to assign them intelligently
                    if len(end_numbers) > 1:
                        # Second largest might be comments
                        if engagement["comments"] == 0 and len(end_numbers) > 1:
                            potential_comments = end_numbers[1]
                            if potential_comments < engagement["likes"]:  # Comments usually < likes
                                engagement["comments"] = potential_comments
                                print(f"Using second end number as comments: {potential_comments}")
                                
        except Exception as e:
            print(f"Strategy 4 failed: {e}")
        
        # Final validation
        for metric in engagement:
            if engagement[metric] > 999999:  # Cap at reasonable maximum
                engagement[metric] = 999999
            elif engagement[metric] < 0:
                engagement[metric] = 0
        
        print(f"Final engagement - Likes: {engagement['likes']}, Comments: {engagement['comments']}")
        
    except Exception as e:
        print(f"Critical error in engagement extraction: {e}")
        engagement = {"likes": 0, "comments": 0}
    
    return engagement

def extract_post_date_advanced(post_element):
    """Enhanced date extraction with multiple methods"""
    try:
        post_text = post_element.text
        
        # Method 1: Look for time indicators in post text
        time_patterns = [
            r'(\d+w)',  # weeks
            r'(\d+d)',  # days  
            r'(\d+h)',  # hours
            r'(\d+m)',  # minutes
            r'(\d+\s*mo)',  # months
            r'(\d+\s*months?)',
            r'(\d+\s*weeks?)',
            r'(\d+\s*days?)',
            r'(\d+\s*hours?)',
            r'(\d+\s*mins?)',
        ]
        
        # Check post text for time patterns
        for pattern in time_patterns:
            match = re.search(pattern, post_text)
            if match:
                return match.group(1)
        
        # Method 2: Check for time elements in sub-description
        try:
            time_elements = post_element.find_elements(By.CSS_SELECTOR, 
                ".update-components-actor__sub-description, " +
                "[class*='time'], " +
                "[class*='date']")
            
            for elem in time_elements:
                elem_text = elem.text.strip()
                for pattern in time_patterns:
                    if re.search(pattern, elem_text):
                        match = re.search(pattern, elem_text)
                        if match:
                            return match.group(1)
        except:
            pass
        
        return "unknown"
        
    except Exception as e:
        print(f"Error extracting date: {e}")
        return "unknown"

def clean_post_text_advanced(post_text, company_name="", engagement_metrics=None):
    """
    Advanced post text cleaning that preserves engagement data extraction
    Now extracts engagement BEFORE cleaning to avoid losing the data
    """
    if not post_text:
        return ""
    
    original_length = len(post_text)
    print(f"Starting text cleaning: {original_length} chars")
    
    # Remove company name and follower count patterns
    if company_name:
        post_text = re.sub(rf'^{re.escape(company_name)}\s*\d{{1,3}}(?:,\d{{3}})*\s+followers?\s*', '', post_text, flags=re.IGNORECASE)
    
    # Generic company + followers pattern
    post_text = re.sub(r'^[A-Za-z\s&.-]+\s*\d{1,3}(?:,\d{3})*\s+followers?\s*', '', post_text)
    
    # Remove repost indicators
    post_text = re.sub(r'^.*?\s+reposted this\s*', '', post_text)
    post_text = re.sub(r'^.*?\s+shared this\s*', '', post_text)
    
    # Remove time indicators from beginning
    post_text = re.sub(r'^\s*\d+[wdhm](?:o)?\s*', '', post_text)
    post_text = re.sub(r'^\s*\d+\s*(?:week|day|hour|month|min)s?\s*(?:ago)?\s*', '', post_text)
    
    # Remove "Edited" and visibility indicators
    post_text = re.sub(r'\s*•\s*Edited\s*•?\s*', '', post_text)
    post_text = re.sub(r'\s*Edited\s*', '', post_text)
    
    # Remove engagement actions at the end (including repost actions)
    post_text = re.sub(r'\s*(?:Like|Comment|Repost|Share|Send)(?:\s+(?:Comment|Repost|Share|Send))*\s*$', '', post_text)
    
    # Remove social counts from end - BUT be more careful about this
    # Only remove if we have successfully extracted engagement metrics
    if engagement_metrics and any(engagement_metrics.values()):
        post_text = re.sub(r'\s*\d+\s*(?:reaction|like|comment|repost|share)s?\s*$', '', post_text, flags=re.IGNORECASE)
        post_text = re.sub(r'\s*\d+\s*(?:reaction|like|comment|repost|share)s?(?:\s*\d+\s*(?:comment|repost|share)s?)*\s*$', '', post_text, flags=re.IGNORECASE)
        
        # Remove standalone numbers at the end ONLY if we have engagement data
        lines = post_text.split('\n')
        cleaned_lines = []
        for line in lines:
            line = line.strip()
            # If line is just a number and we have engagement data, likely safe to remove
            if re.match(r'^\d+$', line) and len(line) <= 6:
                if any(engagement_metrics.values()):  # Only remove if we extracted engagement
                    print(f"Removing standalone number: {line} (engagement already extracted)")
                    continue
            cleaned_lines.append(line)
        post_text = '\n'.join(cleaned_lines)
    
    # Remove follow button text
    post_text = re.sub(r'\s*Follow\s*$', '', post_text)
    
    # Remove "see more" / "see less" buttons
    post_text = re.sub(r'\s*…\s*(?:more|less)\s*$', '', post_text)
    
    # Clean up multiple spaces and newlines
    post_text = re.sub(r'\n+', '\n', post_text)
    post_text = re.sub(r'\s+', ' ', post_text).strip()
    
    # REMOVE EMOJIS and LINKS before final return
    post_text = remove_emojis(post_text)
    post_text = remove_links(post_text)
    
    print(f"Text cleaned: {original_length} -> {len(post_text)} chars")
    return post_text

def expand_post_content(driver, post_element):
    """Expand 'see more' content in posts"""
    try:
        see_more_selectors = [
            ".//button[contains(text(),'see more')]",
            ".//button[contains(text(),'…more')]",
            ".//button[contains(@class,'see-more')]",
            ".//span[contains(text(),'see more')]//parent::button"
        ]
        
        for selector in see_more_selectors:
            try:
                see_more_button = post_element.find_element(By.XPATH, selector)
                if see_more_button.is_displayed() and see_more_button.is_enabled():
                    driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", see_more_button)
                    time.sleep(0.5)
                    driver.execute_script("arguments[0].click();", see_more_button)
                    time.sleep(1.5)
                    print("Expanded 'see more' content")
                    return True
            except:
                continue
        return False
    except:
        return False

def extract_company_location(driver):
    """Extract company location with enhanced selectors"""
    try:
        location_selectors = [
            "//div[contains(@class, 'org-top-card-summary-info-list')]//div[contains(text(), ',')]",
            "//div[contains(@class, 'org-location')]",
            "//span[contains(@class, 'org-top-card-summary-info-list__info-item')]",
            "//div[contains(@class, 'org-top-card-summary')]//span[contains(text(), ',')]"
        ]
        
        for selector in location_selectors:
            try:
                location_elements = driver.find_elements(By.XPATH, selector)
                for elem in location_elements:
                    location_text = elem.text.strip()
                    if location_text and (',' in location_text or any(country in location_text.lower() 
                                                                    for country in ['usa', 'uk', 'canada', 'india', 'australia'])):
                        return location_text
            except:
                continue
        return ""
    except:
        return ""

def extract_company_about_comprehensive(driver):
    """Extract company about section with multiple strategies, better filtering, and See more expansion"""
    try:
        print("Extracting company about section...")
        
        # First, scroll to the about section to ensure it's visible
        try:
            about_section = driver.find_element(By.XPATH, "//section[contains(@class,'org-about-module')]")
            driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", about_section)
            time.sleep(2)
            print("Scrolled to About section")
        except:
            print("Could not find or scroll to About section")
        
        # Try to click "See more" button in the about section to expand full content
        try:
            see_more_selectors = [
                "//section[contains(@class,'org-about-module')]//button[contains(text(),'See more')]",
                "//section[contains(@class,'org-about-module')]//button[contains(text(),'see more')]",
                "//section[contains(@class,'org-about-module')]//button[contains(@class,'see-more')]",
                "//div[contains(@class,'org-about-company-module')]//button[contains(text(),'See more')]",
                "//div[contains(@class,'org-about-us')]//button[contains(text(),'See more')]",
                "//button[contains(@class,'inline-show-more-text__button') and contains(text(),'more')]",
                "//section[contains(@class,'org-about-module')]//button[contains(@aria-label,'more')]",
                "//div[contains(@class,'org-about-module__description')]//button"
            ]
            
            for selector in see_more_selectors:
                try:
                    see_more_button = driver.find_element(By.XPATH, selector)
                    if see_more_button.is_displayed() and see_more_button.is_enabled():
                        # Scroll button into view
                        driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", see_more_button)
                        time.sleep(1)
                        
                        # Click the button
                        driver.execute_script("arguments[0].click();", see_more_button)
                        print("Clicked 'See more' button in About section")
                        time.sleep(3)  # Wait for content to expand
                        break
                except Exception as e:
                    continue
        except Exception as e:
            print(f"No 'See more' button found or error clicking it: {e}")
        
        # Strategy 1: Look for dedicated about sections (now with expanded content)
        about_selectors = [
            # Most specific about section selectors - prioritize expanded content
            "//section[contains(@class,'org-about-module')]//div[contains(@class,'inline-show-more-text--expanded')]",
            "//section[contains(@class,'org-about-module')]//div[contains(@class,'org-about-module__description')]",
            "//section[contains(@class,'org-about-module')]//p",
            "//div[contains(@class,'org-about-company-module__company-description')]//p",
            "//div[contains(@class,'org-about-company-module__company-description')]",
            "//div[contains(@class,'org-about-us')]//p",
            "//section[contains(@class,'org-about')]//p",
            
            # More general selectors
            "//div[contains(@class,'break-words') and contains(@class,'text-body-medium')]//p",
            "//div[contains(@class,'org-top-card-summary__description')]",
            "//div[contains(@class,'org-about-company-module')]//div[contains(@class,'inline-show-more-text')]",
            
            # Additional selectors for expanded content
            "//section[contains(@class,'org-about-module')]//span[contains(@class,'break-words')]",
            "//section[contains(@class,'org-about-module')]//div[contains(@class,'t-14')]"
        ]
        
        about_text = ""
        
        for selector in about_selectors:
            try:
                about_elements = driver.find_elements(By.XPATH, selector)
                print(f"Found {len(about_elements)} elements with selector: {selector}")
                
                for element in about_elements:
                    element_text = clean_text(element.text)
                    print(f"About candidate text: '{element_text[:100]}...' (length: {len(element_text)})")
                    
                    # Enhanced filtering to ensure we get actual about content
                    if (element_text and 
                        len(element_text) > 30 and  # Minimum length
                        not any(exclude_word in element_text.lower() for exclude_word in [
                            'posted', 'shared', 'reposted', 'liked', 'commented',
                            'followers', 'following', 'connections', 'views',
                            'ago', 'hours', 'days', 'weeks', 'months',
                            'like comment', 'share this', 'see all employees',
                            'view profile', 'connect', 'message'
                        ]) and
                        # Should contain company-like description words
                        any(company_word in element_text.lower() for company_word in [
                            'company', 'business', 'organization', 'we are', 'we provide',
                            'our mission', 'founded', 'headquartered', 'specializes', 
                            'offers', 'services', 'products', 'industry', 'leading',
                            'technology', 'solutions', 'platform', 'software', 'team'
                        ])):
                        
                        if not about_text or len(element_text) > len(about_text):
                            # Take the longest valid about text (likely the expanded version)
                            about_text = element_text
                            print(f"Selected about text: '{element_text[:200]}...'")
                        
                if about_text and len(about_text) > 100:
                    # If we found substantial about text, stop searching
                    break
                    
            except Exception as e:
                print(f"Error with about selector {selector}: {e}")
                continue
        
        # Strategy 2: If no about found, try to extract from page description
        if not about_text:
            try:
                description = driver.execute_script(
                    "return document.querySelector('meta[name=\"description\"]')?.content || document.querySelector('meta[property=\"og:description\"]')?.content"
                )
                if description and len(description) > 30:
                    about_text = description
                    print(f"Using meta description as about: '{description[:100]}...'")
                        
            except Exception as e:
                print(f"Error extracting meta description: {e}")
        
        # Clean and format the about text
        if about_text:
            about_text = remove_emojis(about_text)
            about_text = remove_links(about_text)
            about_text = clean_text(about_text)
            print(f"Final about text extracted: {len(about_text)} chars")
        else:
            print("No about text found")
            
        return about_text
        
    except Exception as e:
        print(f"Error extracting company about: {e}")
        return ""

def scrape_linkedin_company(url: str):
    """Enhanced main scraping function with full about section extraction (including See more expansion)"""
    driver = None
    result = {
        "company_name": "",
        "about": "",
        "location": "",
        "posts": [],
        "error": None
    }

    try:
        print(f"Setting up WebDriver...")
        driver = setup_driver()
        print(f"Navigating to: {url}")
        driver.get(url)
        time.sleep(5)

        # Close modals/popups
        modal_selectors = [
            "//button[@data-tracking-control-name='organization_guest_contextual-sign-in-modal_modal_dismiss']",
            "//button[contains(@class, 'modal__dismiss')]",
            "//button[@aria-label='Dismiss']",
            "//button[contains(@class, 'artdeco-modal__dismiss')]",
            "//div[contains(@class, 'authentication-outlet')]//button"
        ]
        
        for selector in modal_selectors:
            try:
                close_button = WebDriverWait(driver, 3).until(
                    EC.element_to_be_clickable((By.XPATH, selector))
                )
                close_button.click()
                time.sleep(1)
                print("Closed modal/popup")
                break
            except:
                continue

        # Extract company name
        name_selectors = [
            "//h1[contains(@class,'top-card-layout__title')]",
            "//h1[contains(@class,'org-top-card-summary__title')]",
            "//h1[@data-anonymize='company-name']",
            "//h1[contains(@class,'org-top-card')]",
        ]
        
        for selector in name_selectors:
            try:
                name_element = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, selector))
                )
                result["company_name"] = clean_text(name_element.text)
                if result["company_name"]:
                    print(f"Company: {result['company_name']}")
                    break
            except:
                continue

        # Extract location
        result["location"] = extract_company_location(driver)
        if result["location"]:
            print(f"Location: {result['location']}")

        # Extract about section using comprehensive method with See more expansion
        result["about"] = extract_company_about_comprehensive(driver)
        if result["about"]:
            print(f"About extracted: {len(result['about'])} chars")
        else:
            print("Warning: No about section found")

        # Scroll to load all posts
        scrolls_performed = scroll_and_load_posts(driver, max_scrolls=15)

        # Enhanced post extraction
        post_selectors = [
            "//div[contains(@class,'feed-shared-update-v2')]",
            "//article[@data-id]",
            "//div[contains(@class,'update-v2-social-activity')]//ancestor::div[contains(@class,'feed-shared-update-v2')]",
            "//div[@role='article']",
            "//div[contains(@class,'occludable-update')]"
        ]
        
        all_posts_found = []
        
        for selector in post_selectors:
            try:
                post_elements = driver.find_elements(By.XPATH, selector)
                print(f"Found {len(post_elements)} posts with selector: {selector}")
                
                for i, post in enumerate(post_elements):
                    try:
                        # Scroll post into view
                        driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", post)
                        time.sleep(1)
                        
                        # Expand post content if needed
                        expand_post_content(driver, post)
                        
                        # Get raw post text BEFORE cleaning
                        post_raw_text = post.text
                        if not post_raw_text or len(post_raw_text) < 20:
                            continue
                        
                        # CRITICAL: Extract engagement metrics FIRST, before cleaning text
                        engagement = extract_engagement_metrics_comprehensive(post)
                        print(f"Extracted engagement - Likes: {engagement['likes']}, Comments: {engagement['comments']}")
                        
                        # Extract date
                        post_date = extract_post_date_advanced(post)
                        
                        # Clean the post text AFTER extracting engagement (pass engagement to cleaning function)
                        cleaned_text = clean_post_text_advanced(post_raw_text, result.get("company_name", ""), engagement)
                        
                        if cleaned_text and len(cleaned_text) > 10:
                            post_data = {
                                "text": cleaned_text,
                                "date": post_date,
                                "engagement": engagement,
                                "raw_length": len(post_raw_text),
                                "cleaned_length": len(cleaned_text)
                            }
                            
                            # Avoid duplicates
                            is_duplicate = False
                            for existing_post in all_posts_found:
                                if (abs(len(existing_post["text"]) - len(cleaned_text)) < 50 and 
                                    cleaned_text[:100] == existing_post["text"][:100]):
                                    is_duplicate = True
                                    break
                            
                            if not is_duplicate:
                                all_posts_found.append(post_data)
                                print(f"Post {len(all_posts_found)}: {len(cleaned_text)} chars, "
                                      f"L:{engagement['likes']} C:{engagement['comments']}")
                                
                    except Exception as e:
                        print(f"Error processing post {i}: {e}")
                        continue
                
                if all_posts_found:
                    break  # Use the first selector that finds posts
                    
            except Exception as e:
                print(f"Error with post selector {selector}: {e}")
                continue

        result["posts"] = all_posts_found
        print(f"Total posts extracted: {len(all_posts_found)}")

    except Exception as e:
        result["error"] = f"General scraping error: {str(e)}"
        print(f"Scraping error: {e}")
    finally:
        if driver:
            driver.quit()

    # Format result to match your requirements
    formatted_result = format_to_modified_json(result)
    
    print(f"Final result: Company='{result.get('company_name', 'Unknown')}', "
          f"About='{result.get('about', 'No about')[:50]}...', "
          f"Posts={len(result.get('posts', []))}")
    return formatted_result

def format_to_modified_json(scraped_result):
    """Format scraped data according to the new requirements with improved about section"""
    try:
        company_name = scraped_result.get("company_name", "")
        about = scraped_result.get("about", "")
        location = scraped_result.get("location", "")
        posts = scraped_result.get("posts", [])
        
        # Remove emojis and links from all text content
        company_name = remove_emojis(remove_links(company_name))
        about = remove_emojis(remove_links(about))
        location = remove_emojis(remove_links(location))
        
        # Create the format with ONLY likes and comments (NO reposts)
        formatted_posts = []
        total_tokens = 0
        
        for post in posts:
            # Remove emojis and links from post text
            cleaned_post_text = remove_emojis(remove_links(post["text"]))
            post_tokens = count_tokens(cleaned_post_text)
            
            # ENSURE engagement data is properly transferred to stats (NO reposts)
            engagement_data = post.get("engagement", {})
            formatted_post = {
                "text": cleaned_post_text,
                "date": post["date"],
                "stats": {
                    "likes": engagement_data.get("likes", 0),
                    "comments": engagement_data.get("comments", 0)
                    # NO reposts field as per requirements
                }
            }
            formatted_posts.append(formatted_post)
            total_tokens += post_tokens
            print(f"Formatted post stats: L:{formatted_post['stats']['likes']} C:{formatted_post['stats']['comments']}")
        
        # Add tokens for company details
        total_tokens += count_tokens(company_name)
        total_tokens += count_tokens(about)
        total_tokens += count_tokens(location)
        
        # Modified format according to your requirements
        modified_format = {
            "data": [  # Changed from "scraped_data" to "data"
                {
                    "companyDetails": {
                        "name": company_name,
                        "about": about,  # This will now be the full expanded about section
                        "location": location
                    },
                    "Posts": formatted_posts,
                    "metadata": {  # Only metadata remains, other keys removed
                        "numberOfPosts": len(posts),
                        "scrapingDate": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "totalTokens": total_tokens,  # Added total tokens as requested
                        "tokenizerUsed": "meta/llama3.1",
                        "tokenizerAvailable": TOKENIZER_AVAILABLE
                    }
                    # Removed: success, engagement_summary, engagement_verification, engagementMetrics
                }
            ]
            # Removed: success key completely
        }
        
        if scraped_result.get("error"):
            modified_format["error"] = scraped_result["error"]
        
        # Add debug info about the about section
        print(f"About section in output: '{about[:100]}...' ({len(about)} chars)")
            
        return modified_format
        
    except Exception as e:
        print(f"Error formatting to modified JSON: {e}")
        # Return minimal structure on error
        return {
            "data": [
                {
                    "companyDetails": {
                        "name": "Error",
                        "about": "Error occurred during formatting",
                        "location": ""
                    },
                    "Posts": [],
                    "metadata": {
                        "numberOfPosts": 0,
                        "scrapingDate": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "totalTokens": 0,
                        "tokenizerUsed": "meta/llama3.1",
                        "tokenizerAvailable": TOKENIZER_AVAILABLE
                    }
                }
            ],
            "error": str(e)
        }

# Test run
if __name__ == "__main__":
    test_url = "https://www.linkedin.com/company/odditytech/"
    print("Testing updated scraper with full about extraction (including See more)...")
    res = scrape_linkedin_company(test_url)
    print("Result:", res)





