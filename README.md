# Amazon Product Scraper

A comprehensive Python web scraper for extracting product information, ratings, and reviews from Amazon.com.

## Features

- 🔍 **Product Search**: Search Amazon for products by keyword
- 📊 **Review Extraction**: Extract detailed customer reviews with ratings
- ✅ **Data Validation**: Automatically filter out invalid and duplicate reviews
- 🛡️ **Error Handling**: Robust handling of Amazon's anti-bot measures
- 💾 **JSON Export**: Save all data to structured JSON files
- 🔄 **Deduplication**: Remove duplicate reviews based on content similarity

## Installation

1. Clone the repository:
```bash
git clone git@github.com:YueWangPHY/beebeebee.git
cd beebeebee
```

2. Create a virtual environment:
```bash
python -m venv myenv
source myenv/bin/activate  # On Windows: myenv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage
```python
from amazon_scraper import process_multiple_products

# Search for 3 products and extract reviews
process_multiple_products(max_products=3, search_term="guitar")
```

### Command Line
```bash
python amazon_scraper.py
```

## Features in Detail

### Review Validation
The scraper automatically validates and filters reviews to ensure data quality:

- ❌ Removes reviews with invalid reviewer names ("Unknown", "Amazon Customer", etc.)
- ❌ Removes reviews with invalid dates ("Unknown date", empty dates)
- ❌ Removes reviews with invalid titles ("No title", empty titles)
- ❌ Removes reviews with insufficient content (less than 10 characters)
- ❌ Removes reviews with overly long names (likely corrupted data)

### Deduplication
- 🔄 Removes duplicate reviews based on content similarity
- 🔄 Uses reviewer name, title, and content for comparison

### Data Structure
```json
{
  "search_info": {
    "total_products": 3,
    "extraction_date": "2025-09-17 12:49:22",
    "total_reviews": 15
  },
  "products": [
    {
      "asin": "B002FYCICW",
      "title": "Product Title",
      "url": "https://amazon.com/...",
      "rating": 4.5,
      "review_count": 1234,
      "reviews": [
        {
          "reviewer_name": "John Smith",
          "rating": 5.0,
          "review_title": "Great product!",
          "review_text": "This is an excellent product...",
          "review_date": "January 15, 2024",
          "verified_purchase": true
        }
      ]
    }
  ]
}
```

## Configuration

### Headers and Cookies
The scraper uses realistic browser headers and cookies to avoid detection. Update `random_constant.py` with your own headers if needed.

### Search Terms
You can search for any product category:
- `"guitar"` - Musical instruments
- `"laptop"` - Electronics
- `"book"` - Books
- `"pen"` - Office supplies

## Error Handling

The scraper includes comprehensive error handling:

- 🚫 **503 Errors**: Amazon blocking requests (common with web scraping)
- 🔄 **Retry Logic**: Automatic fallback mechanisms
- 📝 **Detailed Logging**: Clear progress indicators and error messages
- 🛡️ **Graceful Degradation**: Continues processing even if some products fail

## Output Files

- `amazon_products_data.json` - Complete dataset with all products and reviews
- Console output with detailed progress and statistics

## Legal Notice

⚠️ **Important**: This tool is for educational and research purposes only. Please respect Amazon's Terms of Service and robots.txt. Use responsibly and consider the legal implications of web scraping.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Troubleshooting

### Common Issues

1. **503 Service Unavailable**: Amazon is blocking requests
   - Solution: Wait and try again later, or use different headers/cookies

2. **No Reviews Found**: Product pages may not have reviews
   - Solution: Try different products or search terms

3. **Empty Results**: Amazon's HTML structure may have changed
   - Solution: Update the CSS selectors in the scraper

### Getting Help

If you encounter issues:
1. Check the console output for error messages
2. Verify your internet connection
3. Ensure all dependencies are installed
4. Check if Amazon's structure has changed

## Changelog

### v1.0.0
- Initial release
- Product search functionality
- Review extraction with validation
- Deduplication system
- JSON export
- Comprehensive error handling