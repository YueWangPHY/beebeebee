import requests
from bs4 import BeautifulSoup
import time
import json
from typing import List
from random_constant import cookies, headers


class ProductData:
    def __init__(self, asin, title, url):
        self.asin = asin
        self.title = title
        self.url = url
        self.rating = None
        self.review_count = None
        self.reviews = []

class Review:
    def __init__(self, reviewer_name, rating, review_title, review_text, review_date, verified_purchase=False):
        self.reviewer_name = reviewer_name
        self.rating = rating
        self.review_title = review_title
        self.review_text = review_text
        self.review_date = review_date
        self.verified_purchase = verified_purchase
    
    def is_valid(self):
        """Check if the review has valid data"""
        # Check for invalid reviewer names
        invalid_names = ['unknown', 'amazon customer', 'customer', 'anonymous', 'n/a', '', 'user', 'reviewer']
        if not self.reviewer_name or self.reviewer_name.lower().strip() in invalid_names:
            return False
        
        # Check for invalid dates
        invalid_dates = ['unknown date', 'unknown', 'n/a', '', 'date', 'invalid', 'not available']
        if not self.review_date or self.review_date.lower().strip() in invalid_dates:
            return False
        
        # Check for invalid review text (too short or generic)
        if not self.review_text or len(self.review_text.strip()) < 10:
            return False
        
        # Check for generic/invalid review text
        generic_texts = ['no review text found', 'no review content found', 'review text', 'text', 'content']
        if self.review_text.lower().strip() in generic_texts:
            return False
        
        # Check for invalid titles
        invalid_titles = ['no title', 'unknown', 'n/a', '', 'title', 'review title', 'no review title']
        if not self.review_title or self.review_title.lower().strip() in invalid_titles:
            return False
        
        # Check if reviewer name is too long (likely not a real name)
        if len(self.reviewer_name) > 50:
            return False
        
        # Check if review text is too long (likely corrupted data)
        if len(self.review_text) > 5000:
            return False
        
        return True
    
    def get_unique_key(self):
        """Get a unique key for deduplication based on content"""
        # Create a key based on reviewer name, title, and first 100 chars of text
        key_text = f"{self.reviewer_name}_{self.review_title}_{self.review_text[:100]}"
        return key_text.lower().strip()

def clean_and_deduplicate_reviews(reviews):
    """Clean invalid reviews and remove duplicates"""
    print(f"🧹 Cleaning and deduplicating {len(reviews)} reviews...")
    
    # Filter out invalid reviews
    valid_reviews = []
    invalid_count = 0
    
    for review in reviews:
        if review.is_valid():
            valid_reviews.append(review)
        else:
            invalid_count += 1
            print(f"  ❌ Removed invalid review: {review.reviewer_name} - {review.review_title[:30]}...")
    
    print(f"  ✅ Removed {invalid_count} invalid reviews")
    print(f"  ✅ Kept {len(valid_reviews)} valid reviews")
    
    # Remove duplicates
    seen_keys = set()
    unique_reviews = []
    duplicate_count = 0
    
    for review in valid_reviews:
        unique_key = review.get_unique_key()
        if unique_key not in seen_keys:
            seen_keys.add(unique_key)
            unique_reviews.append(review)
        else:
            duplicate_count += 1
            print(f"  🔄 Removed duplicate review: {review.reviewer_name} - {review.review_title[:30]}...")
    
    print(f"  ✅ Removed {duplicate_count} duplicate reviews")
    print(f"  ✅ Final count: {len(unique_reviews)} unique valid reviews")
    
    return unique_reviews

def extract_rating_and_reviews(product_soup, product_data):
    """Extract rating and review information from product page"""
    print("\n=== EXTRACTING RATING AND REVIEWS ===")
    
    # Debug: Let's see what rating elements are available
    print("=== DEBUGGING RATING ELEMENTS ===")
    rating_elements = product_soup.find_all('span', {'data-hook': 'rating-out-of-text'})
    print(f"Found {len(rating_elements)} rating-out-of-text elements")
    
    # Try alternative rating selectors
    alt_rating_elements = product_soup.find_all('span', class_='a-icon-alt')
    print(f"Found {len(alt_rating_elements)} a-icon-alt elements")
    for i, elem in enumerate(alt_rating_elements[:3]):
        print(f"  {i+1}: {elem.get_text().strip()}")
    
    # Extract overall rating
    rating_element = product_soup.find('span', {'data-hook': 'rating-out-of-text'})
    if rating_element:
        rating_text = rating_element.get_text().strip()
        print(f"Rating text found: {rating_text}")
        # Extract rating from text like "4.5 out of 5 stars"
        import re
        rating_match = re.search(r'(\d+\.?\d*)\s+out of 5', rating_text)
        if rating_match:
            product_data.rating = float(rating_match.group(1))
            print(f"Overall Rating: {product_data.rating} stars")
    else:
        # Try alternative rating extraction
        for elem in alt_rating_elements:
            text = elem.get_text().strip()
            if 'out of 5' in text:
                import re
                rating_match = re.search(r'(\d+\.?\d*)\s+out of 5', text)
                if rating_match:
                    product_data.rating = float(rating_match.group(1))
                    print(f"Overall Rating (alt): {product_data.rating} stars")
                    break
    
    # Debug: Let's see what review count elements are available
    print("\n=== DEBUGGING REVIEW COUNT ELEMENTS ===")
    review_count_elements = product_soup.find_all('span', {'data-hook': 'total-review-count'})
    print(f"Found {len(review_count_elements)} total-review-count elements")
    
    # Try alternative review count selectors
    alt_review_elements = product_soup.find_all('span', class_='a-size-base')
    print(f"Found {len(alt_review_elements)} a-size-base elements")
    for i, elem in enumerate(alt_review_elements[:5]):
        text = elem.get_text().strip()
        if 'rating' in text.lower() or 'review' in text.lower():
            print(f"  {i+1}: {text}")
    
    # Extract review count
    review_count_element = product_soup.find('span', {'data-hook': 'total-review-count'})
    if review_count_element:
        review_count_text = review_count_element.get_text().strip()
        print(f"Review count text found: {review_count_text}")
        # Extract number from text like "1,234 ratings"
        import re
        count_match = re.search(r'([\d,]+)', review_count_text)
        if count_match:
            product_data.review_count = int(count_match.group(1).replace(',', ''))
            print(f"Total Reviews: {product_data.review_count}")
    else:
        # Try alternative review count extraction
        for elem in alt_review_elements:
            text = elem.get_text().strip()
            if 'rating' in text.lower() and any(char.isdigit() for char in text):
                import re
                count_match = re.search(r'([\d,]+)', text)
                if count_match:
                    product_data.review_count = int(count_match.group(1).replace(',', ''))
                    print(f"Total Reviews (alt): {product_data.review_count}")
                    break
    
    # Debug: Let's see what review containers are available
    print("\n=== DEBUGGING REVIEW CONTAINERS ===")
    review_containers = product_soup.find_all('div', {'data-hook': 'review'})
    print(f"Found {len(review_containers)} individual reviews with data-hook='review'")
    
    # Try alternative review selectors
    alt_review_containers = product_soup.find_all('div', class_='a-section review')
    print(f"Found {len(alt_review_containers)} reviews with class='a-section review'")
    
    # Try finding any div that might contain reviews
    all_divs = product_soup.find_all('div')
    review_like_divs = [div for div in all_divs if 'review' in div.get('class', []) or 'review' in str(div.get('id', ''))]
    print(f"Found {len(review_like_divs)} divs that might contain reviews")
    
    # Check if there are no reviews
    no_reviews_element = product_soup.find('span', {'data-hook': 'top-customer-reviews-title'})
    if no_reviews_element and 'no customer reviews' in no_reviews_element.get_text().lower():
        print("⚠️  This product has no customer reviews")
        return product_data
    
    # Use the most promising review containers
    if review_containers:
        review_containers_to_use = review_containers
    elif alt_review_containers:
        review_containers_to_use = alt_review_containers
    else:
        review_containers_to_use = review_like_divs[:10]  # Limit to first 10
    
    print(f"Using {len(review_containers_to_use)} review containers for extraction")
    
    for i, review_container in enumerate(review_containers_to_use[:5]):  # Get first 5 reviews
        try:
            print(f"\n--- Processing Review Container {i+1} ---")
            print(f"Container classes: {review_container.get('class', [])}")
            print(f"Container data-hook: {review_container.get('data-hook', 'None')}")
            print(f"Container HTML preview: {str(review_container)[:200]}...")
            
            # Extract reviewer name
            reviewer_name = "Unknown"
            name_element = review_container.find('span', class_='a-profile-name')
            if name_element:
                reviewer_name = name_element.get_text().strip()
                print(f"Found reviewer name: {reviewer_name}")
            else:
                # Try alternative selectors for reviewer name
                alt_name_elements = review_container.find_all('span')
                for elem in alt_name_elements:
                    if 'profile' in elem.get('class', []) or 'name' in elem.get('class', []):
                        reviewer_name = elem.get_text().strip()
                        print(f"Found reviewer name (alt): {reviewer_name}")
                        break
            
            # Extract rating
            rating = None
            rating_element = review_container.find('i', {'data-hook': 'review-star-rating'})
            if rating_element:
                rating_text = rating_element.get_text().strip()
                # Extract rating from text like "5.0 out of 5 stars"
                import re
                rating_match = re.search(r'(\d+\.?\d*)\s+out of 5', rating_text)
                if rating_match:
                    rating = float(rating_match.group(1))
            
            # Extract review title
            review_title = "No title"
            title_element = review_container.find('a', {'data-hook': 'review-title'})
            if title_element:
                review_title = title_element.get_text().strip()
            
            # Extract review text
            review_text = "No review text"
            text_element = review_container.find('span', {'data-hook': 'review-body'})
            if text_element:
                # Get text and clean it up
                review_text = text_element.get_text().strip()
                # Remove "Read more" text if present
                review_text = review_text.replace('Read more', '').strip()
            
            # Extract review date
            review_date = "Unknown date"
            date_element = review_container.find('span', {'data-hook': 'review-date'})
            if date_element:
                review_date = date_element.get_text().strip()
            
            # Check if verified purchase
            verified_purchase = False
            verified_selectors = [
                'span[data-hook="avp-badge"]',
                'div[data-hook="avp-badge"]',
                'span.a-badge',
                'div.a-badge',
                'span[data-hook="review-author"]',
                'div[data-hook="review-author"]'
            ]
            
            for selector in verified_selectors:
                verified_elem = review_container.select_one(selector)
                if verified_elem:
                    verified_text = verified_elem.get_text().lower()
                    if any(keyword in verified_text for keyword in ['verified purchase', 'verified', 'purchase']):
                        verified_purchase = True
                        print(f"Found verified purchase badge: {verified_elem.get_text().strip()}")
                        break
            
            # Also check for "Verified Purchase" text anywhere in the review container
            if not verified_purchase:
                container_text = review_container.get_text().lower()
                if 'verified purchase' in container_text:
                    verified_purchase = True
                    print(f"Found verified purchase text in container content")
            
            # Create review object
            review = Review(reviewer_name, rating, review_title, review_text, review_date, verified_purchase)
            product_data.reviews.append(review)
            
            print(f"\nReview {i+1}:")
            print(f"  Reviewer: {reviewer_name}")
            print(f"  Rating: {rating} stars")
            print(f"  Title: {review_title}")
            print(f"  Text: {review_text[:100]}...")
            print(f"  Date: {review_date}")
            print(f"  Verified Purchase: {verified_purchase}")
            
        except Exception as e:
            print(f"Error extracting review {i+1}: {e}")
            continue
    
    # Clean and deduplicate reviews
    product_data.reviews = clean_and_deduplicate_reviews(product_data.reviews)
    
    return product_data

def extract_reviews_from_id_divs(review_id_divs, product_data):
    """Extract review content, user names, and rating stars from review_id_divs"""
    print(f"Processing {len(review_id_divs)} review ID divs...")
    
    for i, review_div in enumerate(review_id_divs):
        try:
            print(f"\n--- Processing Review ID Div {i+1} ---")
            print(f"Div ID: {review_div.get('id', 'No ID')}")
            print(f"Div classes: {review_div.get('class', [])}")
            
            # Extract user name - try multiple selectors
            user_name = "Unknown"
            user_selectors = [
                'span.a-profile-name',
                'span[data-hook="review-author"]',
                'a.a-profile-name',
                'span.a-size-base',
                'div.a-profile-name'
            ]
            
            for selector in user_selectors:
                user_elem = review_div.select_one(selector)
                if user_elem and user_elem.get_text().strip():
                    user_name = user_elem.get_text().strip()
                    print(f"Found user name: {user_name}")
                    break
            
            # If no specific user name found, try to find any span with text that looks like a name
            if user_name == "Unknown":
                spans = review_div.find_all('span')
                for span in spans:
                    text = span.get_text().strip()
                    if text and len(text) < 50 and not any(char.isdigit() for char in text) and 'star' not in text.lower():
                        user_name = text
                        print(f"Found user name (fallback): {user_name}")
                        break
            
            # Extract rating stars - try multiple selectors
            rating = None
            rating_selectors = [
                'i[data-hook="review-star-rating"]',
                'span.a-icon-alt',
                'i.a-icon-star',
                'span[data-hook="review-star-rating"]',
                'div[data-hook="review-star-rating"]'
            ]
            
            for selector in rating_selectors:
                rating_elem = review_div.select_one(selector)
                if rating_elem:
                    rating_text = rating_elem.get_text().strip()
                    print(f"Found rating text: {rating_text}")
                    
                    # Extract rating from text like "5.0 out of 5 stars" or "5 stars"
                    import re
                    rating_match = re.search(r'(\d+\.?\d*)\s*(?:out of 5|stars?)', rating_text)
                    if rating_match:
                        rating = float(rating_match.group(1))
                        print(f"Extracted rating: {rating} stars")
                        break
                    # Try alternative pattern for just "5 stars"
                    elif re.search(r'(\d+)\s*stars?', rating_text):
                        rating_match = re.search(r'(\d+)\s*stars?', rating_text)
                        if rating_match:
                            rating = float(rating_match.group(1))
                            print(f"Extracted rating (alt): {rating} stars")
                            break
            
            # Extract review content - try multiple selectors
            review_content = "No review content found"
            content_selectors = [
                'span[data-hook="review-body"]',
                'div[data-hook="review-body"]',
                'span.review-text',
                'div.review-text',
                'span.a-size-base',
                'div.a-size-base'
            ]
            
            for selector in content_selectors:
                content_elem = review_div.select_one(selector)
                if content_elem:
                    content_text = content_elem.get_text().strip()
                    if content_text and len(content_text) > 10:  # Ensure it's substantial content
                        review_content = content_text
                        # Clean up the content
                        review_content = review_content.replace('Read more', '').replace('Read less', '').strip()
                        print(f"Found review content: {review_content[:100]}...")
                        break
            
            # Extract review title
            review_title = "No title"
            title_selectors = [
                'a[data-hook="review-title"]',
                'span[data-hook="review-title"]',
                'div[data-hook="review-title"]',
                'h3',
                'h4'
            ]
            
            for selector in title_selectors:
                title_elem = review_div.select_one(selector)
                if title_elem:
                    title_text = title_elem.get_text().strip()
                    if title_text and len(title_text) > 3:
                        review_title = title_text
                        print(f"Found review title: {review_title}")
                        break
            
            # Extract review date
            review_date = "Unknown date"
            date_selectors = [
                'span[data-hook="review-date"]',
                'div[data-hook="review-date"]',
                'span.a-size-base',
                'div.a-size-base'
            ]
            
            for selector in date_selectors:
                date_elem = review_div.select_one(selector)
                if date_elem:
                    date_text = date_elem.get_text().strip()
                    # Look for date patterns
                    if any(month in date_text.lower() for month in ['january', 'february', 'march', 'april', 'may', 'june', 
                                                                   'july', 'august', 'september', 'october', 'november', 'december',
                                                                   'jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']):
                        review_date = date_text
                        print(f"Found review date: {review_date}")
                        break
            
            # Check if verified purchase
            verified_purchase = False
            verified_selectors = [
                'span[data-hook="avp-badge"]',
                'div[data-hook="avp-badge"]',
                'span.a-badge',
                'div.a-badge',
                'span[data-hook="review-author"]',
                'div[data-hook="review-author"]',
                'span.a-size-mini',
                'div.a-size-mini'
            ]
            
            for selector in verified_selectors:
                verified_elem = review_div.select_one(selector)
                if verified_elem:
                    verified_text = verified_elem.get_text().lower()
                    if any(keyword in verified_text for keyword in ['verified purchase', 'verified', 'purchase']):
                        verified_purchase = True
                        print(f"Found verified purchase badge: {verified_elem.get_text().strip()}")
                        break
            
            # Also check for "Verified Purchase" text anywhere in the review div
            if not verified_purchase:
                div_text = review_div.get_text().lower()
                if 'verified purchase' in div_text:
                    verified_purchase = True
                    print(f"Found verified purchase text in div content")
            
            # Create review object
            review = Review(user_name, rating, review_title, review_content, review_date, verified_purchase)
            product_data.reviews.append(review)
            
            print(f"\nExtracted Review {i+1}:")
            print(f"  User: {user_name}")
            print(f"  Rating: {rating} stars")
            print(f"  Title: {review_title}")
            print(f"  Content: {review_content[:100]}...")
            print(f"  Date: {review_date}")
            print(f"  Verified: {verified_purchase}")
            
        except Exception as e:
            print(f"Error processing review div {i+1}: {e}")
            continue
    
    # Clean and deduplicate reviews
    product_data.reviews = clean_and_deduplicate_reviews(product_data.reviews)
    
    print(f"\n✅ Successfully extracted {len(product_data.reviews)} reviews from review_id_divs")

def save_product_data_to_json(product_data, filename="amazon_product_data.json"):
    """Save product data to JSON file"""
    data_to_save = {
        "asin": product_data.asin,
        "title": product_data.title,
        "url": product_data.url,
        "rating": product_data.rating,
        "review_count": product_data.review_count,
        "reviews": []
    }
    
    for review in product_data.reviews:
        review_data = {
            "reviewer_name": review.reviewer_name,
            "rating": review.rating,
            "review_title": review.review_title,
            "review_text": review.review_text,
            "review_date": review.review_date,
            "verified_purchase": review.verified_purchase
        }
        data_to_save["reviews"].append(review_data)
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data_to_save, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Product data saved to {filename}")


def get_search_results(max_products: int = 3, search_term: str = "pen") -> List[ProductData]:
    search_url = f'https://www.amazon.com/s?k={search_term}'
    print(f"🔍 Searching: {search_url}")
    
    response = requests.get(
        search_url,
        cookies=cookies,
        headers=headers,
        timeout=15
    )
    soup = BeautifulSoup(response.text, "html.parser")

    print(f"Response status code: {response.status_code}")
    print(f"Response content length: {len(response.text)} characters")
    
    if response.status_code != 200:
        print(f"❌ Search request failed with status code: {response.status_code}")
        if response.status_code == 503:
            print("⚠️  Amazon is blocking the request. This is common with web scraping.")
            print("💡 Try running the program again or check if Amazon has changed their structure.")
        return []
    
    # print('result:', response.text)
    product_containers = soup.find_all('div', {'data-component-type': 's-search-result'})
    print(f"Found {len(product_containers)} product containers")

    if not product_containers:
        print("❌ No product containers found in search results")
        print("💡 This might be due to:")
        print("   - Amazon blocking the request")
        print("   - Changes in Amazon's HTML structure")
        print("   - The search term returning no results")
        return []

    product_data = []
    # Extract product URLs from the first few products
    for i, container in enumerate(product_containers[:max_products]):
        try:
            print(f"\n--- Product {i+1} ---")
            # Get ASIN
            asin = container.get('data-asin')
            if not asin:
                print(f"❌ No ASIN found for product {i+1}")
                continue
            
            # Find the product link - try different selectors
            link_element = container.find('a', class_='a-link-normal s-line-clamp-3 s-link-style')
            if not link_element:
                # Try alternative selectors
                link_element = container.find('a', class_='a-link-normal')
            if not link_element:
                # Try finding any link with href containing the ASIN
                link_element = container.find('a', href=lambda x: x and asin in x if x else False)
            
            if link_element and link_element.get('href'):
                href = link_element['href']
                
                # Construct full URL
                if href.startswith('/'):
                    full_url = 'https://www.amazon.com' + href
                else:
                    full_url = href
                    
                # Clean up the URL
                final_url = full_url.replace('amp;', '')
            else:
                print(f"❌ No product link found for product {i+1}")
                continue
                
            # Get product title
            title_element = container.find('h2', class_='a-size-mini a-spacing-none a-color-base s-line-clamp-2')
            if not title_element:
                title_element = container.find('h2', class_='a-size-mini a-spacing-none a-color-base s-line-clamp-3')
            if not title_element:
                title_element = container.find('h2')
            
            if title_element:
                title = title_element.get_text(strip=True)
                print(f"✅ Title: {title[:100]}...")
            else:
                print(f"❌ No title found for product {i+1}")
                title = f"Product {i+1} (No Title)"

            product_data.append(ProductData(asin, title, final_url))

            print(f"✅ ASIN: {asin}")
            print(f"✅ URL: {final_url[:100]}...")
            
        except Exception as e:
            print(f"❌ Error processing product {i+1}: {e}")
            continue

    print(f"\n✅ Successfully extracted {len(product_data)} products from search results")
    return product_data

def extract_review_data_per_product(product_data: ProductData) -> ProductData:
    product_request = requests.get(
        product_data.url, 
        headers=headers, 
        # cookies=cookies,
        timeout=15,
        allow_redirects=True
    )
        
    print(f"Status Code: {product_request.status_code}")
    print(f"Final URL: {product_request.url}")
    print(f"Response Length: {len(product_request.text)} characters")
    # print(f"Response Text: {product_request.text}")
    if product_request.status_code == 200:
        product_soup = BeautifulSoup(product_request.text, "html.parser")
        # title_tag = product_soup.find('title')
        # print(f"Title: {title_tag.get_text().strip()}")
        review_containers = product_soup.find_all('div', {'data-hook': 'review'})
        
        print(f"Found {len(review_containers)} review containers")

        # get overall rating stars --works
        rating_elements = product_soup.find_all('span', {'data-hook': 'rating-out-of-text'})
        print(f"Found {len(rating_elements)} rating-out-of-text elements")
        # print(f"Rating elements: {rating_elements}")



        # Try alternative rating selectors -> this indeed gives stars of each review, but not sure how to match to rachuser and details.. 
        alt_rating_elements = product_soup.find_all('span', class_='a-icon-alt')
        print(f"Found {len(alt_rating_elements)} a-icon-alt elements")
        for i, elem in enumerate(alt_rating_elements):
            print(f"  {i+1}: {elem.get_text().strip()}")
    
        # get review count --works, may need a-size-base smet
        # review_count_elements = product_soup.find_all('span', {'data-hook': 'total-review-count'})
        # print(f"Found {len(review_count_elements)} review_count_elements elements")

        review_count_elements = product_soup.find('span', {'data-hook': 'total-review-count'})
        # print(f"Review count elements: {review_count_elements}")
        if review_count_elements:
            review_count_text = review_count_elements.get_text().strip()
            print(f"Review count text found: {review_count_text}")
            # Extract number from text like "1,234 ratings"
            import re
            count_match = re.search(r'([\d,]+)', review_count_text)
            if count_match:
                product_data.review_count = int(count_match.group(1).replace(',', ''))
                print(f"Total Reviews: {product_data.review_count}")
        # # Extract overall rating
        # rating_element = product_soup.find('span', {'data-hook': 'rating-out-of-text'})
        # Try the old selectors first
        review_containers = product_soup.find_all('div', {'data-hook': 'review'})
        print(f"Found {len(review_containers)} individual reviews with data-hook='review'")
        
        # Try alternative review selectors
        alt_review_containers = product_soup.find_all('div', class_='a-section review')
        print(f"Found {len(alt_review_containers)} reviews with class='a-section review'")
        
        # Try finding divs with review in ID, and reviews, works
        review_id_divs = product_soup.find_all('div', id=lambda x: x and 'review' in x.lower())
        print(f"Found {len(review_id_divs)} divs with 'review' in ID")
        
        # Extract reviews from review_id_divs
        if review_id_divs:
            print("\n=== EXTRACTING REVIEWS FROM REVIEW_ID_DIVS ===")
            extract_reviews_from_id_divs(review_id_divs, product_data)
    
        all_divs = product_soup.find_all('div')
        review_like_divs = [div for div in all_divs if 'review' in div.get('class', []) or 'review' in str(div.get('id', ''))]
        print(f"Found {len(review_like_divs)} divs that might contain reviews")
        for i, elem in enumerate(review_like_divs[:2]):
            print(f"  {i+1}: {elem.get_text().strip()}")
        
        # Clean and deduplicate all reviews after extraction
        print(f"\n🧹 Final cleaning and deduplication...")
        product_data.reviews = clean_and_deduplicate_reviews(product_data.reviews)
    
def process_multiple_products(max_products=3, search_term="pen"):
    """Process multiple products: search, extract reviews, and save to JSON"""
    print(f"🔍 Searching for '{search_term}' products...")
    
    # Get search results
    products = get_search_results(max_products, search_term)
    
    if not products:
        print("❌ No products found in search results")
        print("💡 You can try running with use_fallback=True to use sample data")
        return
    
    print(f"\n✅ Found {len(products)} products. Processing each one...")
    
    all_products_data = []
    
    for i, product in enumerate(products):
        print(f"\n{'='*60}")
        print(f"📦 PROCESSING PRODUCT {i+1}/{len(products)}")
        print(f"{'='*60}")
        print(f"Title: {product.title}")
        print(f"ASIN: {product.asin}")
        print(f"URL: {product.url}")
        
        try:
            # Extract review data for this product
            print(f"\n🔍 Extracting reviews for product {i+1}...")
            extract_review_data_per_product(product)
            
            # Add to our collection
            all_products_data.append(product)
            
            # Print individual product summary
            print(f"\n📊 Product {i+1} Summary:")
            print(f"  Overall Rating: {product.rating} stars" if product.rating else "  Overall Rating: Not found")
            print(f"  Total Reviews: {product.review_count}" if product.review_count else "  Total Reviews: Not found")
            print(f"  Extracted Reviews: {len(product.reviews)}")
            
            if product.reviews:
                verified_count = sum(1 for review in product.reviews if review.verified_purchase)
                non_verified_count = len(product.reviews) - verified_count
                print(f"  Verified Purchases: {verified_count} ({verified_count/len(product.reviews)*100:.1f}%)")
                print(f"  Non-Verified Purchases: {non_verified_count} ({non_verified_count/len(product.reviews)*100:.1f}%)")
            
        except Exception as e:
            print(f"❌ Error processing product {i+1}: {e}")
            # Still add the product even if review extraction failed
            all_products_data.append(product)
            continue
    
    # Save all products data to JSON
    save_multiple_products_to_json(all_products_data)
    
    # Print final summary
    print(f"\n{'='*60}")
    print(f"🎉 FINAL SUMMARY")
    print(f"{'='*60}")
    print(f"Total Products Processed: {len(all_products_data)}")
    
    total_reviews = sum(len(product.reviews) for product in all_products_data)
    print(f"Total Reviews Extracted: {total_reviews}")
    
    for i, product in enumerate(all_products_data):
        print(f"\nProduct {i+1}: {product.title[:50]}...")
        print(f"  ASIN: {product.asin}")
        print(f"  Rating: {product.rating} stars" if product.rating else "  Rating: Not found")
        print(f"  Reviews: {len(product.reviews)}")
        
        if product.reviews:
            verified_count = sum(1 for review in product.reviews if review.verified_purchase)
            print(f"  Verified: {verified_count}/{len(product.reviews)} ({verified_count/len(product.reviews)*100:.1f}%)")
    
    print(f"\n💾 All data saved to 'amazon_products_data.json'")

def save_multiple_products_to_json(products_data, filename="amazon_products_data.json"):
    """Save multiple products data to JSON file"""
    data_to_save = {
        "search_info": {
            "total_products": len(products_data),
            "extraction_date": time.strftime("%Y-%m-%d %H:%M:%S"),
            "total_reviews": sum(len(product.reviews) for product in products_data)
        },
        "products": []
    }
    
    for product in products_data:
        product_data = {
            "asin": product.asin,
            "title": product.title,
            "url": product.url,
            "rating": product.rating,
            "review_count": product.review_count,
            "reviews": []
        }
        
        for review in product.reviews:
            review_data = {
                "reviewer_name": review.reviewer_name,
                "rating": review.rating,
                "review_title": review.review_title,
                "review_text": review.review_text,
                "review_date": review.review_date,
                "verified_purchase": review.verified_purchase
            }
            product_data["reviews"].append(review_data)
        
        data_to_save["products"].append(product_data)
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data_to_save, f, indent=2, ensure_ascii=False)
    
    print(f"✅ All products data saved to {filename}")


if __name__ == "__main__":
    print('🚀 Starting Amazon Product Scraper...')
    
    # Process first 3 products from search results
    # If search fails, it will use fallback data
    process_multiple_products(max_products=3, search_term="guitar")